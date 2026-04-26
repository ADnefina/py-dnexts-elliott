from __future__ import annotations
import gc
from typing import Set
from typing import Optional, Tuple

import ray

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.rule_validator import RuleValidator
from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure
from structures.patterns.diagonal_ending_structure import DiagonalEndingStructure
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range
from utils.structure_util import StructureUtil

from models.elliott_wave import ElliottWave


#
#   引导楔形
#
class DiagonalLeadingStructure(DiagonalBaseStructure):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        err, super_verified_wave_set = super().detect_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to call super()->detect, pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, err={err}"
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, super_verified_wave_set

        # #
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
        diagonal_leading_rule = DiagonalLeadingRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)

        base_err, base_valid_rules = validator.check_rule(diagonal_base_rule)
        leading_err, leading_valid_rules = validator.check_rule(diagonal_leading_rule)

        valid_rules = base_valid_rules and leading_valid_rules

        err = None
        if base_err and leading_err:
            err = f"{base_err},,,{leading_err}"
        else:
            err = base_err or leading_err

        return err, valid_rules

    #
    #   check children
    #
    def check_children(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:

        #
        from structures.patterns.impulse_structure import ImpulseStructure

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
        #   浪1 子浪探索
        #   💚 引导楔形（LD）中的浪1必须是一个推动浪（Impulse）或另一个引导楔形（LD）
        #
        wave1_is_leading_diagonal = False
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVE1,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave1_timestamp_start,
            timestamp_end=wave1_timestamp_extreme,
        )
        impulse_child_payload = StructureUtil.with_fixed_compute_window(
            job_payload=child_job_payload,
            wave_type=DNextsEnumWaveType.IMPULSE,
            timeframe=job_payload.child_timeframe,
        )
        err, wave1_detected_waves = ImpulseStructure(job_payload=impulse_child_payload).detect()
        if err is not None:
            diagonal_child_payload = StructureUtil.with_fixed_compute_window(
                job_payload=child_job_payload,
                wave_type=DNextsEnumWaveType.DIAGONAL_LEADING,
                timeframe=job_payload.child_timeframe,
            )
            err, wave1_detected_waves = DiagonalLeadingStructure(job_payload=diagonal_child_payload).detect()
            if err is None:
                #   wave1 是引导楔形
                wave1_is_leading_diagonal = True
            else:
                msg = (
                    f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                    f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                    f"timestamp_start={wave1_timestamp_start}, timestamp_end={wave1_timestamp_extreme}, err={err}"
                )
                DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
                return (msg, False)

        #
        #   浪3 子浪探索
        #   💚 引导楔形（LD）中的浪3必须是一个推动浪（Impulse）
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
        err, wave3_detected_waves = ImpulseStructure(job_payload=impulse_child_payload).detect()
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave3_timestamp_start}, timestamp_end={wave3_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        #   浪5 子浪探索
        #   💚 引导楔形（LD）中的浪5必须是一个推动浪（Impulse）或终结楔形（ED）
        #
        wave5_is_impulse = False
        wave5_is_ending_diagonal = False
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVE5,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave5_timestamp_start,
            timestamp_end=wave5_timestamp_extreme,
        )
        #   检测 wave5 是不是 DiagonalEndingStructure
        diagonal_child_payload = StructureUtil.with_fixed_compute_window(
            job_payload=child_job_payload,
            wave_type=DNextsEnumWaveType.DIAGONAL_ENDING,
            timeframe=job_payload.child_timeframe,
        )
        err, wave5_detected_waves = DiagonalEndingStructure(job_payload=diagonal_child_payload).detect()
        wave5_is_ending_diagonal = err is None

        #   检测 wave5 是不是 ImpulseStructure
        impulse_child_payload = StructureUtil.with_fixed_compute_window(
            job_payload=child_job_payload,
            wave_type=DNextsEnumWaveType.IMPULSE,
            timeframe=job_payload.child_timeframe,
        )
        err, wave5_detected_waves = ImpulseStructure(job_payload=impulse_child_payload).detect()
        wave5_is_impulse = err is None

        if not wave5_is_impulse and not wave5_is_ending_diagonal:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                f"pair={child_job_payload.pair}, timeframe={child_job_payload.timeframe}, child_timeframe={child_job_payload.child_timeframe}, "
                f"timestamp_start={wave5_timestamp_start}, timestamp_end={wave5_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        #   If Wave 1 is a LD then Wave 5 cannot be an ED.
        #
        if wave1_is_leading_diagonal and wave5_is_ending_diagonal:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: If Wave 1 is a LD then Wave 5 cannot be an ED, "
                f"pair={child_job_payload.pair}, timeframe={child_job_payload.timeframe}, child_timeframe={child_job_payload.child_timeframe}, "
                f"timestamp_start={wave5_timestamp_start}, timestamp_end={wave5_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        return None, True
