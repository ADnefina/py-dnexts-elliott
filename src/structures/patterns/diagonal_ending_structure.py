from __future__ import annotations
import gc
from typing import TYPE_CHECKING, Set
from typing import Optional, Tuple

import ray


from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.rule_validator import RuleValidator
from rules.conditions.diagonal_ending_rule import DiagonalEndingRule
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range
from utils.structure_util import StructureUtil

if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   UpEndingDiagonal
#
class DiagonalEndingStructure(DiagonalBaseStructure):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        err, super_verified_wave_set = super().detect_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to call super()->detect, pair={self.job_payload.pair}, timeframe={self.job_payload.timeframe}, err={err}"
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, None

        #
        find_waves = list(super_verified_wave_set)
        del super_verified_wave_set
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
        diagonal_base_rule = DiagonalBaseRule()
        diagonal_ending_rule = DiagonalEndingRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)

        base_err, base_valid_rules = validator.check_rule(diagonal_base_rule)
        ending_err, ending_valid_rules = validator.check_rule(diagonal_ending_rule)

        valid_rules = base_valid_rules and ending_valid_rules

        err = None
        if base_err and ending_err:
            err = f"{base_err},,,{ending_err}"
        else:
            err = base_err or ending_err

        return err, valid_rules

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
        wave1_timestamp_start = subwaves[0].timestamp_start
        wave1_timestamp_extreme = subwaves[0].timestamp_end
        wave3_timestamp_start = subwaves[2].timestamp_start
        wave3_timestamp_extreme = subwaves[2].timestamp_end
        wave5_timestamp_start = subwaves[4].timestamp_start
        wave5_timestamp_extreme = subwaves[4].timestamp_end

        #
        #   ♦️终结楔形（ED）中的 浪1 必须属于锯齿形类别（Zigzag family）结构
        #
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=job_payload.derive_child(
                child_label=DNextsEnumSubwaveLabel.WAVE1,
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,
                timestamp_start=wave1_timestamp_start,
                timestamp_end=wave1_timestamp_extreme,
            ),
            allowed_structures=[
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave1, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave1_timestamp_start}, timestamp_end={wave1_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        #   ♦️终结楔形（ED）中的 浪3 必须属于锯齿形类别（Zigzag family）结构
        #
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=job_payload.derive_child(
                child_label=DNextsEnumSubwaveLabel.WAVE3,
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,
                timestamp_start=wave3_timestamp_start,
                timestamp_end=wave3_timestamp_extreme,
            ),
            allowed_structures=[
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave3, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave3_timestamp_start}, timestamp_end={wave3_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        #   ♦️终结楔形（ED）中的浪5必须属于锯齿形类别（Zigzag family）结构
        #
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=job_payload.derive_child(
                child_label=DNextsEnumSubwaveLabel.WAVE5,
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,
                timestamp_start=wave5_timestamp_start,
                timestamp_end=wave5_timestamp_extreme,
            ),
            allowed_structures=[
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave5, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave5_timestamp_start}, timestamp_end={wave5_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        return None, True
