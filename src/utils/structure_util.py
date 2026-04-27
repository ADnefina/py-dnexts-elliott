from typing import Generator, List, Optional, Tuple
from typing import TYPE_CHECKING
import importlib
import ray
from dnextsutils.enums import DNextsEnumCheckType
from dnextsutils.enums import DNEXTS_STRUCTURE_CLASS_NAME_TYPE_MAP, is_valid_dnexts_structure_class_name
from dnextsutils.enums import DNextsEnumWaveResult, WAVE_RESULT_TRUNCATED_FIFTH_LABEL

from dnextsutils.enums import DNextsEnumTimeframe, is_valid_dnexts_enum_timeframe, to_dnexts_enum_timeframe
from dnextsutils.utils import DNextsYmlConfigUtil
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import (
    DNextsEnumWaveType,
    get_dnexts_subwave_size_by_wave_type,
    is_valid_dnexts_enum_wave_type,
    to_dnexts_enum_wave_type,
)
from models.compute_window import ComputeWindow
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from models.job_payload import JobPayload

from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTimeframeUtil
from dnextsutils.utils import DNextsTypeUtil
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import payload_context, result_summary, summarize_error, wave_context


if TYPE_CHECKING:
    from structures.structure_base import StructureBase


class StructureUtil:

    #
    #   根据波浪类型、时间周期、skip、单浪最小蜡烛数量，计算结构扫描窗口。
    #
    @staticmethod
    def calc_compute_window(
        wave_type: DNextsEnumWaveType,
        timeframe: DNextsEnumTimeframe,
        skip: int = 15,
        min_candles: int = 3,
    ) -> ComputeWindow:
        """
        根据 wave_type / timeframe / skip / min_candles 计算结构扫描窗口。

        本函数永远返回 ComputeWindow，包含四个值：

            ComputeWindow.min
                构成该结构所需的最小 K 线数量。
                例如 IMPULSE 有 5 个子浪，min_candles=3，
                那么最小窗口就是 5 * 3 = 15。

            ComputeWindow.fast
                快速扫描窗口。
                用于优先尝试短结构，计算成本最低，但可能漏掉较长结构。

            ComputeWindow.normal
                正常扫描窗口。
                用于覆盖大多数合理结构，是默认业务扫描的最大尝试级别。

            ComputeWindow.deep
                深度扫描窗口。
                用于更严格、更少漏扫的搜索，计算成本最高。

        重要设计原则：

            1. 本函数只负责“给出窗口预算”，不负责决定最终用哪一个窗口。

            2. 扫描器应该根据配置决定最大尝试级别。
               例如 compute_window_max_level = "normal" 时：
                    先尝试 fast；
                    fast 失败后尝试 normal；
                    normal 失败后放弃当前 timestamp_end。

               compute_window_max_level = "deep" 时：
                    fast -> normal -> deep 逐级尝试。

            3. 下钻子浪验证通常不应该使用这里的 fast / normal / deep。
               因为下钻 payload 已经由父浪给定 timestamp_start / timestamp_end，
               属于固定区间验证，不是从 timestamp_end 向前扫描 N 根 K 线。

            4. skip 是窗口计算的核心参数。
               skip 越大，MonoWave 允许跨越的小级别反向波动越多，
               单个子浪可能越长，整个结构的扫描窗口也必须随之增大。

        Args:
            wave_type:
                波浪类型，例如 IMPULSE / ZIGZAG / FLAT。

            timeframe:
                当前扫描的 K 线周期，例如 1h / 30m / 15m。

            skip:
                MonoWave 查找终点时允许跳过的局部反向波动数量。
                用户当前配置通常是 skip=15。

            min_candles:
                单个子浪要求的最小 K 线数量。
                用户当前配置通常是 min_candles=3。

        Returns:
            ComputeWindow:
                min / fast / normal / deep 四档窗口。
        """

        method_name = f"StructureUtil.{DNextsSysUtil.current_method_name()}"

        #
        #   1. 统一枚举类型
        #
        #   外部调用可能传入 DNextsEnumWaveType，也可能传入字符串；
        #   timeframe 也可能是 DNextsEnumTimeframe 或字符串。
        #   这里统一转成 enum，避免后续 dict lookup 出错。
        #
        wave_type = to_dnexts_enum_wave_type(wave_type)
        timeframe = to_dnexts_enum_timeframe(timeframe)

        if not is_valid_dnexts_enum_wave_type(wave_type):
            raise ValueError(f"{method_name} :: invalid wave_type={wave_type}")

        if not is_valid_dnexts_enum_timeframe(timeframe):
            raise ValueError(f"{method_name} :: invalid timeframe={timeframe}")

        if not DNextsTypeUtil.is_int(skip) or skip < 0:
            raise ValueError(f"{method_name} :: invalid skip={skip}")

        if not DNextsTypeUtil.is_int(min_candles) or min_candles <= 0:
            raise ValueError(f"{method_name} :: invalid min_candles={min_candles}")

        #
        #   2. 获取该结构包含几个一级子浪
        #
        #   IMPULSE / DIAGONAL / TRIANGLE:
        #       5 个子浪
        #
        #   FLAT / ZIGZAG / DOUBLE:
        #       3 个子浪
        #
        #   TRIPLE:
        #       5 个子浪
        #
        subwave_count = get_dnexts_subwave_size_by_wave_type(wave_type)
        if not DNextsTypeUtil.is_int(subwave_count) or subwave_count <= 0:
            raise ValueError(f"{method_name} :: failed to get subwave_count, wave_type={wave_type}")

        #
        #   3. 计算 ComputeWindow.min
        #
        #   min 是硬下限，表示“这个结构最少需要多少根 K 线才值得计算”。
        #
        #   对普通 5 浪结构：
        #       IMPULSE = 5 * min_candles
        #
        #   对普通 3 浪结构：
        #       ZIGZAG / FLAT = 3 * min_candles
        #
        #   对复合调整结构：
        #       虽然 enum 里 ZIGZAG_DOUBLE / SIDEWAYS_DOUBLE 是 3 个一级子浪，
        #       但 W / Y 往往本身又是子结构，所以保留更高的最低窗口。
        #
        min_floor_by_wave_type = {
            DNextsEnumWaveType.IMPULSE: 5 * min_candles,
            DNextsEnumWaveType.DIAGONAL_LEADING: 5 * min_candles,
            DNextsEnumWaveType.DIAGONAL_ENDING: 5 * min_candles,
            DNextsEnumWaveType.TRIANGLE_CONTRACTING: 5 * min_candles,
            DNextsEnumWaveType.TRIANGLE_EXPANDING: 5 * min_candles,
            DNextsEnumWaveType.FLAT: 3 * min_candles,
            DNextsEnumWaveType.ZIGZAG: 3 * min_candles,
            DNextsEnumWaveType.ZIGZAG_DOUBLE: max(20, 3 * min_candles),
            DNextsEnumWaveType.SIDEWAYS_DOUBLE: max(20, 3 * min_candles),
            DNextsEnumWaveType.ZIGZAG_TRIPLE: max(30, 5 * min_candles),
            DNextsEnumWaveType.SIDEWAYS_TRIPLE: max(30, 5 * min_candles),
        }

        if wave_type not in min_floor_by_wave_type:
            raise ValueError(f"{method_name} :: unknown wave_type={wave_type}")

        win_size_min = int(min_floor_by_wave_type[wave_type])

        #
        #   4. timeframe 噪音系数
        #
        #   低周期噪音更多，同样一个 skip 值会覆盖更多局部小波动，
        #   因此低周期需要更大的扫描窗口。
        #
        #   注意：
        #       这个 multiplier 只用于“当前 timeframe 作为扫描周期”的场景。
        #       下钻子浪验证已经有固定 timestamp_start / timestamp_end，
        #       不应该在这里额外计算窗口。
        #
        timeframe_multiplier = {
            DNextsEnumTimeframe.one_minutes: 2.20,
            DNextsEnumTimeframe.five_minutes: 1.90,
            DNextsEnumTimeframe.fifteen_minutes: 1.50,
            DNextsEnumTimeframe.thirty_minutes: 1.25,
            DNextsEnumTimeframe.one_hour: 1.00,
            DNextsEnumTimeframe.four_hours: 0.85,
            DNextsEnumTimeframe.one_day: 0.70,
            DNextsEnumTimeframe.one_week: 0.55,
            DNextsEnumTimeframe.one_month: 0.45,
            DNextsEnumTimeframe.one_year: 0.35,
        }

        if timeframe not in timeframe_multiplier:
            raise ValueError(f"{method_name} :: unknown timeframe={timeframe}")

        tf_factor = float(timeframe_multiplier[timeframe])

        #
        #   5. wave_type 复杂度系数
        #
        #   IMPULSE 作为基准 1.00。
        #
        #   DIAGONAL:
        #       比 IMPULSE 更容易拖沓，给 1.15。
        #
        #   TRIANGLE:
        #       经常横向延展，给 1.20 / 1.25。
        #
        #   DOUBLE / TRIPLE:
        #       复合结构天然需要更大的搜索空间。
        #
        #   FLAT / ZIGZAG:
        #       结构通常比 IMPULSE 短，所以略低于 1。
        #
        wave_complexity_multiplier = {
            DNextsEnumWaveType.IMPULSE: 1.00,
            DNextsEnumWaveType.DIAGONAL_LEADING: 1.15,
            DNextsEnumWaveType.DIAGONAL_ENDING: 1.15,
            DNextsEnumWaveType.TRIANGLE_CONTRACTING: 1.20,
            DNextsEnumWaveType.TRIANGLE_EXPANDING: 1.25,
            DNextsEnumWaveType.FLAT: 0.90,
            DNextsEnumWaveType.ZIGZAG: 0.90,
            DNextsEnumWaveType.ZIGZAG_DOUBLE: 1.35,
            DNextsEnumWaveType.SIDEWAYS_DOUBLE: 1.40,
            DNextsEnumWaveType.ZIGZAG_TRIPLE: 1.60,
            DNextsEnumWaveType.SIDEWAYS_TRIPLE: 1.70,
        }

        if wave_type not in wave_complexity_multiplier:
            raise ValueError(f"{method_name} :: unknown wave complexity, wave_type={wave_type}")

        complexity_factor = float(wave_complexity_multiplier[wave_type])

        #
        #   6. 三档扫描参数
        #
        #   skip_factor:
        #       skip 每增加 1，给每个子浪增加多少额外 K 线预算。
        #
        #   safety:
        #       安全系数，避免窗口刚好卡在边界。
        #
        #   以 IMPULSE + 1h + skip=15 + min_candles=3 为例：
        #
        #       min = 5 * 3 = 15
        #
        #       fast:
        #           raw = (15 + 5 * 15 * 1.25) * 1.00 * 1.00 * 1.10
        #               = 119.625
        #           bucket 后得到 128
        #
        #       normal:
        #           raw = (15 + 5 * 15 * 2.50) * 1.00 * 1.00 * 1.25
        #               = 253.125
        #           bucket 后得到 256
        #
        #       deep:
        #           raw = (15 + 5 * 15 * 4.80) * 1.00 * 1.00 * 1.30
        #               = 487.5
        #           bucket 后得到 512
        #
        mode_params = {
            "fast": {
                "skip_factor": 1.25,
                "safety": 1.10,
            },
            "normal": {
                "skip_factor": 2.50,
                "safety": 1.25,
            },
            "deep": {
                "skip_factor": 4.80,
                "safety": 1.30,
            },
        }

        #
        #   7. 取整到稳定的扫描档位
        #
        #   不建议返回 253 / 317 / 487 这种数字。
        #   它们难观察、难配置，也不利于日志对比。
        #
        #   所以统一向上取整到扫描档位：
        #
        #       <= 128: 16 对齐
        #       <= 512: 32 对齐
        #       >  512: 64 对齐
        #
        def ceil_to_scan_bucket(value: float) -> int:
            if value <= 128:
                bucket = 16
            elif value <= 512:
                bucket = 32
            else:
                bucket = 64

            value_int = int(value)
            return int(((value_int + bucket - 1) // bucket) * bucket)

        #
        #   8. 计算单个级别的 win_size_max
        #
        #   公式：
        #
        #       raw_window =
        #           (
        #               win_size_min
        #               + subwave_count * skip * skip_factor
        #           )
        #           * timeframe_multiplier
        #           * wave_complexity_multiplier
        #           * safety
        #
        #   解释：
        #
        #       win_size_min:
        #           结构成立的基础窗口。
        #
        #       subwave_count * skip * skip_factor:
        #           skip 带来的扩展预算。
        #           子浪越多、skip 越大，结构越可能跨越更多 K 线。
        #
        #       timeframe_multiplier:
        #           周期越小，窗口越大。
        #
        #       wave_complexity_multiplier:
        #           结构越复杂，窗口越大。
        #
        #       safety:
        #           防止窗口刚好卡边界。
        #
        def calc_window(skip_factor: float, safety: float) -> int:
            skip_budget = subwave_count * skip * skip_factor

            raw_window = (win_size_min + skip_budget) * tf_factor * complexity_factor * safety

            win_size_max = ceil_to_scan_bucket(raw_window)

            #
            #   最大窗口不能小于最小窗口。
            #
            return max(win_size_max, win_size_min)

        fast = calc_window(
            skip_factor=mode_params["fast"]["skip_factor"],
            safety=mode_params["fast"]["safety"],
        )
        normal = calc_window(
            skip_factor=mode_params["normal"]["skip_factor"],
            safety=mode_params["normal"]["safety"],
        )
        deep = calc_window(
            skip_factor=mode_params["deep"]["skip_factor"],
            safety=mode_params["deep"]["safety"],
        )

        #
        #   9. 单调性兜底
        #
        #   逻辑上必须满足：
        #
        #       min <= fast <= normal <= deep
        #
        #   某些高周期、低复杂度结构可能因为 multiplier 较小，
        #   导致 bucket 取整后 fast / normal / deep 接近甚至相等。
        #   相等是允许的，但不能倒挂。
        #
        if fast < win_size_min:
            fast = win_size_min

        if normal < fast:
            normal = fast

        if deep < normal:
            deep = normal

        return ComputeWindow(
            min=win_size_min,
            fast=fast,
            normal=normal,
            deep=deep,
        )

    @staticmethod
    def with_fixed_compute_window(
        job_payload: JobPayload,
        wave_type: DNextsEnumWaveType,
        timeframe: DNextsEnumTimeframe = None,
    ) -> JobPayload:
        """
        为固定 timestamp_start/timestamp_end 的下钻任务设置 compute window。

        注意：
            固定区间下钻不需要 compute_window_max。
            因为 StructureBase.safe_query_dataframe() 在 timestamp_start/end 都存在时，
            会直接查询固定时间范围，而不是按 limit=self.win_size_max 查询。

        这里仍然要计算 compute_window_min：
            compute_window_min 会参与 WaveBuilder / MonoWave 的最小蜡烛数量约束，
            所以必须按 child structure 自己的 wave_type 计算，
            不能继承 parent payload 的 min。
        """
        structure_type = to_dnexts_enum_wave_type(wave_type)
        if structure_type is None:
            raise ValueError(f"StructureUtil.with_fixed_compute_window :: invalid wave_type={wave_type}")

        target_timeframe = timeframe or job_payload.timeframe
        target_timeframe = to_dnexts_enum_timeframe(target_timeframe)
        if target_timeframe is None:
            raise ValueError(f"StructureUtil.with_fixed_compute_window :: invalid timeframe={timeframe}")

        min_candles = DNextsYmlConfigUtil.load_int("scan.config.min_candles", 3)
        compute_window = StructureUtil.calc_compute_window(
            wave_type=structure_type,
            timeframe=target_timeframe,
            skip=job_payload.skip,
            min_candles=min_candles,
        )

        #   compute_window_max=0 是刻意的，不是遗漏。

        return job_payload.derive(
            compute_window_level="fixed",
            compute_window_min=compute_window.min,
            compute_window_max=0,
        )

    @staticmethod
    def load_structure_class(class_name: str, module_prefix: str = "structures.patterns"):
        """
        动态导入模块并获取类对象

        from structures.patterns.impulse_structure import ImpulseStructure
        Params:
            module_prefix   - 例如：structures.uptrend
            class_name      - 例如：UpImpulseStructure
        """
        snake_name = DNextsSysUtil.pascal_to_snake(class_name)
        #   structures.patterns.impulse_structure
        module_name = f"{ module_prefix }.{ snake_name }"

        module = importlib.import_module(module_name)
        cls = getattr(module, class_name)
        return cls

    #
    #   根据 wave type 获取 category
    #
    @staticmethod
    def get_wave_category(wave_type: DNextsEnumWaveType) -> Optional[DNextsEnumWaveCategory]:
        wave_type = to_dnexts_enum_wave_type(wave_type)
        if wave_type in (
            DNextsEnumWaveType.IMPULSE,
            DNextsEnumWaveType.DIAGONAL_LEADING,
            DNextsEnumWaveType.DIAGONAL_ENDING,
        ):
            return DNextsEnumWaveCategory.MOTIVE
        elif wave_type in (
            DNextsEnumWaveType.FLAT,
            DNextsEnumWaveType.ZIGZAG,
            DNextsEnumWaveType.ZIGZAG_DOUBLE,
            DNextsEnumWaveType.ZIGZAG_TRIPLE,
            DNextsEnumWaveType.TRIANGLE_CONTRACTING,
            DNextsEnumWaveType.TRIANGLE_EXPANDING,
            DNextsEnumWaveType.SIDEWAYS_DOUBLE,
            DNextsEnumWaveType.SIDEWAYS_TRIPLE,
        ):
            return DNextsEnumWaveCategory.CORRECTIVE
        #
        return None

    @staticmethod
    def class_name_to_type(class_name: str) -> Optional[DNextsEnumWaveType]:
        """
        根据类实例判断结构类型
        """
        if not is_valid_dnexts_structure_class_name(class_name):
            return None

        return DNEXTS_STRUCTURE_CLASS_NAME_TYPE_MAP.get(class_name, None)

    @staticmethod
    def type_to_class_name(st_type: DNextsEnumWaveType) -> Optional[str]:
        """
        根据值在字典中查找对应的键。
        如果值存在，返回第一个匹配到的键；如果不存在，返回 None。
        """
        for key, value in DNEXTS_STRUCTURE_CLASS_NAME_TYPE_MAP.items():
            if value == st_type:
                return key
        return None

    @staticmethod
    def class_names_to_types(structure_names: List[str]) -> List[DNextsEnumWaveType]:
        """
        字符串类型的 structure_names 转换为 DNextsEnumWaveType 类型的 StructureTypes
        """
        if not isinstance(structure_names, list):
            return []

        structure_type_list: List[DNextsEnumWaveType] = []
        for class_name in structure_names:
            structure_type = StructureUtil.class_name_to_type(class_name=class_name)
            if structure_type is not None:
                structure_type_list.append(structure_type)

        #
        return structure_type_list

    @staticmethod
    def types_to_class_names(st_types: List[DNextsEnumWaveType]) -> List[str]:
        """
        Params:
            st_types :
            [
                DNextsEnumWaveType.IMPULSE,
                DNextsEnumWaveType.ZIGZAG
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
            for _class_name, _st_type in DNEXTS_STRUCTURE_CLASS_NAME_TYPE_MAP.items():
                if _st_type == st_type:
                    class_names.append(_class_name)
        #
        return class_names

    @staticmethod
    def normalize_to_class_names(wave_types: List[DNextsEnumWaveType | str]) -> List[str]:
        if not isinstance(wave_types, list):
            return []

        class_names = []
        for value in wave_types:
            if is_valid_dnexts_enum_wave_type(value):
                #   类似：EnumStructureType.CORRECTIVE_FLAT
                class_names.append(StructureUtil.type_to_class_name(value))
            if is_valid_dnexts_structure_class_name(value):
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
        method_name = DNextsSysUtil.current_method_name()
        if not job_payload:
            return (f"StructureUtil.{ method_name } :: invalid job_payload", False)
        if not DNextsTimeframeUtil.is_valid_timeframe(job_payload.timeframe):
            #   无效的，无法结算，返回 False
            return (f"StructureUtil.{ method_name } :: invalid timeframe", False)

        if DNextsTimeframeUtil.is_min_timeframe(job_payload.timeframe):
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
        allowed_structures: List[DNextsEnumWaveType | str],
    ) -> Tuple[Optional[str], List[DNextsEnumWaveType]]:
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
        err, structure_type_list, _ = StructureUtil.detect_allowed_child_structures(
            elliott_wave=elliott_wave,
            job_payload=job_payload,
            allowed_structures=allowed_structures,
        )
        return err, structure_type_list

    @staticmethod
    def detect_allowed_child_structures(
        elliott_wave: ElliottWave,
        job_payload: JobPayload,
        allowed_structures: List[DNextsEnumWaveType | str],
    ) -> Tuple[Optional[str], List[DNextsEnumWaveType], List[Tuple[DNextsEnumWaveType, set[ElliottWave]]]]:
        method_name = DNextsSysUtil.current_method_name()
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
                [],
            )
        if not DNextsTimeframeUtil.is_valid_timeframe(job_payload.child_timeframe):
            return (
                f"StructureUtil.{ method_name } :: invalid child_timeframe : {job_payload.child_timeframe}",
                [],
                [],
            )

        normalized_allowed_class_names = StructureUtil.normalize_to_class_names(allowed_structures)
        if 0 == len(normalized_allowed_class_names):
            return (
                f"StructureUtil.{ method_name } :: empty normalized_allowed_class_names : allowed_structure_names={allowed_structures}",
                [],
                [],
            )

        child_tf_job_payload = job_payload.derive(timeframe=job_payload.child_timeframe)
        err, is_termination_child_tf = StructureUtil.is_valid_termination_timeframe(child_tf_job_payload)
        if is_termination_child_tf:
            AnalysisEventLogger.emit(
                "CHILD_VERIFY_OK",
                payload_context(
                    child_tf_job_payload,
                    parent_job_id=job_payload.job_id,
                    parent_candidate_id=elliott_wave.candidate_id,
                    parent_wave_type=job_payload.wave_type,
                    parent_timeframe=job_payload.timeframe,
                    allowed_structures=normalized_allowed_class_names,
                    final_reason="child timeframe is termination timeframe",
                ),
            )
            return None, StructureUtil.class_names_to_types(normalized_allowed_class_names), []

        is_allowed_structure = False
        children_results = []
        child_attempts = []
        for structure_cls_name in normalized_allowed_class_names:
            child_structure_type = StructureUtil.class_name_to_type(structure_cls_name)
            if child_structure_type is None:
                continue

            child_tf_job_payload = job_payload.derive(
                parent_job_id=job_payload.job_id,
                parent_candidate_id=elliott_wave.candidate_id,
                timeframe=job_payload.child_timeframe,
                child_timeframe=None,
            )

            child_tf_job_payload = StructureUtil.with_fixed_compute_window(
                job_payload=child_tf_job_payload,
                wave_type=child_structure_type,
                timeframe=job_payload.child_timeframe,
            )

            remote_cls: "StructureBase" = StructureUtil.load_structure_class(class_name=structure_cls_name)
            if remote_cls is not None:
                child: "StructureBase" = remote_cls(job_payload=child_tf_job_payload)
                err, v_wave_set = child.detect_with_truncated()
                children_results.append((structure_cls_name, child_structure_type, err, v_wave_set))
                child_attempts.append(
                    {
                        "structure": structure_cls_name,
                        "job_id": child_tf_job_payload.job_id,
                        "wave_type": child_structure_type.value if hasattr(child_structure_type, "value") else str(child_structure_type),
                        **result_summary(err, v_wave_set),
                    }
                )

        structure_type_list: List[DNextsEnumWaveType] = []
        matched_children: List[Tuple[DNextsEnumWaveType, set[ElliottWave]]] = []
        if len(children_results) > 0:
            for _structure_cls_name, structure_type, err, v_wave_set in children_results:
                if err is None and isinstance(v_wave_set, set):
                    is_allowed_structure = True
                    structure_type_list.append(structure_type)
                    matched_children.append((structure_type, v_wave_set))

        if is_allowed_structure:
            AnalysisEventLogger.emit(
                "CHILD_VERIFY_OK",
                {
                    **payload_context(
                        job_payload,
                        parent_job_id=job_payload.parent_job_id,
                        parent_candidate_id=elliott_wave.candidate_id,
                        parent_wave_type=job_payload.wave_type,
                        parent_timeframe=job_payload.timeframe,
                        attempts=child_attempts,
                        allowed_structures=normalized_allowed_class_names,
                    ),
                    **wave_context(elliott_wave),
                },
            )
            return None, structure_type_list, matched_children

        final_error = (
            f"StructureUtil.{ method_name } :: { job_payload.child_label.wave_name }, "
            f"disallowed child structure, structure_type_list={ structure_type_list }, "
            f"pair={ job_payload.pair }, exchange={ job_payload.exchange }, child_timeframe={ job_payload.child_timeframe }, err={ err }"
        )
        AnalysisEventLogger.emit(
            "CHILD_VERIFY_FAIL",
            {
                **payload_context(
                    job_payload,
                    parent_job_id=job_payload.parent_job_id,
                    parent_candidate_id=elliott_wave.candidate_id,
                    parent_wave_type=job_payload.wave_type,
                    parent_timeframe=job_payload.timeframe,
                    attempts=child_attempts,
                    allowed_structures=normalized_allowed_class_names,
                    final_reason="disallowed child structure",
                    error_summary=summarize_error(final_error),
                ),
                **wave_context(elliott_wave),
            },
            level="WARNING",
        )
        return (
            final_error,
            structure_type_list,
            matched_children,
        )

    @staticmethod
    def is_truncated_successful_wave(elliott_wave: ElliottWave) -> bool:
        if elliott_wave is None:
            return False

        if getattr(elliott_wave, "wave_result", None) == DNextsEnumWaveResult.TRUNCATED_SUCCESSFUL:
            return True

        err = getattr(elliott_wave, "err", None)
        return DNextsTypeUtil.is_non_empty_str(err) and WAVE_RESULT_TRUNCATED_FIFTH_LABEL in err

    @staticmethod
    def has_non_failure_child_candidate(matched_children: List[Tuple[DNextsEnumWaveType, set[ElliottWave]]]) -> bool:
        if not isinstance(matched_children, list):
            return False
        if len(matched_children) == 0:
            return True

        for _structure_type, v_wave_set in matched_children:
            if not isinstance(v_wave_set, set):
                continue
            for wave in v_wave_set:
                if not StructureUtil.is_truncated_successful_wave(wave):
                    return True

        return False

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
            raise ValueError(f"StructureUtil.{ DNextsSysUtil.current_method_name() } :: invalid data_list")

        n = len(data_list)
        if n == 0:
            yield 0, -1, []  # 特殊情况
        else:
            for idx_start in range(0, n, batch_size):
                idx_end = min(idx_start + batch_size, n)  # 左闭右开
                yield idx_start, idx_end - 1, data_list[idx_start:idx_end]

    @staticmethod
    def get_check_type_by_err(err: str) -> Optional[DNextsEnumCheckType]:
        if not DNextsTypeUtil.is_non_empty_str(err):
            return None

        for item in DNextsEnumCheckType:
            prefix = f"{ item.value }::"
            if err.startswith(prefix):
                return item

        return None

    @staticmethod
    def get_desc_by_err(err: str) -> Optional[str]:
        if not DNextsTypeUtil.is_non_empty_str(err):
            return None

        for item in DNextsEnumCheckType:
            prefix = f"{ item.value }::"
            if err.startswith(prefix):
                return err.removeprefix(prefix)

        return None
