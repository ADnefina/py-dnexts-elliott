# -*- coding: utf-8 -*-
from __future__ import annotations
import gc
from typing import Set
from typing import Optional, Tuple

import ray

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import WAVE_RESULT_TRUNCATED_FIFTH_LABEL
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.rule_validator import RuleValidator
from rules.conditions.impulse_rule import ImpulseRule
from structures.patterns.diagonal_ending_structure import DiagonalEndingStructure
from structures.patterns.diagonal_leading_structure import DiagonalLeadingStructure
from structures.structure_builder import StructureBuilder
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import (
    payload_context,
    prefix_embedded_timestamp_range,
    result_summary,
    summarize_error,
    wave_context,
)
from utils.structure_util import StructureUtil

from models.elliott_wave import ElliottWave

# if TYPE_CHECKING:


#
#   up impulse
#   1-2-3-4-5
#
class ImpulseStructure(StructureBuilder):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        #   查找可能的浪列表
        err, find_waves = self.build_motive_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to detect motive/UpImpulse wave : pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, err={err}"
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, None

        #
        find_wave_count = len(find_waves)
        verified_wave_set: Set[ElliottWave]
        validation_err, verified_wave_set = self.validate_waves(find_waves)

        del find_waves  # 删除变量引用
        DNextsRuntimeUtil.maybe_collect_garbage()  # 强制进行垃圾回收

        #
        verified_wave_count = len(verified_wave_set) if isinstance(verified_wave_set, set) else 0
        DNextsLogUtil.debug(
            f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: ⚡️⚡️⚡️{ '✅' if verified_wave_count > 0 else '🟤' } verified_wave_count={verified_wave_count}/find_wave_count={find_wave_count} waves were detected, pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
        )

        #
        if verified_wave_count > 0:
            return None, verified_wave_set
        else:
            return validation_err, None

    #
    #   check rules
    #
    def check_rules(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:
        up_impulse_rule = ImpulseRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)
        return validator.check_rule(up_impulse_rule)

    #
    #   check children
    #
    def check_children(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:

        job_payload = self.job_payload
        subwaves = elliott_wave.subwaves
        #
        #   1
        #   浪2的结构运行总量大于以下任一子波浪的结构运行总量：浪1中的浪2或者浪4（比其中一个大就可以，无需两个都要大），以及浪3中的浪2或浪4。同时，浪2的结构运行总量还必须大于上述4个子波浪中每一个的 61.8%
        #   2
        #   浪4的结构运行总量必须大于以下任一子波浪的结构运行总量：浪3中的浪2或浪4（比其中一个大就可以，无需两个都要大），以及浪5中的浪2或浪4。同时，浪4的结构运行总量还必须大于上述这四个子波浪中每一个波动幅度的61.8%
        #

        #   得到父浪2，父浪4的结构运行总量
        wave2_gross_price_mov = subwaves[1].gross_price_movement
        wave3_gross_price_mov = subwaves[2].gross_price_movement
        wave4_gross_price_mov = subwaves[3].gross_price_movement
        wave5_gross_price_mov = subwaves[4].gross_price_movement

        #   浪1，浪3，浪5 的开始/结束时间戳
        wave1_timestamp_start = subwaves[0].timestamp_start
        wave1_timestamp_extreme = subwaves[0].timestamp_end
        wave2_timestamp_start = subwaves[1].timestamp_start
        wave2_timestamp_extreme = subwaves[1].timestamp_end
        wave3_timestamp_start = subwaves[2].timestamp_start
        wave3_timestamp_extreme = subwaves[2].timestamp_end
        wave4_timestamp_start = subwaves[3].timestamp_start
        wave4_timestamp_extreme = subwaves[3].timestamp_end
        wave5_timestamp_start = subwaves[4].timestamp_start
        wave5_timestamp_extreme = subwaves[4].timestamp_end

        #
        #   浪1 子浪探索
        #   必须是推动浪（Impulse）或引导楔形（Leading Diagonal）
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVE1,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave1_timestamp_start,
            timestamp_end=wave1_timestamp_extreme,
        )
        child_attempts = []
        impulse_child_payload = StructureUtil.with_fixed_compute_window(
            job_payload=child_job_payload,
            wave_type=DNextsEnumWaveType.IMPULSE,
            timeframe=job_payload.child_timeframe,
        )
        err, wave1_verified_wave_set = ImpulseStructure(job_payload=impulse_child_payload).detect()
        child_attempts.append(
            _child_attempt("ImpulseStructure", impulse_child_payload, err, wave1_verified_wave_set)
        )
        if err is not None:
            diagonal_child_payload = StructureUtil.with_fixed_compute_window(
                job_payload=child_job_payload,
                wave_type=DNextsEnumWaveType.DIAGONAL_LEADING,
                timeframe=job_payload.child_timeframe,
            )
            err, wave1_verified_wave_set = DiagonalLeadingStructure(job_payload=diagonal_child_payload).detect()
            child_attempts.append(
                _child_attempt("DiagonalLeadingStructure", diagonal_child_payload, err, wave1_verified_wave_set)
            )
            if err is not None:
                msg = (
                    f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name } "
                    f"( not ImpulseStructure && not DiagonalLeadingStructure), "
                    f"pair={job_payload.pair}, exchange={job_payload.exchange}, "
                    f"timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                    f"timestamp_start={wave1_timestamp_start}, timestamp_end={wave1_timestamp_extreme}, err={err}"
                )
                DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
                _emit_child_verify_fail(
                    parent_payload=job_payload,
                    elliott_wave=elliott_wave,
                    child_payload=child_job_payload,
                    parent_structure=self.__class__.__name__,
                    attempts=child_attempts,
                    final_reason="Wave1 is neither ImpulseStructure nor DiagonalLeadingStructure",
                    error_summary=msg,
                )
                return (msg, False)

        #
        #   🚦波浪2可以是任何修正形态，但不得为三角形（Triangle）
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、双重横向结构图、三重横向结构
        #   不能的修正结构：收敛三角形、扩张三角形
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVE2,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=wave2_timestamp_start,
            timestamp_end=wave2_timestamp_extreme,
        )
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=[
                DNextsEnumWaveType.FLAT,
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
                DNextsEnumWaveType.SIDEWAYS_DOUBLE,
                DNextsEnumWaveType.SIDEWAYS_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave2, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave2_timestamp_start}, timestamp_end={wave2_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🏖️ 波浪间关系
        #   浪2 ... 浪1
        #   ( 浪2的结构运行总量 > 浪1中的子浪2 or 浪2的结构运行总量 > 浪1中的子浪4 )
        #   and
        #   (
        #       ( 浪2的结构运行总量 > 浪1中的子浪2 * 0.618 ) and
        #       ( 浪2的结构运行总量 > 浪1中的子浪4 * 0.618 ) and
        #   )
        #
        wave2_gross_price_mov_greater_than_wave1_child24 = self.is_valid_subwave_relation(
            parent_wave_gross_price_movement=wave2_gross_price_mov,
            verified_wave_set=wave1_verified_wave_set,
        )
        if not wave2_gross_price_mov_greater_than_wave1_child24:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: wave2_gross_price_mov_greater_than_wave1_child24={ wave2_gross_price_mov_greater_than_wave1_child24 }, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   浪3 子浪探索
        #   必须是推动浪（Impulse）
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVE3,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave3_timestamp_start,
            timestamp_end=wave3_timestamp_extreme,
        )
        impulse_child_payload = StructureUtil.with_fixed_compute_window(
            job_payload=child_job_payload,
            wave_type=DNextsEnumWaveType.IMPULSE,
            timeframe=job_payload.child_timeframe,
        )
        err, wave3_verified_wave_set = ImpulseStructure(job_payload=impulse_child_payload).detect()
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name } "
                f"(not ImpulseStructure), "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, "
                f"timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave3_timestamp_start}, timestamp_end={wave3_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            _emit_child_verify_fail(
                parent_payload=job_payload,
                elliott_wave=elliott_wave,
                child_payload=child_job_payload,
                parent_structure=self.__class__.__name__,
                attempts=[_child_attempt("ImpulseStructure", impulse_child_payload, err, wave3_verified_wave_set)],
                final_reason="Wave3 is not ImpulseStructure",
                error_summary=msg,
            )
            return (msg, False)

        #
        #   🏖️ 波浪间关系
        #   浪2 ... 浪3
        #   ( 浪2的结构运行总量 > 浪3中的子浪2 or 浪2的结构运行总量 > 浪3中的子浪4 )
        #   and
        #   (
        #       ( 浪2的结构运行总量 > 浪3中的子浪2 * 0.618 ) and
        #       ( 浪2的结构运行总量 > 浪3中的子浪4 * 0.618 ) and
        #   )
        #
        wave2_gross_price_mov_greater_than_wave3_child24 = self.is_valid_subwave_relation(
            parent_wave_gross_price_movement=wave2_gross_price_mov,
            verified_wave_set=wave3_verified_wave_set,
        )
        if not wave2_gross_price_mov_greater_than_wave3_child24:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: wave2_gross_price_mov_greater_than_wave3_child24={ wave2_gross_price_mov_greater_than_wave3_child24 }, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🚦波浪4可以是任何修正形态
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、收敛三角形、扩张三角形、双重横向结构图、三重横向结构
        #   不能的修正结构：
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVE4,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=wave4_timestamp_start,
            timestamp_end=wave4_timestamp_extreme,
        )
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=[
                DNextsEnumWaveType.FLAT,
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
                DNextsEnumWaveType.TRIANGLE_CONTRACTING,
                DNextsEnumWaveType.TRIANGLE_EXPANDING,
                DNextsEnumWaveType.SIDEWAYS_DOUBLE,
                DNextsEnumWaveType.SIDEWAYS_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave4, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave4_timestamp_start}, timestamp_end={wave4_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return err, False

        #
        #   🏖️ 波浪间关系
        #   浪4 ... 浪3
        #   ( 浪4的结构运行总量 > 浪3中的子浪2 or 浪4的结构运行总量 > 浪3中的子浪4 )
        #   and
        #   (
        #       ( 浪4的结构运行总量 > 浪3中的子浪2 * 0.618 ) and
        #       ( 浪4的结构运行总量 > 浪3中的子浪4 * 0.618 ) and
        #   )
        #
        wave4_gross_price_mov_greater_than_wave3_child24 = self.is_valid_subwave_relation(
            parent_wave_gross_price_movement=wave4_gross_price_mov,
            verified_wave_set=wave3_verified_wave_set,
        )
        if not wave4_gross_price_mov_greater_than_wave3_child24:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: wave4_gross_price_mov_greater_than_wave3_child24={ wave4_gross_price_mov_greater_than_wave3_child24 }, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   第五浪是否截断 🔪🔪🔪
        #
        if subwaves[4].high <= subwaves[2].high:
            #   浪5 未能超过 浪3 的价格，被称为截短的不完整的第五浪
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave5, { WAVE_RESULT_TRUNCATED_FIFTH_LABEL }, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"wave5_timestamp_start={wave5_timestamp_start}, wave5_timestamp_extreme={wave5_timestamp_extreme}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   浪5 子浪探索
        #   浪5必须是推动浪（Impulse）或终结楔形（Ending Diagonal）。但如果浪5的 结构运行总量 超过浪3，则浪5必须是推动浪（Impulse）
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVE5,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave5_timestamp_start,
            timestamp_end=wave5_timestamp_extreme,
        )
        child_attempts = []
        impulse_child_payload = StructureUtil.with_fixed_compute_window(
            job_payload=child_job_payload,
            wave_type=DNextsEnumWaveType.IMPULSE,
            timeframe=job_payload.child_timeframe,
        )
        err, wave5_verified_wave_set = ImpulseStructure(job_payload=impulse_child_payload).detect()
        child_attempts.append(
            _child_attempt("ImpulseStructure", impulse_child_payload, err, wave5_verified_wave_set)
        )
        if err is not None:
            if wave5_gross_price_mov <= wave3_gross_price_mov:
                #   浪5的 结构运行总量 未超过 浪3，
                #   再次看看浪5是否是终结楔形（Ending Diagonal）
                diagonal_child_payload = StructureUtil.with_fixed_compute_window(
                    job_payload=child_job_payload,
                    wave_type=DNextsEnumWaveType.DIAGONAL_ENDING,
                    timeframe=job_payload.child_timeframe,
                )
                err, wave5_verified_wave_set = DiagonalEndingStructure(job_payload=diagonal_child_payload).detect()
                child_attempts.append(
                    _child_attempt("DiagonalEndingStructure", diagonal_child_payload, err, wave5_verified_wave_set)
                )
                if err is not None:
                    msg = (
                        f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                        f"pair={job_payload.pair}, exchange={job_payload.exchange}, "
                        f"timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                        f"timestamp_start={wave5_timestamp_start}, timestamp_end={wave5_timestamp_extreme}, err={err}"
                    )
                    DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
                    _emit_child_verify_fail(
                        parent_payload=job_payload,
                        elliott_wave=elliott_wave,
                        child_payload=child_job_payload,
                        parent_structure=self.__class__.__name__,
                        attempts=child_attempts,
                        final_reason="Wave5 is neither ImpulseStructure nor DiagonalEndingStructure",
                        error_summary=msg,
                    )
                    return (msg, False)
            else:
                msg = (
                    f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                    f"pair={job_payload.pair}, exchange={job_payload.exchange}, "
                    f"timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                    f"timestamp_start={wave5_timestamp_start}, timestamp_end={wave5_timestamp_extreme}, err={err}"
                )
                DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
                _emit_child_verify_fail(
                    parent_payload=job_payload,
                    elliott_wave=elliott_wave,
                    child_payload=child_job_payload,
                    parent_structure=self.__class__.__name__,
                    attempts=child_attempts,
                    final_reason="Wave5 must be ImpulseStructure when Wave5 movement exceeds Wave3",
                    error_summary=msg,
                )
                return (msg, False)

        #
        #   检查子浪之间的关系
        #

        #
        #   🏖️ 波浪间关系
        #   浪4 ... 浪5
        #   ( 浪4的结构运行总量 > 浪5中的子浪2 or 浪4的结构运行总量 > 浪5中的子浪4 )
        #   and
        #   (
        #       ( 浪4的结构运行总量 > 浪5中的子浪2 * 0.618 ) and
        #       ( 浪4的结构运行总量 > 浪5中的子浪4 * 0.618 ) and
        #   )
        #
        wave4_gross_price_mov_greater_than_wave5_child24 = self.is_valid_subwave_relation(
            parent_wave_gross_price_movement=wave4_gross_price_mov,
            verified_wave_set=wave5_verified_wave_set,
        )
        if not wave4_gross_price_mov_greater_than_wave5_child24:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: wave4_gross_price_mov_greater_than_wave5_child24={ wave4_gross_price_mov_greater_than_wave5_child24 }, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        return None, True

    def is_valid_subwave_relation(
        self,
        parent_wave_gross_price_movement: float,
        verified_wave_set: Set[ElliottWave],
    ) -> bool:
        """
        判断父浪x结构运行总量与父浪y中的2，4子浪的结构运行总量是否合格

        Returns:
            bool
        """
        child_payload = self.job_payload.derive(
            timeframe=self.job_payload.child_timeframe,
            child_timeframe=None,
        )
        err_c, is_termination_child_timeframe = StructureUtil.is_valid_termination_timeframe(child_payload)
        if is_termination_child_timeframe:
            return True

        if not DNextsTypeUtil.is_number(parent_wave_gross_price_movement):
            return False
        if not isinstance(verified_wave_set, set) or 0 == len(verified_wave_set):
            return False

        #
        for child_elliott_wave in verified_wave_set:
            if (
                parent_wave_gross_price_movement > child_elliott_wave.subwaves[1].gross_price_movement
                or parent_wave_gross_price_movement > child_elliott_wave.subwaves[3].gross_price_movement
            ):
                if (
                    parent_wave_gross_price_movement > child_elliott_wave.subwaves[1].gross_price_movement * 0.618
                    and parent_wave_gross_price_movement > child_elliott_wave.subwaves[3].gross_price_movement * 0.618
                ):
                    #   父浪x的结构运行总量 > 父浪y中的子浪2 or 父浪x的结构运行总量 > 父浪y中的子浪4
                    #   同时满足：
                    #       ( 父浪x的结构运行总量 > 父浪y中的子浪2 * 0.618 ) and
                    #       ( 父浪x的结构运行总量 > 父浪y中的子浪4 * 0.618 ) and
                    return True
        #
        return False


def _child_attempt(structure: str, payload: JobPayload, err: Optional[str], wave_set: Optional[Set[ElliottWave]]) -> dict:
    summary = result_summary(err, wave_set)
    return {
        "structure": structure,
        "job_id": payload.job_id,
        "wave_type": payload.wave_type.value if hasattr(payload.wave_type, "value") else str(payload.wave_type),
        **summary,
    }


def _emit_child_verify_fail(
    *,
    parent_payload: JobPayload,
    elliott_wave: ElliottWave,
    child_payload: JobPayload,
    parent_structure: str,
    attempts: list[dict],
    final_reason: str,
    error_summary: str,
) -> None:
    context = payload_context(
        child_payload,
        parent_structure=parent_structure,
        parent_timeframe=parent_payload.timeframe,
        parent_wave_type=parent_payload.wave_type,
        parent_job_id=parent_payload.job_id,
        parent_candidate_id=elliott_wave.candidate_id,
        child_timeframe=parent_payload.child_timeframe,
        attempts=attempts,
        final_reason=final_reason,
        error_summary=summarize_error(error_summary),
    )
    context.update(wave_context(elliott_wave))
    AnalysisEventLogger.emit("CHILD_VERIFY_FAIL", context, level="WARNING")
