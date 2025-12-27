from __future__ import annotations
import gc
from typing import Set
from typing import Optional, Tuple

import ray

from enums.enum_subwave_label import EnumSubwaveLabel
from models.job_payload import JobPayload
from rules.rule_validator import RuleValidator
from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure
from structures.patterns.diagonal_ending_structure import DiagonalEndingStructure
from utils.log_util import LogUtil
from utils.sys_util import SysUtil

from models.elliott_wave import ElliottWave


#
#   引导楔形
#
@ray.remote
class DiagonalLeadingStructure(DiagonalBaseStructure):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        err, super_verified_wave_set = super().detect_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: failed to call super()->detect, pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, err={err}"
            LogUtil.warning(msg)
            return msg, super_verified_wave_set

        # #
        find_waves = list(super_verified_wave_set)
        del super_verified_wave_set
        find_wave_count = len(find_waves)

        #
        verified_wave_set: Set[ElliottWave]
        validation_err, verified_wave_set = self.validate_waves(find_waves)

        del find_waves  # 删除变量引用
        gc.collect()  # 强制回收

        #
        verified_wave_count = len(verified_wave_set) if isinstance(verified_wave_set, set) else 0
        LogUtil.debug(
            f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: ⚡️⚡️⚡️{ '✅' if verified_wave_count > 0 else '🟤' } verified_wave_count={verified_wave_count}/find_wave_count={find_wave_count} waves were detected, pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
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
        up_diagonal_leading_rule = DiagonalLeadingRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)
        return validator.check_rule(up_diagonal_leading_rule)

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
        child_job_payload = job_payload.derive_child(
            child_label=EnumSubwaveLabel.WAVE1,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave1_timestamp_start,
            timestamp_end=wave1_timestamp_extreme,
        )
        err, wave1_detected_waves = ray.get(ImpulseStructure.remote(job_payload=child_job_payload).detect.remote())
        if err is not None:
            err, wave1_detected_waves = ray.get(DiagonalLeadingStructure.remote(job_payload=child_job_payload).detect.remote())
            if err is not None:
                msg = (
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                    f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                    f"timestamp_start={wave1_timestamp_start}, timestamp_end={wave1_timestamp_extreme}, err={err}"
                )
                LogUtil.warning(msg)
                return (msg, False)

        #
        #   浪3 子浪探索
        #   💚 引导楔形（LD）中的浪3必须是一个推动浪（Impulse）
        #
        child_job_payload = job_payload.derive_child(
            child_label=EnumSubwaveLabel.WAVE3,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave3_timestamp_start,
            timestamp_end=wave3_timestamp_extreme,
        )
        err, wave3_detected_waves = ray.get(ImpulseStructure.remote(job_payload=child_job_payload).detect.remote())
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={wave3_timestamp_start}, timestamp_end={wave3_timestamp_extreme}, err={err}"
            )
            LogUtil.warning(msg)
            return (msg, False)

        #
        #   浪5 子浪探索
        #   💚 引导楔形（LD）中的浪5必须是一个推动浪（Impulse）或终结楔形（ED）
        #
        child_job_payload = job_payload.derive_child(
            child_label=EnumSubwaveLabel.WAVE5,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timeframe=job_payload.child_timeframe,
            child_timeframe=None,
            timestamp_start=wave5_timestamp_start,
            timestamp_end=wave5_timestamp_extreme,
        )
        err, wave5_detected_waves = ray.get(ImpulseStructure.remote(job_payload=job_payload).detect.remote())
        if err is not None:
            err, wave5_detected_waves = ray.get(DiagonalEndingStructure.remote(job_payload=job_payload).detect.remote())
            if err is not None:
                msg = (
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid { child_job_payload.child_label.wave_name }, "
                    f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                    f"timestamp_start={wave5_timestamp_start}, timestamp_end={wave5_timestamp_extreme}, err={err}"
                )
                LogUtil.warning(msg)
                return (msg, False)

        #
        return None, True
