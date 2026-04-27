from __future__ import annotations
import gc
from typing import TYPE_CHECKING, Set

from typing import Optional, Tuple

import ray
from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.rule_validator import RuleValidator
from rules.conditions.sideways_double_rule import SidewaysDoubleRule
from structures.structure_builder import StructureBuilder
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range
from utils.structure_util import StructureUtil

if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   双重横向结构 W-X-Y
#
class SidewaysDoubleStructure(StructureBuilder):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        #   查找可能的调整
        err, find_waves = self.build_corrective3_waves(wxy_wave=True)
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to detect corrective/SidewaysDoubleStructure wave : pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, err={err}"
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, None)

        #
        find_wave_count = len(find_waves)

        #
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
        up_sideways_double_rule = SidewaysDoubleRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)
        return validator.check_rule(up_sideways_double_rule)

    #
    #   check children
    #
    def check_children(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:

        job_payload = self.job_payload
        subwaves = elliott_wave.subwaves

        #   waveW, waveX, waveY
        #   开始/结束时间戳
        waveW_timestamp_start = subwaves[0].timestamp_start
        waveW_timestamp_extreme = subwaves[0].timestamp_end
        waveX_timestamp_start = subwaves[1].timestamp_start
        waveX_timestamp_extreme = subwaves[1].timestamp_end
        waveY_timestamp_start = subwaves[2].timestamp_start
        waveY_timestamp_extreme = subwaves[2].timestamp_end
        waveX_gross_price_movement = subwaves[1].gross_price_movement
        waveY_gross_price_movement = subwaves[2].gross_price_movement

        #
        #   🍏🚦 浪W 可以是任何修正形态，但不能是三角形、双重或三重结构
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿
        #   不能的修正结构：收敛三角形、扩张三角形、双重横向结构图、三重横向结构
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEW,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveW_timestamp_start,
            timestamp_end=waveW_timestamp_extreme,
        )
        err, structure_type_list, waveW_matches = StructureUtil.detect_allowed_child_structures(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=[
                DNextsEnumWaveType.FLAT,
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveW, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveW_timestamp_start}, timestamp_end={waveW_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        if not StructureUtil.has_non_failure_child_candidate(waveW_matches):
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveW, "
                f"Wave C of W cannot be a failure, truncated fifth wave, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveW_timestamp_start}, timestamp_end={waveW_timestamp_extreme}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #   浪W 是否是锯齿结构
        is_wave_w_zigzag = any(
            s
            in {
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            }
            for s in structure_type_list
        )

        #
        #   🍏🚦 浪X 可以是任何修正形态，但不能是三角形、双重或三重结构
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿
        #   不能的修正结构：收敛三角形、扩张三角形、双重横向结构图、三重横向结构
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEX,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveX_timestamp_start,
            timestamp_end=waveX_timestamp_extreme,
        )
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=[
                DNextsEnumWaveType.FLAT,
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveX, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveX_timestamp_start}, timestamp_end={waveX_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🍏🚦 浪Y 可以是除 双重横向结构、三重横向结构或三角形 之外的任何修正形态，但如果 浪W 是锯齿形，那么 浪Y 不能是锯齿形
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿
        #   不能的修正结构：收敛三角形、扩张三角形、双重横向结构图、三重横向结构
        #
        if is_wave_w_zigzag:
            allowed_structures = [
                DNextsEnumWaveType.FLAT,
            ]
        else:
            allowed_structures = [
                DNextsEnumWaveType.FLAT,
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ]
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEY,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveY_timestamp_start,
            timestamp_end=waveY_timestamp_extreme,
        )
        err, structure_type_list, waveY_matches = StructureUtil.detect_allowed_child_structures(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=allowed_structures,
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveY, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveY_timestamp_start}, timestamp_end={waveY_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        if not StructureUtil.has_non_failure_child_candidate(waveY_matches):
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveY, "
                f"Wave C of Y cannot be a failure, truncated fifth wave, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveY_timestamp_start}, timestamp_end={waveY_timestamp_extreme}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🍏 除非 浪Y 是三角形，否则，浪Y 的结构运行总量必须大于或等于 浪X
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEY,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveY_timestamp_start,
            timestamp_end=waveY_timestamp_extreme,
        )
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=[
                DNextsEnumWaveType.TRIANGLE_CONTRACTING,
                DNextsEnumWaveType.TRIANGLE_EXPANDING,
            ],
        )
        is_wave_y_triangle = err is None and isinstance(structure_type_list, list)
        if not is_wave_y_triangle:
            #   不是三角形
            if waveY_gross_price_movement < waveX_gross_price_movement:
                #   浪Y 的结构运行总量必须 < 浪X
                msg = (
                    f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveY("
                    f"waveY_gross_price_movement={waveY_gross_price_movement} < waveX_gross_price_movement={waveX_gross_price_movement}), "
                    f"is_wave_y_triangle={is_wave_y_triangle}, "
                    f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                    f"timestamp_start={waveY_timestamp_start}, timestamp_end={waveY_timestamp_extreme}, err={err}"
                )
                DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
                return (msg, False)

        #
        return None, True
