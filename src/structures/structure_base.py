from __future__ import annotations
import gc
from typing import Set

from abc import ABC
from typing import List, Optional, Tuple


from dnextscompute import RayRunCheckpoint
import pandas as pd
import ray
from database import pg_advisory_lock
from dnextsutils.enums import DNextsEnumCheckType
from models.detect_result import DetectResult
from dnextsutils.enums import WAVE_RESULT_TRUNCATED_FIFTH_LABEL, DNextsEnumWaveResult
from models.job_payload import JobPayload

from models.elliott_wave import ElliottWave
from dnextsutils.enums import get_dnexts_subwave_size_by_wave_type
from services.data.pg_analysis_service import PgAnalysisService
from services.data.pg_price_service import PgPriceService
from dnextsutils.utils import DNextsDatetimeUtil
from utils.structure_util import StructureUtil
from utils.job_cache_key_util import JobCacheKeyUtil
from dnextsutils.utils import DNextsTimeframeUtil
from dnextsutils.utils import DNextsLogUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil
from dnextsutils.utils import DNextsYmlConfigUtil
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import (
    payload_context,
    prefix_timestamp_range,
    result_summary,
    summarize_error,
    timestamp_fields,
)


@ray.remote
def check_rules_chunk(
    structure_ins: StructureBase,
    index_start: int,
    index_end: int,
    elliott_waves: List[ElliottWave],
) -> List[ElliottWave]:
    assert isinstance(structure_ins, StructureBase), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid structure_cls"
    assert isinstance(index_start, int), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid index_start"
    assert isinstance(index_end, int), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid index_end"
    assert isinstance(elliott_waves, list), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid elliott_waves"

    #
    DNextsLogUtil.trace(
        f"StructureBase.{ DNextsSysUtil.current_method_name() } :: 📏[R] will check rules in che chunk, "
        f"structure_cls={ structure_ins.__class__.__name__ }, index_start={index_start}, index_end={index_end}, len={len(elliott_waves)}"
    )

    #
    for elliott_wave in elliott_waves:
        if elliott_wave.err is None:
            err, valid_rules = structure_ins.check_rules(elliott_wave=elliott_wave)
            elliott_wave.err = None if valid_rules else f"{ DNextsEnumCheckType.rules.value }::{ err }"
    #
    return elliott_waves


@ray.remote
def check_geometries_chunk(
    structure_ins: StructureBase,
    index_start: int,
    index_end: int,
    elliott_waves: List[ElliottWave],
) -> List[ElliottWave]:
    assert isinstance(structure_ins, StructureBase), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid structure_cls"
    assert isinstance(index_start, int), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid index_start"
    assert isinstance(index_end, int), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid index_end"
    assert isinstance(elliott_waves, list), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid elliott_waves"

    #
    DNextsLogUtil.trace(
        f"StructureBase.{ DNextsSysUtil.current_method_name() } :: 📐[G] will check geometries in che chunk, "
        f"structure_cls={ structure_ins.__class__.__name__ }, index_start={index_start}, index_end={index_end}, len={len(elliott_waves)}"
    )

    #
    for elliott_wave in elliott_waves:
        if elliott_wave.err is None:
            err, valid_rules = structure_ins.check_geometries(
                elliott_wave=elliott_wave,
            )
            elliott_wave.err = None if valid_rules else f"{ DNextsEnumCheckType.geometries.value }::{ err }"
    #
    return elliott_waves


@ray.remote
def check_children_chunk(
    structure_ins: StructureBase,
    index_start: int,
    index_end: int,
    elliott_waves: List[ElliottWave],
) -> List[ElliottWave]:
    assert isinstance(structure_ins, StructureBase), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid structure_cls"
    assert isinstance(index_start, int), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid index_start"
    assert isinstance(index_end, int), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid index_end"
    assert isinstance(elliott_waves, list), f"StructureBase.{ DNextsSysUtil.current_method_name() } :: invalid elliott_waves"

    #
    DNextsLogUtil.trace(
        f"StructureBase.{ DNextsSysUtil.current_method_name() } :: 🍼[C] will check children in che chunk, "
        f"structure_cls={ structure_ins.__class__.__name__ }, index_start={index_start}, index_end={index_end}, len={len(elliott_waves)}"
    )

    for elliott_wave in elliott_waves:
        #   TODO
        #   当时为什么要 derive 这个，想一想吧
        _derived_job_payload = structure_ins.job_payload.derive(
            timestamp_start=elliott_wave.wave_timestamp_start,
            timestamp_end=elliott_wave.wave_timestamp_end,
        )
        if elliott_wave.err is None:
            err, valid_children = structure_ins.check_children(
                elliott_wave=elliott_wave,
            )
            elliott_wave.err = None if valid_children else f"{ DNextsEnumCheckType.children.value }::{ err }"
    #
    return elliott_waves


#
#   class
#
class StructureBase(ABC):

    #
    config_head_trimming_search = DNextsYmlConfigUtil.load_bool("scan.config.head_trimming_search", False)
    config_check_geometries = DNextsYmlConfigUtil.load_bool("scan.config.check_geometries", False)
    config_completed_job_cache = DNextsYmlConfigUtil.load_bool(
        "scan.config.completed_job_cache", False
    )  #   是否启用 analysis_jobs.result completed-cache

    #
    def __init__(self, job_payload: JobPayload, **kwargs):

        if not isinstance(job_payload, JobPayload):
            raise ValueError(
                f"{self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid job_payload : { job_payload }"
            )

        #
        #   config
        #
        self.job_payload: JobPayload = job_payload
        self.job_payload.timeframe = self.job_payload.timeframe.strip().lower()
        self.job_payload.timeframe_stop = self.job_payload.timeframe_stop.strip().lower()

        #   波浪大类，波浪类型
        self.job_payload.wave_type = StructureUtil.class_name_to_type(self.__class__.__name__)
        self.job_payload.wave_category = StructureUtil.get_wave_category(self.job_payload.wave_type)
        if self.job_payload.wave_category is None:
            raise ValueError(
                f"{self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to calc wave_category, wave_type={ job_payload.wave_type }"
            )

        #   波浪有几浪，例如：5 = 1-2-3-4-5浪；3 = A-B-C浪，W-X-Y浪等
        self.subwave_size: int = get_dnexts_subwave_size_by_wave_type(wave_type=self.job_payload.wave_type)

        #
        #   获取计算窗口信息
        #
        if not DNextsTypeUtil.is_int(self.job_payload.compute_window_min) or self.job_payload.compute_window_min <= 0:
            raise ValueError(
                f"{self.__class__.__name__}.{DNextsSysUtil.current_method_name()} :: "
                f"invalid compute_window_min={self.job_payload.compute_window_min}"
            )

        self.compute_window_level: str = self.job_payload.compute_window_level
        self.win_size_min: int = int(self.job_payload.compute_window_min)
        self.win_size_max: int = 0
        if DNextsTypeUtil.is_int(self.job_payload.compute_window_max) and self.job_payload.compute_window_max > 0:
            self.win_size_max = int(self.job_payload.compute_window_max)

        #
        #   is_termination
        #
        self.is_termination_timeframe = None
        self.is_termination_child_timeframe = None

        #
        #   单子模式的数据库实例
        #
        self.price_service = PgPriceService()
        self.pg_analysis_service = PgAnalysisService()

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:
        pass

    def check_rules(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:
        pass

    def check_geometries(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:
        return None, True

    def check_children(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:
        pass

    #
    #   [新增] 执行原始 detect 计算逻辑，不包含 job-cache 判断
    #
    def _build_detect_result(self, method_name: str) -> Tuple[DetectResult, Optional[str]]:
        detect_result: Optional[DetectResult] = None
        normal_error = None

        err, self.is_termination_timeframe = StructureUtil.is_valid_termination_timeframe(self.job_payload)
        if self.is_termination_timeframe:
            # 是否是有效的可以终止计算的 timeframe
            # 此时，可以成功终止递归计算
            DNextsLogUtil.trace(f"{ method_name } :: is already in the terminated state, timeframe[{self.job_payload.timeframe}]")
            AnalysisEventLogger.emit(
                "TERMINATION_TIMEFRAME_HIT",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    reason=err,
                ),
            )
            normal_error = "already in the terminated state"
            detect_result = DetectResult(
                err=None,
                elliott_wave_set=set(),
            )
        else:
            # 开始计算
            detect_err, elliott_wave_set = self.detect_waves()
            detect_result = DetectResult(
                err=detect_err,
                elliott_wave_set=elliott_wave_set,
            )

        # 子窗口是否已经到达结束
        child_payload = self.job_payload.derive(
            timeframe=self.job_payload.child_timeframe,
            child_timeframe=None,
        )
        err_c, self.is_termination_child_timeframe = StructureUtil.is_valid_termination_timeframe(child_payload)

        return detect_result, normal_error

    #
    #   detect
    #
    def detect(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:
        """
        调用子实现 detect_waves，以实现完整的逻辑
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }({ DNextsSysUtil.get_class_id(self) })"

        #   runtime checkpoint
        RayRunCheckpoint.check()

        #   自动修补 job_payload.timestamp_start
        self.auto_fix_timestamps()
        DNextsLogUtil.debug(
            prefix_timestamp_range(
                (
                    f"{ method_name } :: 🌟🌟🌟[S] will start detecting, "
                    f"market_trend={ self.job_payload.market_trend.value }, "
                    f"wave_category={ self.job_payload.wave_category.value }, wave_type={ self.job_payload.wave_type.value }, "
                    f"child_label={ self.job_payload.child_label_wave_name }, "
                    f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, "
                    f"timestamp_start={ self.job_payload.timestamp_start }, timestamp_end={ self.job_payload.timestamp_end }"
                ),
                self.job_payload.timestamp_start,
                self.job_payload.timestamp_end,
            )
        )
        AnalysisEventLogger.emit(
            "DETECT_START",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
            ),
        )

        #
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(self.job_payload.timestamp_start):
            raise ValueError(f"{ method_name } :: invalid self.job_payload.timestamp_start")
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(self.job_payload.timestamp_end):
            raise ValueError(f"{ method_name } :: invalid self.job_payload.timestamp_end")

        #
        #   🚀 create_job_placeholder
        #   parent_candidate_id=elliott_wave.candidate_id,  # analysis_candidates.id
        #
        err, self.job_payload.job_id = self.pg_analysis_service.create_job_placeholder(
            payload=self.job_payload,
        )
        if err or not DNextsTypeUtil.is_int(self.job_payload.job_id):
            raise RuntimeError(
                f"{ method_name } :: failed to create_job_placeholder, job_id={ self.job_payload.job_id }, err={ err }"
            )
        AnalysisEventLogger.emit(
            "JOB_CREATED",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
                job_cache_key=JobCacheKeyUtil.build(self.job_payload),
            ),
        )

        #
        # [新增] completed job cache
        #
        if self.config_completed_job_cache:
            expected_job_cache_key = JobCacheKeyUtil.build(self.job_payload)

            # [关键] 必须在 job_id 级别加锁，并且锁内二次检查 result。
            # 否则两个 Ray worker 可能同时看到 result is None，然后重复计算同一个 job。
            with pg_advisory_lock(self.job_payload.job_id):
                cached_job = self.pg_analysis_service.get_job_by_id(id=self.job_payload.job_id)

                if (
                    cached_job is not None
                    and cached_job.job_cache_key == expected_job_cache_key
                    and isinstance(cached_job.result, DetectResult)
                ):
                    DNextsLogUtil.debug(
                        f"{ method_name } :: 🟢 completed job cache hit, "
                        f"job_id={ self.job_payload.job_id }, job_cache_key={ expected_job_cache_key }"
                    )
                    cached_err, cached_wave_set = cached_job.result.to_tuple()
                    AnalysisEventLogger.emit(
                        "CACHE_HIT",
                        payload_context(
                            self.job_payload,
                            structure=self.__class__.__name__,
                            job_cache_key=expected_job_cache_key,
                            **result_summary(cached_err, cached_wave_set),
                        ),
                    )
                    return cached_job.result.to_tuple()

                if cached_job is not None and cached_job.job_cache_key != expected_job_cache_key:
                    # 理论上如果 DB 唯一键已经改成 job_cache_key，这里不应该发生。
                    # 如果发生，说明迁移或 create_job_placeholder 还有旧唯一键冲突问题，必须停止，不能继续复用。
                    raise RuntimeError(
                        f"{ method_name } :: job_cache_key mismatch, "
                        f"job_id={ self.job_payload.job_id }, "
                        f"expected={ expected_job_cache_key }, actual={ cached_job.job_cache_key }"
                    )

                #
                # cache miss: 执行原始计算
                #
                detect_result, normal_error = self._build_detect_result(method_name=method_name)

                #
                # save the job result
                #
                self.pg_analysis_service.update_job_result(id=self.job_payload.job_id, result=detect_result)
                self.pg_analysis_service.update_job_error(id=self.job_payload.job_id, error=normal_error)

                DNextsLogUtil.debug(
                    prefix_timestamp_range(
                        (
                            f"{ method_name } :: 🌟🌟🌟[E] detect_result={ detect_result }, "
                            f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, "
                            f"timestamp_start={ self.job_payload.timestamp_start }, timestamp_end={ self.job_payload.timestamp_end }"
                        ),
                        self.job_payload.timestamp_start,
                        self.job_payload.timestamp_end,
                    )
                )
                AnalysisEventLogger.emit(
                    "DETECT_END",
                    payload_context(
                        self.job_payload,
                        structure=self.__class__.__name__,
                        job_cache_key=expected_job_cache_key,
                        **result_summary(*detect_result.to_tuple()),
                    ),
                )
                return detect_result.to_tuple()

        #
        # [保留] 不启用 completed job cache 时，走原始逻辑
        #
        detect_result, normal_error = self._build_detect_result(method_name=method_name)

        #
        #   🚀 save the job result
        #
        self.pg_analysis_service.update_job_result(id=self.job_payload.job_id, result=detect_result)
        self.pg_analysis_service.update_job_error(id=self.job_payload.job_id, error=normal_error)
        DNextsLogUtil.debug(
            prefix_timestamp_range(
                (
                    f"{ method_name } :: 🌟🌟🌟[E] detect_result={ detect_result }, "
                    f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, "
                    f"timestamp_start={ self.job_payload.timestamp_start }, timestamp_end={ self.job_payload.timestamp_end }"
                ),
                self.job_payload.timestamp_start,
                self.job_payload.timestamp_end,
            )
        )
        AnalysisEventLogger.emit(
            "DETECT_END",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
                job_cache_key=JobCacheKeyUtil.build(self.job_payload),
                **result_summary(*detect_result.to_tuple()),
            ),
        )
        return detect_result.to_tuple()

    def detect_with_truncated(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:
        include_truncated = getattr(self, "_include_truncated_results", False)
        self._include_truncated_results = True
        try:
            return self.detect()
        finally:
            if include_truncated:
                self._include_truncated_results = include_truncated
            elif hasattr(self, "_include_truncated_results"):
                delattr(self, "_include_truncated_results")

    #
    #   validate waves
    #
    def validate_waves(self, elliott_waves: List[ElliottWave]) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:
        """
        Return
            err, Set[ElliottWave]
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }({ DNextsSysUtil.get_class_id(self) })"

        #   runtime checkpoint
        RayRunCheckpoint.check()

        find_wave_count = len(elliott_waves)
        candidate_wave_count = find_wave_count
        current_passed: List[DNextsEnumCheckType] = []

        def _passed_wave_count(waves: List[ElliottWave]) -> int:
            return len([wave for wave in waves if wave.err is None])

        DNextsLogUtil.trace(
            f"{ method_name } :: ⚡️⚡️⚡️ will check all {find_wave_count} waves, "
            f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
        )

        #
        self.job_payload.child_timeframe = DNextsTimeframeUtil.get_child_timeframe(self.job_payload.timeframe)
        if self.job_payload.child_timeframe is None:
            msg = (
                f"{ method_name } :: failed to get_child_timeframe, "
                f"pair={ self.job_payload.pair }, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
            )
            return (msg, set())

        #
        #   预检查
        #
        verified_waves: List[ElliottWave] = []
        chunk: List[ElliottWave]
        for index_start, index_end, chunk in StructureUtil.batch_iter(elliott_waves, batch_size=64):
            for e_wave in chunk:
                if not isinstance(e_wave.subwaves, list) or len(e_wave.subwaves) < self.subwave_size:
                    continue
                verified_waves.append(e_wave)
        #
        unique_verified_waves = list(set(verified_waves))  # 自动去重
        elliott_waves = unique_verified_waves
        DNextsLogUtil.debug(
            f"{ method_name } :: ⚡️🐟🐟[P] after pre-check, "
            f"{len(elliott_waves)} waves remain, pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
        )
        AnalysisEventLogger.emit(
            "VALIDATION_STAGE_SUMMARY",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
                stage="precheck",
                candidate_count=candidate_wave_count,
                checked_count=candidate_wave_count,
                passed_count=len(elliott_waves),
                failed_count=max(candidate_wave_count - len(elliott_waves), 0),
                top_errors=[],
            ),
        )

        #
        #   🚀 create_candidate_placeholder
        #
        err, candidate_id_map = self.pg_analysis_service.bulk_create_candidate_placeholders(
            ana_job_id=self.job_payload.job_id,
            wave_options=[elliott_wave.wave_option for elliott_wave in elliott_waves],
        )
        if err:
            raise RuntimeError(
                f"{ method_name } :: failed to bulk_create_candidate_placeholders, job_id={ self.job_payload.job_id }, err={ err }"
            )

        elliott_wave: ElliottWave
        for elliott_wave in elliott_waves:
            candidate_id = candidate_id_map.get(elliott_wave.wave_option.string_values)
            if not DNextsTypeUtil.is_int(candidate_id) or candidate_id <= 0:
                raise RuntimeError(
                    f"{ method_name } :: failed to resolve candidate_id, job_id={ self.job_payload.job_id }, wave_option={ elliott_wave.wave_option }"
                )
            elliott_wave.candidate_id = candidate_id

        #
        #   ❇️ 第一步：
        #   分布式批量计算 check_rules
        #
        remaining_checkable_count = _passed_wave_count(elliott_waves)
        verified_waves: List[ElliottWave] = []
        violated_rule_key_set = set()
        futures = []
        for index_start, index_end, chunk in StructureUtil.batch_iter(elliott_waves, batch_size=64):
            futures.append(
                check_rules_chunk.remote(
                    structure_ins=self,
                    index_start=index_start,
                    index_end=index_end,
                    elliott_waves=chunk,
                )
            )
        v_waves: List[ElliottWave]
        for v_waves in ray.get(futures):
            for wave in v_waves:
                verified_waves.append(wave)
                if DNextsTypeUtil.is_non_empty_str(wave.err):
                    violated_rule_key_set.add(wave.err)
        #
        elliott_waves = verified_waves
        rules_passed_count = _passed_wave_count(elliott_waves)
        rules_failed_count = max(remaining_checkable_count - rules_passed_count, 0)
        if rules_passed_count > 0:
            # 有 rules 检测通过的波浪
            current_passed.append(DNextsEnumCheckType.rules)

        DNextsLogUtil.debug(
            f"{ method_name } :: ⚡️🐟🐟[R] after rules-check, "
            f"{remaining_checkable_count} waves left, {rules_passed_count} waves passed, "
            f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
        )
        AnalysisEventLogger.emit(
            "VALIDATION_STAGE_SUMMARY",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
                stage="rules",
                candidate_count=candidate_wave_count,
                remaining_checkable_count=remaining_checkable_count,
                passed_count=rules_passed_count,
                failed_count=rules_failed_count,
                top_errors=_top_error_items(violated_rule_key_set),
            ),
        )

        #
        #   ❇️ 第二步：
        #   分布式批量计算 check_geometries
        #
        geometries_error_set = set()
        remaining_checkable_count = _passed_wave_count(elliott_waves)
        if self.config_check_geometries and remaining_checkable_count > 0:
            verified_waves: List[ElliottWave] = []
            futures = []
            for index_start, index_end, chunk in StructureUtil.batch_iter(elliott_waves, batch_size=64):
                futures.append(
                    check_geometries_chunk.remote(
                        structure_ins=self,
                        index_start=index_start,
                        index_end=index_end,
                        elliott_waves=chunk,
                    )
                )
            v_waves: List[ElliottWave]
            for v_waves in ray.get(futures):
                for wave in v_waves:
                    verified_waves.append(wave)
                    if DNextsTypeUtil.is_non_empty_str(wave.err) and wave.err.startswith(f"{DNextsEnumCheckType.geometries.value}::"):
                        geometries_error_set.add(wave.err)
            #
            elliott_waves = verified_waves

        #
        geometries_passed_count = _passed_wave_count(elliott_waves)
        geometries_failed_count = max(remaining_checkable_count - geometries_passed_count, 0)
        if self.config_check_geometries and geometries_passed_count > 0:
            #   有 geometries 验证通过
            current_passed.append(DNextsEnumCheckType.geometries)

        DNextsLogUtil.debug(
            f"{ method_name } :: ⚡️🐟🐟[G] after geometries-check, "
            f"candidate_wave_count={ candidate_wave_count }, checked_count={ remaining_checkable_count }, "
            f"geometries_passed_count={ geometries_passed_count }, "
            f"pair={ self.job_payload.pair }, exchange={ self.job_payload.exchange }, timeframe={ self.job_payload.timeframe }"
        )
        AnalysisEventLogger.emit(
            "VALIDATION_STAGE_SUMMARY",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
                stage="geometries",
                candidate_count=candidate_wave_count,
                remaining_checkable_count=remaining_checkable_count,
                passed_count=geometries_passed_count,
                failed_count=geometries_failed_count,
                top_errors=_top_error_items(geometries_error_set),
            ),
        )

        #
        #   保存 current state
        #
        if geometries_passed_count > 0:
            current_wave_set: Set[ElliottWave] = set()
            for elliott_wave in elliott_waves:
                if elliott_wave.err is None and elliott_wave not in current_wave_set:
                    current_wave_set.add(elliott_wave)
            self.pg_analysis_service.update_job_current_state(
                id=self.job_payload.job_id,
                current_result=DetectResult(err=None, elliott_wave_set=current_wave_set),
                current_passed=current_passed,
            )

        #
        #   ❇️ 第三步：
        #   分布式批量计算 check_children
        #
        remaining_checkable_count = _passed_wave_count(elliott_waves)
        verified_waves: List[ElliottWave] = []
        children_error_set = set()
        futures = []
        for index_start, index_end, chunk in StructureUtil.batch_iter(elliott_waves, batch_size=64):
            futures.append(
                check_children_chunk.remote(
                    structure_ins=self,
                    index_start=index_start,
                    index_end=index_end,
                    elliott_waves=chunk,
                )
            )
        v_waves: List[ElliottWave]
        for v_waves in ray.get(futures):
            wave: ElliottWave
            for wave in v_waves:
                if wave.err is None:
                    wave.wave_result = DNextsEnumWaveResult.FULL_SUCCESSFUL
                elif DNextsTypeUtil.is_non_empty_str(wave.err):
                    if WAVE_RESULT_TRUNCATED_FIFTH_LABEL in wave.err:
                        #   截断的第五浪
                        wave.wave_result = DNextsEnumWaveResult.TRUNCATED_SUCCESSFUL
                    elif wave.err.startswith(f"{DNextsEnumCheckType.children.value}::"):
                        children_error_set.add(wave.err)
                #
                verified_waves.append(wave)
        #
        elliott_waves = verified_waves
        children_passed_count = _passed_wave_count(elliott_waves)
        children_failed_count = max(remaining_checkable_count - children_passed_count, 0)

        DNextsLogUtil.debug(
            f"{ method_name } :: ⚡️🐟🐟[C] after children-check, "
            f"{remaining_checkable_count} waves checked, {children_passed_count} waves passed, "
            f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
        )
        AnalysisEventLogger.emit(
            "VALIDATION_STAGE_SUMMARY",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
                stage="children",
                candidate_count=candidate_wave_count,
                remaining_checkable_count=remaining_checkable_count,
                passed_count=children_passed_count,
                failed_count=children_failed_count,
                top_errors=_top_error_items(children_error_set),
            ),
        )

        #
        #   🚀 bulk upsert candidate results
        #
        candidate_items = []
        elliott_wave: ElliottWave
        for elliott_wave in elliott_waves:
            candidate_items.append(
                {
                    "elliott_wave": elliott_wave,
                    "error_type": StructureUtil.get_check_type_by_err(err=elliott_wave.err),
                    "error_desc": StructureUtil.get_desc_by_err(err=elliott_wave.err),
                }
            )

        err, candidate_id_map = self.pg_analysis_service.bulk_upsert_candidate_results(
            ana_job_id=self.job_payload.job_id,
            candidate_items=candidate_items,
        )
        if err:
            raise RuntimeError(
                f"{ method_name } :: failed to bulk_upsert_candidate_results, job_id={ self.job_payload.job_id }, err={ err }"
            )

        for elliott_wave in elliott_waves:
            candidate_id = candidate_id_map.get(elliott_wave.wave_option.string_values)
            if not DNextsTypeUtil.is_int(candidate_id) or candidate_id <= 0:
                raise RuntimeError(
                    f"{ method_name } :: failed to resolve candidate_id, job_id={ self.job_payload.job_id }, wave_option={ elliott_wave.wave_option }"
                )
            elliott_wave.candidate_id = candidate_id

        #
        #   返回不重复的，没有 err 的正确的波浪 set
        #
        include_truncated_results = bool(getattr(self, "_include_truncated_results", False))
        verified_wave_set: Set[ElliottWave] = set()
        for elliott_wave in elliott_waves:
            include_wave = elliott_wave.err is None
            if (
                not include_wave
                and include_truncated_results
                and (
                    elliott_wave.wave_result == DNextsEnumWaveResult.TRUNCATED_SUCCESSFUL
                    or (
                        DNextsTypeUtil.is_non_empty_str(elliott_wave.err)
                        and WAVE_RESULT_TRUNCATED_FIFTH_LABEL in elliott_wave.err
                    )
                )
            ):
                include_wave = True

            if include_wave and elliott_wave not in verified_wave_set:
                verified_wave_set.add(elliott_wave)

        #
        if len(verified_wave_set) > 0:
            AnalysisEventLogger.emit(
                "VALIDATION_STAGE_SUMMARY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    stage="final",
                    candidate_count=candidate_wave_count,
                    passed_count=len(verified_wave_set),
                    failed_count=max(candidate_wave_count - len(verified_wave_set), 0),
                    result="SUCCESS",
                ),
            )
            return None, verified_wave_set
        else:
            error = (
                f"violated_rule_key_set={ ',,,'.join(violated_rule_key_set) };;; "
                f"geometries_error_set={ ',,,'.join( geometries_error_set ) };;; "
                f"children_error_set={ ',,,'.join( children_error_set ) };;; "
            )
            AnalysisEventLogger.emit(
                "FAILURE_SUMMARY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    stage="final",
                    candidate_count=candidate_wave_count,
                    result="FAIL",
                    error_summary=summarize_error(error),
                    top_rule_errors=_top_error_items(violated_rule_key_set),
                    top_geometry_errors=_top_error_items(geometries_error_set),
                    top_child_errors=_top_error_items(children_error_set),
                ),
                level="WARNING",
            )
            return error, None

    #
    #   query dataframe
    #   @private
    #
    def safe_query_dataframe(self) -> Tuple[Optional[str], Optional[pd.DataFrame]]:
        """
        从数据库读取数据。

        fixed range:
            timestamp_start 和 timestamp_end 都有效。
            通常用于下钻验证，范围已经由父浪确定，不依赖 compute_window_max。

        non-fixed range:
            只有 timestamp_start、只有 timestamp_end，或者两者都没有。
            属于扫描场景，必须使用 compute_window_max 限制查询窗口。
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }({ DNextsSysUtil.get_class_id(self) })"
        timestamp_start = self.job_payload.timestamp_start
        timestamp_end = self.job_payload.timestamp_end

        fixed_range_data = DNextsDatetimeUtil.is_valid_millisecond_timestamps([timestamp_start, timestamp_end])

        if not fixed_range_data:
            if not DNextsTypeUtil.is_int(self.win_size_max) or self.win_size_max <= 0:
                msg = (
                    f"{method_name} :: invalid win_size_max={self.win_size_max} "
                    f"for non-fixed range, compute_window_level={self.compute_window_level}"
                )
                DNextsLogUtil.warning(prefix_timestamp_range(msg, timestamp_start, timestamp_end))
                AnalysisEventLogger.emit(
                    "DATAFRAME_QUERY_FAIL",
                    payload_context(
                        self.job_payload,
                        structure=self.__class__.__name__,
                        range_type="non_fixed",
                        error_summary=summarize_error(msg),
                    ),
                    level="WARNING",
                )
                return (msg, None)

        if fixed_range_data:
            # 固定 timestamp_start/timestamp_end 区间用于下钻验证。
            # 这个范围已经由父浪 pivot 明确限定，不属于扫描窗口，
            # 所以不应该使用 compute_window_max 或硬编码 limit 截断。
            df = self.price_service.query_dataframe(
                pair=self.job_payload.pair,
                exchange=self.job_payload.exchange,
                timeframe=self.job_payload.timeframe,
                timestamp_start=timestamp_start,
                timestamp_end=timestamp_end,
                offset=0,
                limit=None,
            )
            range_type = "fixed"
            query_limit = None
        elif DNextsDatetimeUtil.is_valid_millisecond_timestamp(timestamp_start):
            # 从开始时间向后读取 compute_window_max 根 K 线。
            df = self.price_service.query_dataframe(
                pair=self.job_payload.pair,
                exchange=self.job_payload.exchange,
                timeframe=self.job_payload.timeframe,
                timestamp_start=timestamp_start,
                timestamp_end=0,
                offset=0,
                limit=self.win_size_max,
            )
            range_type = "scan_from_start"
            query_limit = self.win_size_max
        elif DNextsDatetimeUtil.is_valid_millisecond_timestamp(timestamp_end):
            # 从结束时间向前读取 compute_window_max 根 K 线。
            df = self.price_service.query_dataframe(
                pair=self.job_payload.pair,
                exchange=self.job_payload.exchange,
                timeframe=self.job_payload.timeframe,
                timestamp_start=0,
                timestamp_end=timestamp_end,
                offset=0,
                limit=self.win_size_max,
            )
            range_type = "scan_from_end"
            query_limit = self.win_size_max
        else:
            # 获取最新 compute_window_max 根 K 线。
            df = self.price_service.query_dataframe(
                pair=self.job_payload.pair,
                exchange=self.job_payload.exchange,
                timeframe=self.job_payload.timeframe,
                timestamp_start=0,
                timestamp_end=0,
                offset=0,
                limit=self.win_size_max,
            )
            range_type = "latest"
            query_limit = self.win_size_max

        if not isinstance(df, pd.DataFrame):
            msg = (
                f"{ method_name } :: failed to query_dataframe, "
                f"pair={self.job_payload.pair}, invalid DataFrame, "
                f"exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, "
                f"timestamps_start={timestamp_start}, timestamps_end={timestamp_end}"
            )
            DNextsLogUtil.warning(prefix_timestamp_range(msg, timestamp_start, timestamp_end))
            AnalysisEventLogger.emit(
                "DATAFRAME_QUERY_FAIL",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    error_summary=summarize_error(msg),
                ),
                level="WARNING",
            )
            return (msg, None)

        df_len = len(df)
        first_timestamp = int(df.loc[0, "timestamp"]) if df_len > 0 and "timestamp" in df.columns else None
        last_timestamp = int(df.loc[df_len - 1, "timestamp"]) if df_len > 0 and "timestamp" in df.columns else None
        AnalysisEventLogger.emit(
            "DATAFRAME_QUERY_OK",
            payload_context(
                self.job_payload,
                structure=self.__class__.__name__,
                range_type=range_type,
                limit=query_limit,
                df_len=df_len,
                **timestamp_fields_for_query(first_timestamp, last_timestamp),
            ),
        )
        if not fixed_range_data and df_len < self.win_size_min:
            msg = (
                f"{ method_name } :: failed to query_dataframe, "
                f"pair={self.job_payload.pair}, df_len={df_len}, less than win_size_min={self.win_size_min}, "
                f"exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, "
                f"timestamps_start={timestamp_start}, timestamps_end={timestamp_end}"
            )
            DNextsLogUtil.warning(prefix_timestamp_range(msg, timestamp_start, timestamp_end))
            AnalysisEventLogger.emit(
                "DATAFRAME_QUERY_FAIL",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    range_type=range_type,
                    limit=query_limit,
                    df_len=df_len,
                    error_summary=summarize_error(msg),
                ),
                level="WARNING",
            )
            return (msg, None)

        return None, df

    #
    #   自动修补 job_payload.timestamp_start
    #
    def auto_fix_timestamps(self) -> bool:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }({ DNextsSysUtil.get_class_id(self) })"
        if 0 != self.job_payload.timestamp_start:
            #   只有为 0 的时候才自动修补
            return True

        #   自动修补 job_payload.timestamp_start
        err, df = self.safe_query_dataframe()
        if not isinstance(df, pd.DataFrame) or 0 == len(df):
            raise ValueError(f"{ method_name } :: invalid job_payload.timestamp_start, invalid DataFrame")
        first_timestamp = df.loc[0, "timestamp"]
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(first_timestamp):
            raise ValueError(f"{ method_name } :: invalid job_payload.timestamp_start, invalid first_timestamp")
        self.job_payload.timestamp_start = int(first_timestamp)
        return True


def _top_error_items(errors: set, limit: int = 10) -> list[dict]:
    items = []
    for err in sorted(errors):
        items.append({"error": summarize_error(err), "count": 1})
        if len(items) >= limit:
            break
    return items


def timestamp_fields_for_query(first_timestamp: int | None, last_timestamp: int | None) -> dict:
    fields = {}
    fields.update(timestamp_fields("df_timestamp_start", first_timestamp))
    fields.update(timestamp_fields("df_timestamp_end", last_timestamp))
    return fields
