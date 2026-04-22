from __future__ import annotations

import json
from typing import Optional, Tuple
import numpy as np
from dnextsutils.enums import DNextsEnumSubwaveLabel
from models.candle import Candle
from dnextsutils.utils import DNextsDatetimeUtil
from dnextsutils.utils import DNextsLogUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil
from dnextsutils.utils import DNextsYmlConfigUtil


# scan:
#   config:
#     max_processes: 32 # 最大 cpu 是用核心数
#     head_trimming_search: True # 开启逐个缩短头部进行搜索
#     check_geometries: False # 几何规则校验
#     min_candles: 3  # 单个波浪的最小蜡烛数量

SCAN_MIN_CANDLES = DNextsYmlConfigUtil.load_int("scan.config.min_candles", 3)


#
#   单一波形
#
class MonoWave:
    #   np.array 字段
    NP_ARRAY_FIELDS = [
        "opens_arr",
        "highs_arr",
        "lows_arr",
        "closes_arr",
        "timestamps_arr",
    ]
    #   int 字段
    INT_FIELDS = [
        "skip_n",
        "idx_start",
        "idx_end",
        "degree",
        "timestamp_start",
        "timestamp_end",
        "high_idx",
        "low_idx",
    ]

    #
    def __init__(
        self,
        opens: np.ndarray,
        highs: np.ndarray,
        lows: np.ndarray,
        closes: np.ndarray,
        timestamps: np.ndarray,
        idx_start: int,
        skip: int = 0,
        label: DNextsEnumSubwaveLabel = None,
        pivot_timestamp: Optional[int] = None,
        end_cache: Optional[dict] = None,
    ):
        __method_name = self.__class__.__name__ + "." + DNextsSysUtil.current_method_name()
        assert type(opens) is np.ndarray, f"{ __method_name } :: invalid opens"
        assert type(highs) is np.ndarray, f"{ __method_name } :: invalid highs"
        assert type(lows) is np.ndarray, f"{ __method_name } :: invalid lows"
        assert type(closes) is np.ndarray, f"{ __method_name } :: invalid closes"
        assert type(timestamps) is np.ndarray, f"{ __method_name } :: invalid timestamps"
        assert DNextsTypeUtil.is_number(idx_start), f"{ __method_name } :: invalid idx_start"
        assert DNextsTypeUtil.is_number(skip), f"{ __method_name } :: invalid skip"

        #
        self.mono_type = self.__class__.__name__
        self.label: DNextsEnumSubwaveLabel = label

        #   Ohlc
        self.opens_arr: np.ndarray = opens  #   np.array(list(self.df["open"]))
        self.highs_arr: np.ndarray = highs  #   np.array(list(self.df["high"]))
        self.lows_arr: np.ndarray = lows  #   np.array(list(self.df["low"]))
        self.closes_arr: np.ndarray = closes  #   np.array(list(self.df["close"]))
        self.timestamps_arr: np.ndarray = timestamps  #   np.array(list(self.df["timestamp"]))

        self.skip_n: int = skip
        self.idx_start: int = idx_start  #   子浪的开始索引
        self.idx_end: int = -1  # int 子浪的极值索引

        self.degree: int = 1  # 1 = lowest timeframe level, 2 as soon as a e.g. 12345 is found etc.

        self.timestamp_start: int = 0  # int 子浪开始时间戳
        self.timestamp_end: int = 0  # int 子浪极值的时间戳

        self.high: float = 0.0  # float 最高价格
        self.high_idx: int = -1  # int
        self.low: float = 0.0  # float 最低价格
        self.low_idx: int = -1  # int

        #   用户指定波浪的波峰浪谷
        #   例如：[ 1714348800000, 1714348800001 ]
        self.pivot_timestamp = None
        if DNextsDatetimeUtil.is_valid_millisecond_timestamp(pivot_timestamp):
            #   确定是两个毫秒级的时间戳
            self.pivot_timestamp = pivot_timestamp

        #   默认 None，所有旧调用路径不传也完全不变
        self.end_cache = end_cache

    #
    #   用于数组的排序
    #   self_sub_sorted = sorted(self.subwaves)
    #
    def __lt__(self, other):
        if not isinstance(other, MonoWave):
            return NotImplemented
        return (
            int(self.idx_start),
            int(self.idx_end),
            int(self.timestamp_start),
            int(self.timestamp_end),
            int(self.high_idx),
            int(self.low_idx),
        ) < (
            int(other.idx_start),
            int(other.idx_end),
            int(other.timestamp_start),
            int(other.timestamp_end),
            int(other.high_idx),
            int(other.low_idx),
        )

    #
    #   计算唯一的数据
    #
    def __eq__(self, other):
        if not isinstance(other, MonoWave):
            return NotImplemented
        return (
            int(self.idx_start) == int(other.idx_start)
            and int(self.idx_end) == int(other.idx_end)
            and int(self.timestamp_start) == int(other.timestamp_start)
            and int(self.timestamp_end) == int(other.timestamp_end)
            and int(self.high_idx) == int(other.high_idx)
            and int(self.low_idx) == int(other.low_idx)
        )

    #
    #   计算实例的 hash 值
    #   直接使用 hash(instance) 就会得到完整 hash
    #
    def __hash__(self):
        # 仅使用 INT_FIELDS 里的字段参与哈希，并强制转换为 int
        # int_fields_tuple = tuple(int(getattr(self, field, 0)) for field in self.INT_FIELDS)
        return hash(
            (
                int(self.idx_start),
                int(self.idx_end),
                int(self.timestamp_start),
                int(self.timestamp_end),
                int(self.high_idx),
                int(self.low_idx),
            )
        )

    #
    #   返回指定 idx 值的蜡烛的 OHLC 数据
    #
    def candle(self, idx: int) -> Optional[Candle]:
        if not DNextsTypeUtil.is_int(idx):
            return None
        if idx < self.idx_start or idx > self.idx_end:
            return None

        return Candle(
            open=self.opens_arr[idx],
            high=self.highs_arr[idx],
            low=self.lows_arr[idx],
            close=self.closes_arr[idx],
            timestamp=self.timestamps_arr[idx],
        )

    @property
    def candle_start(self) -> Optional[Candle]:
        """
        返回第一根蜡烛的 OHLC 数据
        """
        return self.candle(self.idx_start)

    @property
    def candle_end(self) -> Optional[Candle]:
        """
        返回最后一根蜡烛的 OHLC 数据
        """
        return self.candle(self.idx_end)

    #
    #   返回该波段的 [开始-结束] timestamp
    #
    @property
    def start_end_timestamps(self) -> Tuple[int, int]:
        return [self.timestamp_start, self.timestamp_end]

    #
    #   最高价蜡烛的时间戳
    #
    @property
    def high_time(self) -> int:
        try:
            return int(self.timestamps_arr[self.high_idx])
        except (ValueError, TypeError, IndexError) as e:
            DNextsLogUtil.error(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to convert the value to an int type. idx={self.high_idx}, value={self.timestamps_arr[self.high_idx]}, err={e}"
            )
            return -1

    #
    #   最低价蜡烛的时间戳
    #
    @property
    def low_time(self):
        try:
            return int(self.timestamps_arr[self.low_idx])
        except (ValueError, TypeError, IndexError) as e:
            DNextsLogUtil.error(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to convert the value to an int type. idx={self.high_idx}, value={self.timestamps_arr[self.high_idx]}, err={e}"
            )
            return -1

    @property
    def labels(self) -> str:
        return str(self.count)

    @property
    def length(self) -> float:
        """
        波的价格高度
        价格变动
            = 最高价格 - 最低价格
        """
        return abs(self.high - self.low)

    @property
    def count(self) -> int:
        """
        蜡烛的数量
        """
        if self.idx_start >= 0:
            return self.idx_end - self.idx_start + 1
        else:
            return 0

    @property
    def duration(self) -> int:
        """
        交易持续的蜡烛数量，间接表达了交易持续时间
        """
        return self.count

    @property
    def gross_price_movement(self) -> float:
        """
        结构运行总量

        Gross price movement of Wave
            Gross（最终的）：这里不是指净变动（比如扣掉回撤后的），而是完整的变动范围；
            Price movement（价格波动）：指价格从一个点移动到另一个点；
            Wave（浪）：是艾略特波浪理论中定义的某一段趋势性走势。
        一个波段从起点到终点的“总价格变动幅度”，不管其中价格是如何上下波动的，只看起点和终点之间的差值。
        这个数值用来衡量一段波浪“有多强”，比如一个回调波（像 Wave 2）是不是足够深，是否符合波浪理论的规则。

        数学上表达的含义是「边界极差」：
        边界：指代的是波浪的第一根和最后一根蜡烛，即这个波浪结构的起止两端。
        极差：统计学中常用的术语，表示“最大值与最小值之差”。
        数学：max(High₁, Highₙ) - min(Low₁, Lowₙ)

        某个浪的第一根蜡烛与最后一根蜡烛的，最高价格与最低价格差值的绝对值

        价格移动的幅度（Price movement）
        一个浪的起点到终点的纵向价格差，也就是常说的“净幅度”（net price movement）或“价格长度”。
        """
        if self.idx_end < 0:
            #   类未被初始化为实例
            return 0.0
        maxHigh = self.gross_price_movement_high
        minLow = self.gross_price_movement_low
        return abs(maxHigh - minLow)

    #
    #   单一子波浪起点/终点中最高的价格
    #
    @property
    def gross_price_movement_high(self) -> float:
        """
        结构运行总量 最高价
        """
        if self.idx_end < 0:
            return 0.0  #   类未被初始化为实例

        firstHigh = self.highs_arr[self.idx_start]
        lastHigh = self.highs_arr[self.idx_end]
        return max(firstHigh, lastHigh)

    #
    #   单一子波浪起点/终点中最低的价格
    #
    @property
    def gross_price_movement_low(self) -> float:
        """
        结构运行总量 最低价
        """
        if self.idx_end < 0:
            return 0.0  #   类未被初始化为实例

        firstLow = self.lows_arr[self.idx_start]
        lastLow = self.lows_arr[self.idx_end]
        return min(firstLow, lastLow)

    #
    #   结构价格波动百分比
    #
    @property
    def gross_percentage_movement(self) -> float:
        """
        Returns:
            int :
                1 ~100
                0 - error
        """
        if self.idx_end < 0:
            #   类未被初始化为实例
            return 0

        firstHigh = self.highs_arr[self.idx_start]
        firstLow = self.lows_arr[self.idx_start]
        lastHigh = self.highs_arr[self.idx_end]
        lastLow = self.lows_arr[self.idx_end]

        highest = max(firstHigh, lastHigh)
        lowest = min(firstLow, lastLow)

        if 0 == lowest:
            DNextsLogUtil.error(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 0 lowest price, the percentage cannot be calculated"
            )
            return 0

        #
        return ((highest - lowest) / lowest) * 100

    #
    #   判断两个波浪是否有区间重叠
    #   涨跌趋势都适合
    #
    def is_overlap(self, target_wave_high: float, target_wave_low: float, compare_mode: str = "high_low") -> bool:
        """
        Params:
            compare_mode :
                high_low                : 按照最高最低价格比较
                gross_price_movement    : 按照起点结束点的最高最低价格比较
        """
        __method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_number(target_wave_high) or not DNextsTypeUtil.is_number(target_wave_low):
            raise ValueError(
                f"{ __method_name  } :: invalid target_wave_high={ target_wave_high }, target_wave_low={ target_wave_low }"
            )
        #
        return not (self.high < target_wave_low or target_wave_high < self.low)

    #
    #   判断当前浪与 target_wave 是否有价格重叠
    #
    def is_overlap_w(self, target_wave: MonoWave) -> bool:
        __method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not isinstance(target_wave, MonoWave):
            raise ValueError(f"{ __method_name  } :: invalid retrace_wave, { target_wave }")
        if not DNextsTypeUtil.is_number(target_wave.high) or not DNextsTypeUtil.is_number(target_wave.low):
            raise ValueError(
                f"{ __method_name  } :: invalid target_wave.high={ target_wave.high }, target_wave.low={ target_wave.low }"
            )
        #
        return not (self.high < target_wave.low or target_wave.high < self.low)

    #
    #   计算两个不重叠波浪之间的最小区间间距
    #
    def gap(self, target_wave_high: float, target_wave_low: float) -> float:
        if not DNextsTypeUtil.is_number(target_wave_high) or not DNextsTypeUtil.is_number(target_wave_low):
            return 0.0
        if self.is_overlap(target_wave_high, target_wave_low):
            return 0.0
        diff1 = abs(self.high - target_wave_low)
        diff2 = abs(target_wave_high - self.low)
        # return diff1 if diff1 < diff2 else diff2
        return min(diff1, diff2)

    #
    #   判断某个价格是否进入本波浪范围内
    #
    def is_price_in_range(self, price: float) -> float:
        __method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_number(price):
            raise ValueError(f"{ __method_name  } :: invalid price, { price }")
        #
        return self.low <= price <= self.high

    #   上涨趋势中的回调百分比验证
    def is_valid_up_retracement(self, retrace_wave: MonoWave, threshold: float = 0.7) -> bool:
        """
        判断 retrace_wave浪 是否回撤超过 70% 的 base_wave浪
        参数：
        self/base_wave      - 作为比对的基浪
        retrace_wave        - 需要回撤的浪
        返回：
        - result: 是否满足 >70%
              /\\
             /  \\ 浪2
            /    \\
           /
         浪1
        """
        if not self.is_overlap_w(retrace_wave):
            #   两个价格不重叠的波浪，不存在回调到的可能
            return False

        __method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not isinstance(retrace_wave, MonoWave):
            raise ValueError(f"{ __method_name  } :: invalid retrace_wave, { retrace_wave }")
        if not DNextsTypeUtil.is_number(threshold) or threshold < 0:
            raise ValueError(f"{ __method_name  } :: invalid threshold, { threshold }")

        #   起点/终点最高价格 - 结构运行总量 * threshold，即：回调目标价格
        retracement_target_price = self.gross_price_movement_high - self.gross_price_movement * threshold
        #   retrace_wave 的最低价格要 低于 回调目标价格就算成功
        return retrace_wave.low < retracement_target_price

    #   下跌趋势中的回调百分比验证
    def is_valid_down_retracement(self, retrace_wave: MonoWave, threshold: float = 0.7) -> bool:
        """
        判断 retrace_wave浪 是否回撤超过 70% 的 base_wave浪
        参数：
        self/base_wave      - 作为比对的基浪
        retrace_wave        - 需要回撤的浪
        返回：
        - result: 是否满足 >70%
         浪1 
            \\
             \\    /浪2
              \\  /
               \\/
        """
        if not self.is_overlap_w(retrace_wave):
            #   两个价格不重叠的波浪，不存在回调到的可能
            return False

        __method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not isinstance(retrace_wave, MonoWave):
            raise ValueError(f"{ __method_name  } :: invalid retrace_wave, { retrace_wave }")
        if not DNextsTypeUtil.is_number(threshold) or threshold < 0:
            raise ValueError(f"{ __method_name  } :: invalid threshold, { threshold }")

        #   起点/终点最高价格 - 结构运行总量 * threshold，即：回调目标价格
        retracement_target_price = self.gross_price_movement_low + self.gross_price_movement * threshold
        #   retrace_wave 的最高价格要 高于 回调目标价格就算成功
        return retrace_wave.high > retracement_target_price

    #
    #   序列化成 dict
    #
    def to_dict(self):
        result = {}
        for field in self.__dict__:
            if field == "end_cache":
                continue
            #
            val = getattr(self, field)
            if isinstance(val, np.ndarray):
                result[field] = val.tolist()  # numpy 数组转 list
            else:
                if field in self.INT_FIELDS:
                    val = int(val)
                result[field] = val
        return result

    #
    #   反序列化成类实例
    #
    @classmethod
    def from_dict(cls, data):
        opens = np.array(data["opens_arr"])
        highs = np.array(data["highs_arr"])
        lows = np.array(data["lows_arr"])
        closes = np.array(data["closes_arr"])
        timestamps = np.array(data["timestamps_arr"])
        idx_start = int(data.get("idx_start", 0))
        skip = int(data.get("skip_n", 0))

        wave = cls(opens, highs, lows, closes, timestamps, idx_start, skip)
        # 恢复其它属性
        wave.label = data.get("label", None)
        wave.idx_end = int(data.get("idx_end", -1))
        wave.degree = int(data.get("degree", 0))
        wave.timestamp_start = int(data.get("timestamp_start", 0))
        wave.timestamp_end = int(data.get("timestamp_end", 0))

        wave.high = data.get("high", 0.0)
        wave.low = data.get("low", 0.0)
        wave.high_idx = int(data.get("high_idx", -1))
        wave.low_idx = int(data.get("low_idx", -1))

        #
        return wave

    ############################################################
    #   for storage
    def to_storage_dict(self, include_arrays: bool = False):
        result = self.to_dict()
        if not include_arrays:
            for field in self.NP_ARRAY_FIELDS:
                result.pop(field, None)
        return result

    ############################################################
    #   for storage
    @classmethod
    def from_storage_dict(cls, data, shared_arrays=None):
        restored = dict(data)

        if shared_arrays is not None:
            for field in cls.NP_ARRAY_FIELDS:
                if field not in restored and field in shared_arrays:
                    restored[field] = shared_arrays[field]

        return cls.from_dict(restored)

    #
    #   序列化成 JSON 字符串
    #
    def to_json(self):
        try:
            return json.dumps(self.to_dict())
        except Exception as e:
            DNextsLogUtil.error(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: error: {e}")
            return None

    #
    #   从 JSON 字符串反序列化为类实例
    #
    @classmethod
    def from_json(cls, json_str):
        try:
            data = json.loads(json_str)
            return cls.from_dict(data)
        except Exception as e:
            DNextsLogUtil.error(f"{ cls.__name__ }.{ DNextsSysUtil.current_method_name() } :: error: {e}")
            return None

    #
    #   在毫秒级时间戳数组中查找目标值的索引
    #
    def find_timestamp_index(self, target: int) -> Optional[int]:
        """
        Returns:
            如果找到，返回第一个匹配的索引（int）。
            如果没找到，返回 None
        """
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamps(self.timestamps_arr):
            return None
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(target):
            return None

        #
        #   indices 是数组，例如：[1]，[3]，如果没有查询到返回 []
        #
        indices = np.where(self.timestamps_arr == target)[0]
        if indices.size > 0:
            return int(indices[0])  # 转为 Python int，避免 numpy.int64
        #
        return None

    # @classmethod
    # def from_wave_pattern(cls, wave_pattern):
    #     lows = highs = dates = np.zeros(10)  # dummy arrays to init class

    #     if len(wave_pattern.waves.keys()) == 5:
    #         low = wave_pattern.waves.get("wave1").low
    #         low_idx = wave_pattern.waves.get("wave1").low_idx
    #         high = wave_pattern.waves.get("wave5").high
    #         high_idx = wave_pattern.waves.get("wave5").high_idx
    #         date_start = wave_pattern.waves.get("wave1").date_start
    #         date_extreme = wave_pattern.waves.get("wave5").date_extreme

    #         monowave_up = cls(lows, highs, dates, 0)

    #         monowave_up.low, monowave_up.low_idx, monowave_up.high, monowave_up.high_idx = low, low_idx, high, high_idx
    #         monowave_up.date_start, monowave_up.date_extreme = date_start, date_extreme

    #         monowave_up.degree = wave_pattern.waves.get("wave1").degree + 1
    #         return monowave_up

    #     elif len(wave_pattern.waves.keys()) == 3:
    #         low = wave_pattern.waves.get("wave3").low
    #         low_idx = wave_pattern.waves.get("wave3").low_idx
    #         high = wave_pattern.waves.get("wave1").high
    #         high_idx = wave_pattern.waves.get("wave1").high_idx
    #         date_start = wave_pattern.waves.get("wave1").date_start
    #         date_extreme = wave_pattern.waves.get("wave3").date_extreme

    #         monowave_down = cls(lows, highs, dates, 0)
    #         monowave_down.low, monowave_down.low_idx, monowave_down.high, monowave_down.high_idx = low, low_idx, high, high_idx
    #         monowave_down.date_start, monowave_down.date_extreme = date_start, date_extreme

    #         monowave_down.degree = wave_pattern.waves.get("wave1").degree + 1

    #         return monowave_down

    #     else:
    #         raise ValueError("RuleValidator other than 3 or 5 waves implemented, yet.")
