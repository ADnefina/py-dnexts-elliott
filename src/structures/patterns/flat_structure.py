from __future__ import annotations
import gc
from typing import TYPE_CHECKING, Set

from typing import Optional, Tuple

import ray

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.rule_validator import RuleValidator
from rules.conditions.flat_rule import FlatRule
from structures.structure_builder import StructureBuilder
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range
from utils.structure_util import StructureUtil

if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   平台型波浪 A-B-C
#
class FlatStructure(StructureBuilder):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        #   查找可能的浪列表
        err, find_waves = self.build_corrective3_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to detect FlatStructure wave : err={err}"
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, None)

        # #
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
        up_flat_rule = FlatRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)
        return validator.check_rule(up_flat_rule)

    #
    #   check children
    #
    def check_children(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:

        job_payload = self.job_payload
        subwaves = elliott_wave.subwaves

        #   浪1，浪3，浪5 的开始/结束时间戳
        waveA_timestamp_start = subwaves[0].timestamp_start
        waveA_timestamp_extreme = subwaves[0].timestamp_end
        waveB_timestamp_start = subwaves[1].timestamp_start
        waveB_timestamp_extreme = subwaves[1].timestamp_end
        waveC_timestamp_start = subwaves[2].timestamp_start
        waveC_timestamp_extreme = subwaves[2].timestamp_end

        #
        #   🚦浪A 可以是任何修正形态，但不能是三角形
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、双重横向结构图、三重横向结构
        #   不能的修正结构：收敛三角形、扩张三角形
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEA,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveA_timestamp_start,
            timestamp_end=waveA_timestamp_extreme,
        )
        err, structure_type_list, waveA_matches = StructureUtil.detect_allowed_child_structures(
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
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveA, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveA_timestamp_start}, timestamp_end={waveA_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🚦浪B 可以是任何修正形态，但不能是三角形。
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、双重横向结构图、三重横向结构
        #   不能的修正结构：收敛三角形、扩张三角形
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEB,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveB_timestamp_start,
            timestamp_end=waveB_timestamp_extreme,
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
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveB, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveB_timestamp_start}, timestamp_end={waveB_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   波浪C必须是一个推动浪（Impulse）或终结楔形（Ending Diagonal）
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEC,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveC_timestamp_start,
            timestamp_end=waveC_timestamp_extreme,
        )
        err, structure_type_list, waveC_matches = StructureUtil.detect_allowed_child_structures(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=[
                DNextsEnumWaveType.IMPULSE,
                DNextsEnumWaveType.DIAGONAL_ENDING,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveC, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveB_timestamp_start}, timestamp_end={waveB_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   PDF Rule:
        #   Disallow back to back failures.
        #
        waveA_has_non_failure = StructureUtil.has_non_failure_child_candidate(waveA_matches)
        waveC_has_non_failure = StructureUtil.has_non_failure_child_candidate(waveC_matches)
        if not waveA_has_non_failure and not waveC_has_non_failure:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveA/waveC, "
                f"back to back failures are not allowed, truncated fifth wave, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"waveA_timestamp_start={waveA_timestamp_start}, waveA_timestamp_end={waveA_timestamp_extreme}, "
                f"waveC_timestamp_start={waveC_timestamp_start}, waveC_timestamp_end={waveC_timestamp_extreme}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        return None, True
