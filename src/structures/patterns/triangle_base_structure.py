from __future__ import annotations
import gc
from typing import TYPE_CHECKING, Set

from typing import Optional, Tuple

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.geometries.triangle_geometry_base_checker_v2 import TriangleGeometryBaseCheckerV2
from rules.rule_validator import RuleValidator
from rules.conditions.triangle_base_rule import TriangleBaseRule
from structures.structure_builder import StructureBuilder
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range
from utils.structure_util import StructureUtil

if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   三角形基础结构
#   三角形（Triangle）是一种常见的五浪结构，标记为 A-B-C-D-E，方向通常与主趋势相反，属于调整性质的波浪形态。
#   三角形结构运行在两条通道线之间，这两条通道线分别连接 浪A 与 浪C，以及 浪B 与 浪D。
#   A-B-C-D-E
#
class TriangleBaseStructure(StructureBuilder):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        #   查找可能的调整
        #   将返回 [ [1,2,3,4,5],[1,2,3,4,5],... ]
        err, find_waves = self.build_corrective5_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to detect corrective/TriangleBaseStructure wave : pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, err={err}"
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
        up_triangle_base_rule = TriangleBaseRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)
        return validator.check_rule(up_triangle_base_rule)

    #
    #   check geometries
    #
    def check_geometries(
        self,
        elliott_wave: ElliottWave,
    ) -> Tuple[Optional[str], bool]:
        """
        检查几何特性
        """
        job_payload = self.job_payload
        #
        #   几何形状检查
        #
        geometry_checker = TriangleGeometryBaseCheckerV2(elliott_wave=elliott_wave)
        geometry_result = geometry_checker.validate()
        if not geometry_result["is_valid_channel"]:
            #   规则1 -
            #   💎 通道线（A-C 与 B-D）必须呈现收敛或发散状态，不能保持平行
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 🍉 the channel lines (A-C and B-D) "
                f"do not show convergence or divergence; they are already parallel, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        if not geometry_result["is_all_waves_bcd_within_channel_tolerance"]:
            #   规则2 -
            #   💎 浪B、浪C 和 浪D 的价格波动不得超过以 浪C长度为基准的 A-C 线和 B-D 线通道外侧 10%的范围
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 🍉 waves B, C, and D’s "
                f"price fluctuations exceed the outer 10% range of the A-C and B-D channel lines, which are based on the length of Wave C, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        if not geometry_result["is_wave_e_within_bd_channel_tolerance"]:
            #   规则3 -
            #   💎 浪E不得突破B-D线，若突破，幅度不得超过浪D长度的10%
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 🍉 wave E breaks through the B-D "
                f"channel line or its price fluctuation exceeds 10% of the length of Wave D, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        if DNextsEnumWaveType.TRIANGLE_EXPANDING == job_payload.wave_type:
            #   仅仅针对扩张三角形
            if not geometry_result["et_is_wave_a_within_ac_channel_tolerance"]:
                #   规则4 -
                #   💎 🍎 在扩张三角形（ET）中，浪A的价格波动必须保持在A-C通道内，或者最多只能超出该通道不超过浪B价格幅度的10%
                msg = (
                    f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 🍉 wave A breaks through "
                    f"the A-C channel line or its price fluctuation exceeds 10% of the length of Wave B, "
                    f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
                )
                DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
                return (msg, False)

        if not geometry_result["is_valid_ct_et_intersections"]:
            #   规则5 -
            #   💎 通道线的交点必须位于收敛三角形（CT）结束之后，并且在扩张三角形（ET）开始之前
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 🍉 the intersection of the "
                f"channel lines fails to occur both beyond the end of a CT and before the beginning of an ET, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        if not geometry_result["is_channel_intersection_within_future_limit"]:
            #   规则6 -
            #   💎 通道线在未来相交的位置，最多不得超过浪E长度的6倍
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 🍉 the point where the "
                f"channel lines intersect in the future exceeds six times the length of Wave E, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        return None, True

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
        waveB_timestamp_start = subwaves[1].timestamp_start
        waveB_timestamp_extreme = subwaves[1].timestamp_end

        #
        #   💎 浪B必须是基于锯齿形态的结构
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
                DNextsEnumWaveType.ZIGZAG,
                DNextsEnumWaveType.ZIGZAG_DOUBLE,
                DNextsEnumWaveType.ZIGZAG_TRIPLE,
            ],
        )
        if err is not None:
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid waveB, "
                f"pair={job_payload.pair}, timeframe={job_payload.timeframe}, child_timeframe={job_payload.child_timeframe}, "
                f"timestamp_start={waveB_timestamp_start}, timestamp_end={waveB_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        #
        return None, True
