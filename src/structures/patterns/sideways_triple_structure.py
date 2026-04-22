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
from rules.conditions.sideways_triple_rule import SidewaysTripleRule
from structures.patterns.sideways_double_structure import SidewaysDoubleStructure
from structures.structure_builder import StructureBuilder
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from utils.structure_util import StructureUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range

if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   三重横向整理 W-X-Y-XX-Z
#
class SidewaysTripleStructure(StructureBuilder):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        #   查找可能的调整
        #   将返回 [ [waveW,waveX,waveY,waveXX,waveZ],[waveW,waveX,waveY,waveXX,waveZ],... ]
        err, find_waves = self.build_corrective5_waves(wxyxxz_wave=True)
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to detect corrective/SidewaysTripleStructure wave : err={err}"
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
        #
        up_sideways_double_rule = SidewaysDoubleRule()
        up_sideways_triple_rule = SidewaysTripleRule()

        #
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)
        #   检查 w-x-y 子浪
        err1, up_sideways_double_valid_rules = validator.check_rule(up_sideways_double_rule)
        #   检查 -xx-z 子浪
        err2, up_sideways_triple_valid_rules = validator.check_rule(up_sideways_triple_rule)
        #
        DNextsLogUtil.trace(
            f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 🐬 check rule, up_sideways_double_valid_rules={ up_sideways_double_valid_rules }, up_sideways_triple_valid_rules={up_sideways_triple_valid_rules}"
        )
        valid_rules = up_sideways_double_valid_rules and up_sideways_triple_valid_rules
        if valid_rules:
            return None, True
        else:
            return f"up_sideways_double_valid_rules: { err1 }, up_sideways_triple_valid_rules: {err2}", False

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
        #   检查 w-x-y 子浪
        #
        sideways_double_payload = StructureUtil.with_fixed_compute_window(
            job_payload=self.job_payload,
            wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE,
            timeframe=self.job_payload.timeframe,
        )
        err, up_sideways_double_valid_children = SidewaysDoubleStructure(job_payload=sideways_double_payload).check_children(
            elliott_wave=elliott_wave
        )
        if not up_sideways_double_valid_children:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid w-x-y, "
                f"up_sideways_double_valid_children={up_sideways_double_valid_children}, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   浪W，浪X，浪Y，浪XX，浪Z
        #   0,  1,   2,  3,   4
        #   开始/结束时间戳
        #
        waveY_timestamp_start = subwaves[2].timestamp_start
        waveY_timestamp_extreme = subwaves[2].timestamp_end
        waveXX_timestamp_start = subwaves[3].timestamp_start
        waveXX_timestamp_extreme = subwaves[3].timestamp_end
        waveZ_timestamp_start = subwaves[4].timestamp_start
        waveZ_timestamp_extreme = subwaves[4].timestamp_end

        #   浪Y 是不是锯齿形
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
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        is_wave_y_zigzag = err is None
        # DNextsLogUtil.debug(
        #     f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: waveY is_wave_y_zigzag={is_wave_y_zigzag}, pair={self.job_payload.pair}, timeframe={self.job_payload.timeframe}, child_timeframe={self.child_timeframe}, timestamp_start={waveY_timestamp_start}, timestamp_end={waveY_timestamp_extreme}"
        # )

        #
        #   🍎🚦 浪XX 可以是任何修正形态，但不能是三角形、双重或三重结构
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、
        #   不能的修正结构：三角形（收敛三角形、扩张三角形）、双重横向结构图、三重横向结构
        #
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEXX,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveXX_timestamp_start,
            timestamp_end=waveXX_timestamp_extreme,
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
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveXX, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveXX_timestamp_start}, timestamp_end={waveXX_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   🍎🚦 浪Z 可以是任何修正形态，不能是双重横向结构或三重横向结构，如果 浪Y 是锯齿形，浪Z 则不能是锯齿形
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、收敛三角形、扩张三角形
        #   不能的修正结构：双重横向结构图、三重横向结构
        #
        allowed_structures = [
            DNextsEnumWaveType.FLAT,
            DNextsEnumWaveType.TRIANGLE_CONTRACTING,
            DNextsEnumWaveType.TRIANGLE_EXPANDING,
            DNextsEnumWaveType.ZIGZAG,
            DNextsEnumWaveType.ZIGZAG_DOUBLE,
            DNextsEnumWaveType.ZIGZAG_TRIPLE,
        ]
        if is_wave_y_zigzag:
            allowed_structures = [
                DNextsEnumWaveType.FLAT,
                DNextsEnumWaveType.TRIANGLE_CONTRACTING,
                DNextsEnumWaveType.TRIANGLE_EXPANDING,
            ]
        child_job_payload = job_payload.derive_child(
            child_label=DNextsEnumSubwaveLabel.WAVEZ,
            parent_job_id=job_payload.job_id,
            parent_candidate_id=elliott_wave.candidate_id,
            timestamp_start=waveZ_timestamp_start,
            timestamp_end=waveZ_timestamp_extreme,
        )
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=child_job_payload,
            allowed_structures=allowed_structures,
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveZ, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveZ_timestamp_start}, timestamp_end={waveZ_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        return None, True
