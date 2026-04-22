from __future__ import annotations
import gc
from typing import TYPE_CHECKING, Set

from typing import Optional, Tuple
from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker
from rules.rule_validator import RuleValidator
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from structures.structure_builder import StructureBuilder
from dnextsutils.utils import DNextsLogUtil, DNextsRuntimeUtil
from dnextsutils.utils import DNextsSysUtil
from utils.analysis_log_context import prefix_embedded_timestamp_range
from utils.structure_util import StructureUtil


if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   楔形（LD，TD）的基础类
#
class DiagonalBaseStructure(StructureBuilder):
    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    #
    def detect_waves(self) -> Tuple[Optional[str], Optional[Set[ElliottWave]]]:

        #   查找可能的浪列表
        #   将返回 [ [1,2,3,4,5],[1,2,3,4,5],... ]
        err, find_waves = self.build_motive_waves()
        if err is not None:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to detect motive 12345 wave, pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, err={err}"
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, None)

        #
        find_wave_count = len(find_waves)
        verified_wave_set: Set[ElliottWave]
        validation_err, verified_wave_set = self.validate_waves(find_waves)

        del find_waves  # 删除变量引用
        DNextsRuntimeUtil.maybe_collect_garbage()  # 强制进行垃圾回收

        #
        verified_wave_count = len(verified_wave_set) if isinstance(verified_wave_set, set) else 0
        DNextsLogUtil.debug(
            f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: ⚡️⚡️⚡️{ '✅' if verified_wave_count > 0 else '🟤' } verified_wave_count={verified_wave_count}/find_wave_count={find_wave_count} waves were detected, , pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}"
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
        """
        验证所有规则

        Return
            err         - str
            valid_rules - bool
        """
        up_diagonal_base_rule = DiagonalBaseRule()
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=self.job_payload)
        return validator.check_rule(up_diagonal_base_rule)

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
        #   几何检查
        #
        geometry_checker = DiagonalGeometryChecker(elliott_wave=elliott_wave)
        if not geometry_checker.check_diagonals_within_channel():
            #   规则1 -
            #   💎 楔形结构必须运行在两条通道线之间，或其偏离不得超过整体价格运动幅度的10%
            #   每个浪的 high/low 必须落在通道线之间或距离上下轨不超过 gross movement 的10%
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: check_diagonals_within_channel={ False }, "
                f"the structure did not unfold within the two channel lines, or its deviation exceeded 10% of the total price movement range, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        if not geometry_checker.check_channel_lines_converge():
            #   规则2 -
            #   💎 楔形结构的通道线必须收敛，且须朝同一方向倾斜，且不得为水平线
            #   通道线是否收敛且斜率同向且非水平
            #   通道上下轨是否斜率方向相同；是否相交（收敛）；斜率不能为0（排除水平线）
            #
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: check_channel_lines_converge={ False }, "
                f"the channel lines of the formation failed to converge, were not inclined in the same direction, or were completely horizontal, "
                f"pair={job_payload.pair}, exchange={job_payload.exchange}, timeframe={job_payload.timeframe}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return (msg, False)

        if not geometry_checker.check_intersection_beyond_pattern():
            #   规则2 -
            #   💎 楔形结构的通道线必须收敛，且须朝同一方向倾斜，且不得为水平线
            #   通道交点是否在浪5之后且不超过4个浪长度
            #   通道上下轨延长线交点是否出现在浪5之后，且不超过4个浪单位的距离
            #
            #   pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}
            msg = (
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: check_intersection_beyond_pattern={ False }, "
                f"the channel lines of the formation failed to converge, were not inclined in the same direction, or were completely horizontal, "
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

        job_payload = self.job_payload
        subwaves = elliott_wave.subwaves

        #   浪1，浪2，浪3，浪4，浪5 的开始/结束时间戳
        wave1_timestamp_start = subwaves[0].timestamp_start
        wave1_timestamp_extreme = subwaves[0].timestamp_end
        wave2_timestamp_start = subwaves[1].timestamp_start
        wave2_timestamp_extreme = subwaves[1].timestamp_end
        wave4_timestamp_start = subwaves[3].timestamp_start
        wave4_timestamp_extreme = subwaves[3].timestamp_end
        wave5_timestamp_start = subwaves[4].timestamp_start
        wave5_timestamp_extreme = subwaves[4].timestamp_end

        #
        #   💎🚦 浪2可以是任何一种调整形态，但不得为三角形（Triangle）
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、双重横向结构图、三重横向结构
        #   不能的修正结构：收敛三角形、扩张三角形
        #
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=self.job_payload.derive_child(
                child_label=DNextsEnumSubwaveLabel.WAVE2,
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,
                timestamp_start=wave2_timestamp_start,
                timestamp_end=wave2_timestamp_extreme,
            ),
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
                f"pair={self.job_payload.pair}, timeframe={self.job_payload.timeframe}, child_timeframe={self.job_payload.child_timeframe}, "
                f"timestamp_start={wave2_timestamp_start}, timestamp_end={wave2_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   💎🚦 浪4可以是任意一种调整形态
        #   允许的修正结构：平台、锯齿、双锯齿、三锯齿、收敛三角形、扩张三角形、双重横向结构图、三重横向结构
        #   不能的修正结构：
        #
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=self.job_payload.derive_child(
                child_label=DNextsEnumSubwaveLabel.WAVE4,
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,
                timestamp_start=wave4_timestamp_start,
                timestamp_end=wave4_timestamp_extreme,
            ),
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
                f"pair={self.job_payload.pair}, timeframe={self.job_payload.timeframe}, child_timeframe={self.job_payload.child_timeframe}, "
                f"timestamp_start={wave4_timestamp_start}, timestamp_end={wave4_timestamp_extreme}, err={err}"
            )
            DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
            return msg, False

        #
        #   💎 如果浪1是引导楔形（LD），则浪5不得为终结楔形（ED）
        #
        err, structure_type_list = StructureUtil.any_allowed_child_structure(
            elliott_wave=elliott_wave,
            job_payload=self.job_payload.derive_child(
                child_label=DNextsEnumSubwaveLabel.WAVE1,
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,
                timestamp_start=wave1_timestamp_start,
                timestamp_end=wave1_timestamp_extreme,
            ),
            allowed_structures=[
                DNextsEnumWaveType.DIAGONAL_LEADING,
            ],
        )
        if err is None and isinstance(structure_type_list, list):
            #   经检测：浪1是 引导楔形（LD）
            err, structure_type_list = StructureUtil.any_allowed_child_structure(
                elliott_wave=elliott_wave,
                job_payload=self.job_payload.derive_child(
                    child_label=DNextsEnumSubwaveLabel.WAVE5,
                    parent_job_id=job_payload.job_id,
                    parent_candidate_id=elliott_wave.candidate_id,
                    timestamp_start=wave5_timestamp_start,
                    timestamp_end=wave5_timestamp_extreme,
                ),
                allowed_structures=[
                    DNextsEnumWaveType.DIAGONAL_ENDING,
                ],
            )
            if err is None and isinstance(structure_type_list, list):
                #   浪5不得为终结楔形（ED）
                msg = (
                    f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave5, "
                    f"pair={self.job_payload.pair}, timeframe={self.job_payload.timeframe}, child_timeframe={self.job_payload.child_timeframe}, "
                    f"timestamp_start={wave5_timestamp_start}, timestamp_end={wave5_timestamp_extreme}, err={err}"
                )
                DNextsLogUtil.warning(prefix_embedded_timestamp_range(msg))
                return (msg, False)

        #
        return None, True
