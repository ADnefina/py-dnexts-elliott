from typing import Generator, List, Optional, Tuple
from typing import TYPE_CHECKING
import importlib
import ray
from enums.enum_check_type import EnumCheckType
from enums.enum_structure_type import STRUCTURE_CLASS_NAME_TYPE_MAP, is_valid_structure_class_name

from enums.enum_timeframe import EnumTimeframe, is_valid_enum_timeframe
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType, is_corrective_structure, is_motive_structure, is_valid_enum_wave_type
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from models.job_payload import JobPayload

from utils.sys_util import SysUtil
from utils.timeframe_util import TimeframeUtil
from utils.type_util import TypeUtil


if TYPE_CHECKING:
    from structures.structure_base import StructureBase


class StructureUtil:

    #
    #   获取无限制的最大的蜡烛数量
    #
    @staticmethod
    def get_unlimited_candle_range() -> Tuple[int, int]:
        return 9, 1024

    #
    #   根据时间周期和波浪类型，获得构成形态的蜡烛数量范围
    #
    @staticmethod
    def get_safe_candle_range(wave_type: EnumWaveType, timeframe: EnumTimeframe) -> Tuple[int, int]:
        """
        Returns:
            min_candles     - 安全稳妥的最小蜡烛数量
            max_candles     - 最多蜡烛数量
        """
        if not is_valid_enum_wave_type(wave_type):
            raise ValueError(
                f"StructureUtil.{ SysUtil.current_method_name() } :: invalid wave_type",
            )
        if not is_valid_enum_timeframe(timeframe):
            raise ValueError(
                f"StructureUtil.{ SysUtil.current_method_name() } :: invalid timeframe",
            )

        # 基础安全最少蜡烛数
        base_min = {
            EnumWaveType.IMPULSE: 15,
            EnumWaveType.DIAGONAL_LEADING: 15,
            EnumWaveType.DIAGONAL_ENDING: 15,
            EnumWaveType.TRIANGLE_CONTRACTING: 15,
            EnumWaveType.TRIANGLE_EXPANDING: 15,
            EnumWaveType.FLAT: 9,
            EnumWaveType.ZIGZAG: 9,
            EnumWaveType.ZIGZAG_DOUBLE: 20,
            EnumWaveType.ZIGZAG_TRIPLE: 30,
            EnumWaveType.SIDEWAYS_DOUBLE: 20,
            EnumWaveType.SIDEWAYS_TRIPLE: 30,
        }

        # 周期系数（噪音越大 → 需要更多蜡烛确认）
        timeframe_multiplier = {
            EnumTimeframe.one_minutes: 2.0,
            EnumTimeframe.five_minutes: 2.0,
            EnumTimeframe.fifteen_minutes: 1.8,
            EnumTimeframe.thirty_minutes: 1.5,
            EnumTimeframe.one_hour: 1.3,
            EnumTimeframe.four_hours: 1.2,
            EnumTimeframe.one_day: 1.1,
            EnumTimeframe.one_week: 1.0,
            EnumTimeframe.one_month: 1.0,
            EnumTimeframe.one_year: 1.0,
        }

        # 浪型复杂度系数（最大蜡烛数放大）
        wave_complexity_multiplier = {
            EnumWaveType.IMPULSE: 2.0,
            EnumWaveType.DIAGONAL_LEADING: 2.0,
            EnumWaveType.DIAGONAL_ENDING: 2.0,
            EnumWaveType.TRIANGLE_CONTRACTING: 2.0,
            EnumWaveType.TRIANGLE_EXPANDING: 2.0,
            EnumWaveType.FLAT: 2.0,
            EnumWaveType.ZIGZAG: 2.0,
            EnumWaveType.ZIGZAG_DOUBLE: 2.5,
            EnumWaveType.ZIGZAG_TRIPLE: 3.0,
            EnumWaveType.SIDEWAYS_DOUBLE: 2.5,
            EnumWaveType.SIDEWAYS_TRIPLE: 3.0,
        }

        if wave_type not in base_min:
            raise ValueError(f"StructureUtil.{ SysUtil.current_method_name() } :: unknown wave type: wave_type={wave_type}")

        if timeframe not in timeframe_multiplier:
            raise ValueError(f"StructureUtil.{ SysUtil.current_method_name() } :: unknown timeframe: timeframe={timeframe}")

        if wave_type not in wave_complexity_multiplier:
            raise ValueError(
                f"StructureUtil.{ SysUtil.current_method_name() } :: unknown wave complexity type: wave_type={wave_type}"
            )

        #
        min_candles = int(base_min[wave_type])
        max_candles = int(min_candles * timeframe_multiplier[timeframe] * wave_complexity_multiplier[wave_type])

        return min_candles, max_candles

    @staticmethod
    def load_structure_class(class_name: str, module_prefix: str = "structures.patterns"):
        """
        动态导入模块并获取类对象

        from structures.patterns.impulse_structure import ImpulseStructure
        Params:
            module_prefix   - 例如：structures.uptrend
            class_name      - 例如：UpImpulseStructure
        """
        snake_name = SysUtil.pascal_to_snake(class_name)
        #   structures.patterns.impulse_structure
        module_name = f"{ module_prefix }.{ snake_name }"

        module = importlib.import_module(module_name)
        cls = getattr(module, class_name)
        return cls

    #
    #   根据 wave type 获取 category
    #
    @staticmethod
    def get_wave_category(wave_type: EnumWaveType) -> Optional[EnumWaveCategory]:
        if is_motive_structure(wave_type):
            return EnumWaveCategory.MOTIVE
        elif is_corrective_structure(wave_type):
            return EnumWaveCategory.CORRECTIVE
        #
        return None

    @staticmethod
    def class_name_to_type(class_name: str) -> Optional[EnumWaveType]:
        """
        根据类实例判断结构类型
        """
        if not is_valid_structure_class_name(class_name):
            return None

        return STRUCTURE_CLASS_NAME_TYPE_MAP.get(class_name, None)

    @staticmethod
    def type_to_class_name(st_type: EnumWaveType) -> Optional[str]:
        """
        根据值在字典中查找对应的键。
        如果值存在，返回第一个匹配到的键；如果不存在，返回 None。
        """
        for key, value in STRUCTURE_CLASS_NAME_TYPE_MAP.items():
            if value == st_type:
                return key
        return None

    @staticmethod
    def class_names_to_types(structure_names: List[str]) -> List[EnumWaveType]:
        """
        字符串类型的 structure_names 转换为 EnumWaveType 类型的 StructureTypes
        """
        if not isinstance(structure_names, list):
            return []

        structure_type_list: List[EnumWaveType] = []
        for class_name in structure_names:
            structure_type = StructureUtil.class_name_to_type(class_name=class_name)
            if structure_type is not None:
                structure_type_list.append(structure_type)

        #
        return structure_type_list

    @staticmethod
    def types_to_class_names(st_types: List[EnumWaveType]) -> List[str]:
        """
        Params:
            st_types :
            [
                EnumWaveType.IMPULSE,
                EnumWaveType.ZIGZAG
            ]
        Returns:
            [
                "ImpulseStructure",
                "ZigzagStructure"
            ]
        """
        if not isinstance(st_types, list):
            return []

        class_names = []
        for st_type in st_types:
            for _class_name, _st_type in STRUCTURE_CLASS_NAME_TYPE_MAP.items():
                if _st_type == st_type:
                    class_names.append(_class_name)
        #
        return class_names

    @staticmethod
    def normalize_to_class_names(wave_types: List[EnumWaveType | str]) -> List[str]:
        if not isinstance(wave_types, list):
            return []

        class_names = []
        for value in wave_types:
            if is_valid_enum_wave_type(value):
                #   类似：EnumStructureType.CORRECTIVE_FLAT
                class_names.append(StructureUtil.type_to_class_name(value))
            if is_valid_structure_class_name(value):
                #   类似："FlatStructure"
                class_names.append(value)
        #
        return class_names

    @staticmethod
    def is_valid_termination_timeframe(job_payload: JobPayload) -> Tuple[Optional[str], bool]:
        """
        是否是有效的可以终止计算的 timeframe
        True  表示可以终止计算的有效的 timeframe
        False 表示不是可以终止计算的有效的 timeframe
        """
        method_name = SysUtil.current_method_name()
        if not job_payload:
            return (f"StructureUtil.{ method_name } :: invalid job_payload", False)
        if not TimeframeUtil.is_valid_timeframe(job_payload.timeframe):
            #   无效的，无法结算，返回 False
            return (f"StructureUtil.{ method_name } :: invalid timeframe", False)

        if TimeframeUtil.is_min_timeframe(job_payload.timeframe):
            #   当前已经是最小的 timeframe，不需要再继续计算了，返回 True
            return (f"StructureUtil.{ method_name } :: already the smallest timeframe", True)

        if job_payload.timeframe.strip().lower() == job_payload.timeframe_stop.strip().lower():
            return (f"StructureUtil.{ method_name } :: already a stopped timeframe", True)

        #   无法给出合理的可以成功终止计算的理由
        return None, False

    #
    #   检查子浪的结构
    #
    @staticmethod
    def any_allowed_child_structure(
        elliott_wave: ElliottWave,
        job_payload: JobPayload,
        allowed_structures: List[EnumWaveType | str],
    ) -> Tuple[Optional[str], List[EnumWaveType]]:
        """
        只要满足 allowed_structure_names 中的其中一种浪，就返回 True

        Parameters:
            elliott_wave        - 父浪
            job_payload         - 父浪的 payload
            allowed_structures  - 允许的子浪类型列表

        Return:
            err     None 表示成功，否则返回错误描述（调用者主要是判断这个参数）
            list    0个或者多个结构类型
        """
        method_name = SysUtil.current_method_name()
        if not is_valid_elliott_wave(elliott_wave):
            raise ValueError(f"StructureUtil.{ method_name } :: invalid elliott_wave={ elliott_wave }")
        if not isinstance(job_payload, JobPayload):
            raise ValueError(f"StructureUtil.{ method_name } :: invalid job_payload")
        err = job_payload.validate()
        if err is not None:
            raise ValueError(f"StructureUtil.{ method_name } :: invalid job_payload, err={ err }")

        if not isinstance(allowed_structures, list):
            return (
                f"StructureUtil.{ method_name } :: invalid allowed_structure_names : {allowed_structures}",
                [],
            )
        if not TimeframeUtil.is_valid_timeframe(job_payload.child_timeframe):
            return (
                f"StructureUtil.{ method_name } :: invalid child_timeframe : {job_payload.child_timeframe}",
                [],
            )

        #   EnumWaveTypes or class names to class names
        normalized_allowed_class_names = StructureUtil.normalize_to_class_names(allowed_structures)
        if 0 == len(normalized_allowed_class_names):
            return (
                f"StructureUtil.{ method_name } :: empty normalized_allowed_class_names : allowed_structure_names={allowed_structures}",
                [],
            )

        #   提前检查 child_timeframe 是否可以结束
        child_tf_job_payload = job_payload.derive(timeframe=job_payload.child_timeframe)
        err, is_termination_child_tf = StructureUtil.is_valid_termination_timeframe(child_tf_job_payload)
        if is_termination_child_tf:
            #   已经是可以停止的 timeframe
            return None, StructureUtil.class_names_to_types(normalized_allowed_class_names)

        #
        is_allowed_structure = False
        children_futures = []
        for structure_cls_name in normalized_allowed_class_names:
            #   转发 parent_id
            child_tf_job_payload = job_payload.derive(
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,  # analysis_candidates.id
                timeframe=job_payload.child_timeframe,
                child_timeframe=None,
            )
            # remote_cls = UP_STRUCTURE_CLASS_MAP.get(structure_cls_name, None)
            # 获取类对象
            # remote_cls = globals()[structure_cls_name]
            remote_cls: "StructureBase" = StructureUtil.load_structure_class(class_name=structure_cls_name)
            if remote_cls is not None:
                child: "StructureBase" = remote_cls.remote(job_payload=child_tf_job_payload)
                children_futures.append(child.detect.remote())
        #
        structure_type_list: List[EnumWaveType] = []
        if len(children_futures) > 0:
            results = ray.get(children_futures)
            for err, v_wave_set in results:
                if err is None and isinstance(v_wave_set, set):
                    is_allowed_structure = True
                    #   探测波浪类型
                    structure_type = StructureUtil.class_name_to_type(structure_cls_name)
                    if structure_type is not None:
                        structure_type_list.append(structure_type)
        #
        if is_allowed_structure:
            return None, structure_type_list
        else:
            return (
                (
                    f"StructureUtil.{ method_name } :: { job_payload.child_label.wave_name }, "
                    f"disallowed child structure, structure_type_list={ structure_type_list }, "
                    f"pair={ job_payload.pair }, exchange={ job_payload.exchange }, child_timeframe={ job_payload.child_timeframe }, err={ err }"
                ),
                structure_type_list,
            )

    #   每次最多获取 batch_size 个子元素列表
    @staticmethod
    def batch_iter(
        data_list: List,
        batch_size: int = 64,
    ) -> Generator[Tuple[int, int, List], None, None]:
        """
        按批次切分列表
        :param data_list: 原始 list
        :param batch_size: 每批最大数量
        :yield: (idx_start, idx_end, sublist)
        """
        if not isinstance(data_list, list):
            raise ValueError(f"StructureUtil.{ SysUtil.current_method_name() } :: invalid data_list")

        n = len(data_list)
        if n == 0:
            yield 0, -1, []  # 特殊情况
        else:
            for idx_start in range(0, n, batch_size):
                idx_end = min(idx_start + batch_size, n)  # 左闭右开
                yield idx_start, idx_end - 1, data_list[idx_start:idx_end]

    @staticmethod
    def get_check_type_by_err(err: str) -> Optional[EnumCheckType]:
        if not TypeUtil.is_non_empty_str(err):
            return None

        for item in EnumCheckType:
            prefix = f"{ item.value }::"
            if err.startswith(prefix):
                return item

        return None

    @staticmethod
    def get_desc_by_err(err: str) -> Optional[str]:
        if not TypeUtil.is_non_empty_str(err):
            return None

        for item in EnumCheckType:
            prefix = f"{ item.value }::"
            if err.startswith(prefix):
                return err.removeprefix(prefix)

        return None
