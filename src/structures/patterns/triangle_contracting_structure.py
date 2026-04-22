from __future__ import annotations
import gc
from typing import TYPE_CHECKING, Set

from typing import Optional, Tuple

import ray

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.conditions.triangle_base_rule import TriangleBaseRule
from rules.rule_validator import RuleValidator
from rules.conditions.triangle_contracting_rule import TriangleContractingRule
from structures.patterns.triangle_base_structure import TriangleBaseStructure
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range
from utils.structure_util import StructureUtil

if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   CT = 收敛三角形（Contracting Triangle）
#   A-B-C-D-E
#
class TriangleContractingStructure(TriangleBaseStructure):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        err, super_verified_wave_set = super().detect_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to call super()->detect, pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, err={err}"
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return err, None

        #
        find_waves = list(super_verified_wave_set)
        del super_verified_wave_set
        find_wave_count = len(find_waves)

        #
        verified_wave_set: Set[ElliottWave]
        err, verified_wave_set = self.validate_waves(find_waves)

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
            return err, None

    #
    #   check rules
    #
    def check_rules(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:
        triangle_base_rule = TriangleBaseRule()
        triangle_contracting_rule = TriangleContractingRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)

        base_err, base_valid_rules = validator.check_rule(triangle_base_rule)
        contracting_err, contracting_valid_rules = validator.check_rule(triangle_contracting_rule)

        valid_rules = base_valid_rules and contracting_valid_rules

        err = None
        if base_err and contracting_err:
            err = f"{base_err},,,{contracting_err}"
        else:
            err = base_err or contracting_err

        return err, valid_rules

    #
    #   check children
    #
    def check_children(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:

        #
        job_payload = self.job_payload
        subwaves = elliott_wave.subwaves

        #   浪A，浪C 的开始/结束时间戳
        waveA_timestamp_start = subwaves[0].timestamp_start
        waveA_timestamp_extreme = subwaves[0].timestamp_end
        waveC_timestamp_start = subwaves[2].timestamp_start
        waveC_timestamp_extreme = subwaves[2].timestamp_end
        waveD_timestamp_start = subwaves[3].timestamp_start
        waveD_timestamp_extreme = subwaves[3].timestamp_end
        waveE_timestamp_start = subwaves[4].timestamp_start
        waveE_timestamp_extreme = subwaves[4].timestamp_end

        #
        #   🍏 收敛三角形（CT）的浪A 始终是基于 锯齿形结构 或 平台型结构
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEA,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveA_timestamp_start,
            timestamp_end=waveA_timestamp_extreme,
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
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveA, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveA_timestamp_start}, timestamp_end={waveA_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        #   🍏🚦 收敛三角形（CT）的 浪C 可以是任何调整型结构，但不得是三角形
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、双重横向结构图、三重横向结构
        #   不能的修正结构：收敛三角形、扩张三角形
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEC,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveC_timestamp_start,
            timestamp_end=waveC_timestamp_extreme,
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
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveC, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveC_timestamp_start}, timestamp_end={waveC_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🍏🚦 收敛三角形（CT）的浪D可以是任何调整型结构，但不得是三角形
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、双重横向结构图、三重横向结构
        #   不能的修正结构：收敛三角形、扩张三角形
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVED,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveD_timestamp_start,
            timestamp_end=waveD_timestamp_extreme,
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
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveD, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveD_timestamp_start}, timestamp_end={waveD_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🍏 收敛三角形（CT）的浪E可以是另一个收敛三角形（CT）或锯齿形态家族的结构
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEE,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveE_timestamp_start,
            timestamp_end=waveE_timestamp_extreme,
        )
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=[
                DNextsEnumWaveType.TRIANGLE_CONTRACTING,
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveE, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveE_timestamp_start}, timestamp_end={waveE_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        return None, True
