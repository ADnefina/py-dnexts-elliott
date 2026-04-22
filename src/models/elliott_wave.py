import json
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

import numpy as np


#   只在类型检查阶段导入，不在运行时导入
# if TYPE_CHECKING:
from models.derivable_dataclass import DerivableDataclass
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveResult
from dnextsutils.enums import DNextsEnumWaveType
from dnextsutils.enums import DNextsEnumTimeframe
from waves.mono_wave import MonoWave
from waves.mono_wave_up import MonoWaveUp
from waves.mono_wave_down import MonoWaveDown
from options.wave_option import WaveOption


@dataclass
class ElliottWave(DerivableDataclass):
    STORAGE_SUBWAVES_ARRAYS_FIELD = "subwaves_arrays"

    #   市场趋势：牛市（向上）、熊市（向下）
    market_trend: DNextsEnumMarketTrend = None

    #   波浪大类：驱动浪、调整浪
    wave_category: DNextsEnumWaveCategory = None

    #   波浪类型：推动浪、引导楔形 ……
    wave_type: DNextsEnumWaveType = None

    #   分析结果
    wave_result: DNextsEnumWaveResult = None

    #   WaveOption
    wave_option: WaveOption = None

    #   timeframe
    timeframe: DNextsEnumTimeframe = None

    #   开始时间戳，结束时间戳
    wave_timestamp_start: int = None
    wave_timestamp_end: int = None

    #   波浪列表：[ MonoWaveUp, MonoWaveDown, ... ]
    subwaves: List[MonoWave] = None

    #   analysis_candidates.id
    candidate_id: int = None

    #   错误信息
    err: str = None

    #   子浪数量：3、5
    @property
    def subwave_count(self) -> int:
        return len(self.subwaves)

    def __post_init__(self):
        if self.subwaves:
            new_subwaves = []
            for sw in self.subwaves:
                if isinstance(sw, dict):
                    new_subwaves.append(MonoWave.from_dict(sw))
                else:
                    new_subwaves.append(sw)
            self.subwaves = new_subwaves

    #
    #   相等比较
    #
    def __eq__(self, other):
        if not isinstance(other, ElliottWave):
            return NotImplemented

        return (
            self.market_trend == other.market_trend
            and self.wave_category == other.wave_category
            and self.wave_type == other.wave_type
            and self.wave_result == other.wave_result
            and self.timeframe == other.timeframe
            and int(self.wave_timestamp_start) == int(other.wave_timestamp_start)
            and int(self.wave_timestamp_end) == int(other.wave_timestamp_end)
            and int(self.subwave_count) == int(other.subwave_count)
            #
            #   MonoWave 已经实现了 __eq__ Python 的 list 已经内置了逐元素比较逻辑
            #   也就是说：
            #   self.subwaves == other.subwaves
            #   会等价于：
            #   len( self.subwaves ) == len( other.subwaves ) and all( x == y for x, y in zip( self.subwaves, other.subwaves ) )
            #
            and self.subwaves == other.subwaves
        )

    def __hash__(self):
        subwave_hashs = tuple(hash(w) for w in self.subwaves)  # 用每个 MonoWave 的 hash
        return hash(
            (
                self.market_trend,
                self.wave_category,
                self.wave_type,
                self.wave_result,
                self.timeframe,
                (int(self.wave_timestamp_start) if self.wave_timestamp_start is not None else None),
                (int(self.wave_timestamp_end) if self.wave_timestamp_end is not None else None),
                int(self.subwave_count) if self.subwave_count is not None else None,
                subwave_hashs,  # tuple of ints, 可哈希
            )
        )

    #
    #   获取全部的 timestamps 列表
    #
    def get_full_timestamps(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.subwaves[0].timestamps_arr

    def get_full_opens(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.subwaves[0].opens_arr

    def get_full_highs(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.subwaves[0].highs_arr

    def get_full_lows(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.subwaves[0].lows_arr

    def get_full_closes(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.subwaves[0].closes_arr

    #
    #   检测 subwaves 是否正确
    #
    def is_valid_subwaves(self) -> bool:
        if not isinstance(self.subwaves, list):
            return False
        if 0 == len(self.subwaves):
            return False
        if len(self.subwaves) != self.subwave_count:
            return False

        for wave in self.subwaves:
            if not isinstance(wave, MonoWave):
                return False

        return True

    def get_last_subwave_extreme_price(self) -> Optional[float]:
        if DNextsEnumWaveType.IMPULSE == self.wave_type:
            #   推动浪
            #   浪5的价格变动（最高最低价格差绝对值） 不能大于 浪3的价格变动（最高最低价格差绝对值）的 6 倍
            if self.subwave_count < 5:
                return None
            if DNextsEnumMarketTrend.UPTREND == self.market_trend:
                return self.subwaves[2].gross_price_movement * 6 + self.subwaves[4].gross_price_movement_low
            elif DNextsEnumMarketTrend.DOWNTREND == self.market_trend:
                return max(
                    0,
                    self.subwaves[4].gross_price_movement_high - self.subwaves[2].gross_price_movement * 6,
                )

            return None

        elif DNextsEnumWaveType.DIAGONAL_LEADING == self.wave_type:
            #   引导楔形
            #   💎 浪5的结构运行总量在与浪1和浪3比较时，绝不能是最长的一浪
            #   所以浪5的结构运行总量的极值是：浪3的结构运行总量
            if self.subwave_count < 5:
                return None
            if DNextsEnumMarketTrend.UPTREND == self.market_trend:
                return self.subwaves[2].gross_percentage_movement + self.subwaves[4].gross_price_movement_low
            elif DNextsEnumMarketTrend.DOWNTREND == self.market_trend:
                return max(
                    0,
                    self.subwaves[4].gross_price_movement_high - self.subwaves[2].gross_percentage_movement,
                )

            return None

        elif DNextsEnumWaveType.DIAGONAL_ENDING == self.wave_type:
            #   终结楔形
            #   💎 浪5的结构运行总量在与浪1和浪3比较时，绝不能是最长的一浪
            #   所以浪5的结构运行总量的极值是：浪3的结构运行总量
            if self.subwave_count < 5:
                return None
            return self.subwaves[2].gross_percentage_movement

        elif DNextsEnumWaveType.TRIANGLE_CONTRACTING == self.wave_type:
            #   收敛三角形
            #   🍏 在收敛三角形（CT）中，浪E的价格幅度必须小于浪D，但不得低于浪D价格幅度的25%
            if self.subwave_count < 5:
                return None
            if DNextsEnumMarketTrend.UPTREND == self.market_trend:
                return self.subwaves[3].gross_price_movement * 0.25 + self.subwaves[4].gross_price_movement_low
            elif DNextsEnumMarketTrend.DOWNTREND == self.market_trend:
                return max(
                    0,
                    self.subwaves[4].gross_price_movement_high - self.subwaves[3].gross_price_movement * 0.25,
                )

            return None

        elif DNextsEnumWaveType.TRIANGLE_EXPANDING == self.wave_type:
            #   扩张三角形
            #   🍎 在扩张三角形（ET）中，浪E的结构运行总量必须大于浪D，且浪D的结构运行总量不得低于浪E的50%
            if self.subwave_count < 5:
                return None
            if DNextsEnumMarketTrend.UPTREND == self.market_trend:
                return self.subwaves[3].gross_price_movement * 2 + self.subwaves[4].gross_price_movement_low
            elif DNextsEnumMarketTrend.DOWNTREND == self.market_trend:
                return max(
                    0,
                    self.subwaves[4].gross_price_movement_high - self.subwaves[3].gross_price_movement * 2,
                )

            return None

        elif DNextsEnumWaveType.FLAT == self.wave_type or DNextsEnumWaveType.ZIGZAG == self.wave_type:
            #
            #   平台型
            # 浪C 在 结构运行总量 上不得超过浪A 或浪B 中的任一浪的 10 倍
            #
            #   锯齿形
            #   💎 浪C在 结构运行总量 不得超过 波浪A的 10 倍
            # 💎 浪C在 结构运行总量 不得超过 波浪B的 10 倍
            #
            if self.subwave_count < 3:
                return None
            min_ab_gross_price_movement = min(
                self.subwaves[0].gross_price_movement,
                self.subwaves[1].gross_price_movement,
            )
            if DNextsEnumMarketTrend.UPTREND == self.market_trend:
                return min_ab_gross_price_movement * 10 + self.subwaves[2].gross_price_movement_low
            elif DNextsEnumMarketTrend.DOWNTREND == self.market_trend:
                return max(
                    0,
                    self.subwaves[2].gross_price_movement_high - min_ab_gross_price_movement * 10,
                )

            return None

        elif DNextsEnumWaveType.ZIGZAG_DOUBLE == self.wave_type or DNextsEnumWaveType.SIDEWAYS_DOUBLE == self.wave_type:
            #
            #   双锯齿形
            # 🍏 浪Y 在结构运行总量或时间上，均不得超过 X 浪或 W 浪的 5 倍
            #
            #   双重横向结构
            # 🍏 浪Y 的结构运行总量和时间均不得超过 浪X 或 浪W 的 5 倍
            #
            if self.subwave_count < 3:
                return None
            min_ab_gross_price_movement = min(
                self.subwaves[0].gross_price_movement,
                self.subwaves[1].gross_price_movement,
            )
            if DNextsEnumMarketTrend.UPTREND == self.market_trend:
                return min_ab_gross_price_movement * 5 + self.subwaves[2].gross_price_movement_low
            elif DNextsEnumMarketTrend.DOWNTREND == self.market_trend:
                return max(
                    0,
                    self.subwaves[2].gross_price_movement_high - min_ab_gross_price_movement * 5,
                )

            return None

        elif DNextsEnumWaveType.ZIGZAG_TRIPLE == self.wave_type or DNextsEnumWaveType.SIDEWAYS_TRIPLE == self.wave_type:
            #
            #   双锯齿形
            # ♦️ 浪Z 在结构运行总量和时间上均不得超过 XX 浪、Y 浪、X 浪或 W 浪的 5 倍
            #
            #   双重横向结构
            # 🍎 浪Z 的结构运行总量和时间均不得超过 浪XX、Y、X 或 W中的任意一个的 5 倍
            if self.subwave_count < 5:
                return None
            min_wxyxx_gross_price_movement = min(
                self.subwaves[0].gross_price_movement,
                self.subwaves[1].gross_price_movement,
                self.subwaves[2].gross_price_movement,
                self.subwaves[3].gross_price_movement,
            )
            if DNextsEnumMarketTrend.UPTREND == self.market_trend:
                return min_wxyxx_gross_price_movement * 5 + self.subwaves[4].gross_price_movement_low
            elif DNextsEnumMarketTrend.DOWNTREND == self.market_trend:
                return max(
                    0,
                    self.subwaves[4].gross_price_movement_high - min_wxyxx_gross_price_movement * 5,
                )

            return None

        return None

    #
    #   获取所有单一波拐点的时间戳
    #
    def get_pivot_indexes(self) -> Optional[List[int]]:
        if not self.is_valid_subwaves():
            return None

        pivot_indexes = []
        if isinstance(self.subwaves, list) and len(self.subwaves) > 0:
            pivot_indexes.append(self.subwaves[0].idx_start)
            for wave in self.subwaves:
                pivot_indexes.append(wave.idx_end)
        #
        return [int(x) for x in pivot_indexes]

    #
    #   获取所有单一波拐点的时间戳
    #
    def get_pivot_timestamps(self) -> Optional[List[int]]:
        if not self.is_valid_subwaves():
            return None

        pivot_timestamps = [self.subwaves[0].timestamp_start]
        for wave in self.subwaves:
            pivot_timestamps.append(wave.timestamp_end)
        #
        return [int(x) for x in pivot_timestamps]

    #
    #   获取有效的 timestamps 列表
    #
    def get_valid_timestamps(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.__get_valid_items(self.subwaves[0].timestamps_arr)

    def get_valid_opens(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.__get_valid_items(self.subwaves[0].opens_arr)

    def get_valid_highs(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.__get_valid_items(self.subwaves[0].highs_arr)

    def get_valid_lows(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.__get_valid_items(self.subwaves[0].lows_arr)

    def get_valid_closes(self) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        #
        return self.__get_valid_items(self.subwaves[0].closes_arr)

    def __get_valid_items(self, values: np.ndarray) -> Optional[np.ndarray]:
        if not self.is_valid_subwaves():
            return None
        if not isinstance(values, np.ndarray):
            return None
        #
        idx_start: int = self.subwaves[0].idx_start
        idx_end: int = self.subwaves[-1].idx_end + 1
        if idx_start >= 0 and idx_end <= len(values):
            return values[idx_start:idx_end]
        #
        return None

    #
    #   序列化成 dict
    #
    def to_dict(self) -> Dict[str, Any]:
        #   尝试导入
        try:
            from options.wave_option import WaveOption
        except ImportError:
            WaveOption = None
        try:
            from waves.mono_wave import MonoWave
        except ImportError:
            MonoWave = None

        #   开始序列化
        result = {}
        for field_name in self.__dataclass_fields__:
            val = getattr(self, field_name)
            if isinstance(val, WaveOption):
                #   WaveOption
                result[field_name] = val.to_dict()
            elif isinstance(val, list) and val and isinstance(val[0], MonoWave):
                #   MonoWave
                result[field_name] = [w.to_dict() for w in val]
            else:
                if isinstance(val, np.integer):
                    val = int(val)
                elif isinstance(val, np.floating):
                    val = float(val)
                result[field_name] = val
        return result

    #
    #   反序列化为 ElliottWave 类实例
    #
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ElliottWave":
        # #   尝试导入
        # try:
        #     from options.wave_option import WaveOption
        # except ImportError:
        #     WaveOption = None
        # try:
        #     from waves.mono_wave_up import MonoWaveUp
        #     from waves.mono_wave_down import MonoWaveDown
        # except ImportError:
        #     MonoWaveUp = None
        #     MonoWaveDown = None

        # wave_option 反序列化
        if "wave_option" in data and data["wave_option"]:
            data["wave_option"] = WaveOption.from_dict(data["wave_option"])

        # subwaves 反序列化
        if "subwaves" in data and data["subwaves"]:
            wave_list = []
            for w in data["subwaves"]:
                # 已经是 MonoWave 对象则直接添加
                if isinstance(w, (MonoWaveUp, MonoWaveDown)):
                    wave_list.append(w)
                # dict => MonoWave 对象
                elif isinstance(w, dict):
                    if w.get("mono_type") == "MonoWaveUp":
                        wave_list.append(MonoWaveUp.from_dict(w))
                    elif w.get("mono_type") == "MonoWaveDown":
                        wave_list.append(MonoWaveDown.from_dict(w))
                    else:
                        raise TypeError(f"Unknown subwave type: {w.get('mono_type')}")
                else:
                    raise TypeError(f"Unexpected type in subwaves: {type(w)}")
            data["subwaves"] = wave_list
        else:
            data["subwaves"] = []

        # 构造 ElliottWave
        return cls(**{field_name: data.get(field_name) for field_name in cls.__dataclass_fields__})

    ############################################################
    #   for storage
    @staticmethod
    def _arrays_equal(left, right) -> bool:
        if left is None or right is None:
            return left is right
        return np.array_equal(left, right)

    def _get_shared_subwaves_arrays(self) -> Optional[Dict[str, Any]]:
        if not self.subwaves:
            return None

        first_wave = self.subwaves[0]
        if not isinstance(first_wave, MonoWave):
            return None

        shared = {}
        for field in MonoWave.NP_ARRAY_FIELDS:
            value = getattr(first_wave, field, None)
            if not isinstance(value, np.ndarray):
                return None
            shared[field] = value.tolist()

        for wave in self.subwaves[1:]:
            if not isinstance(wave, MonoWave):
                return None
            for field in MonoWave.NP_ARRAY_FIELDS:
                if not self._arrays_equal(getattr(wave, field, None), getattr(first_wave, field, None)):
                    return None

        return shared

    def to_storage_dict(self) -> Dict[str, Any]:
        result = self.to_dict()

        shared_arrays = self._get_shared_subwaves_arrays()
        if shared_arrays is None:
            # 子浪数组不一致时，回退老格式，保证正确性优先。
            return result

        compact_subwaves = []
        for wave in self.subwaves:
            compact_subwaves.append(wave.to_storage_dict(include_arrays=False))

        result["subwaves"] = compact_subwaves
        result[self.STORAGE_SUBWAVES_ARRAYS_FIELD] = shared_arrays
        result["storage_format"] = "elliott_wave_compact_subwaves_v1"
        return result

    @classmethod
    def from_storage_dict(cls, data: Dict[str, Any]) -> "ElliottWave":
        restored = dict(data)

        # wave_option 反序列化
        if "wave_option" in restored and restored["wave_option"]:
            restored["wave_option"] = WaveOption.from_dict(restored["wave_option"])

        shared_arrays = restored.get(cls.STORAGE_SUBWAVES_ARRAYS_FIELD)

        wave_list = []
        for w in restored.get("subwaves") or []:
            if isinstance(w, (MonoWaveUp, MonoWaveDown)):
                wave_list.append(w)
                continue

            if not isinstance(w, dict):
                raise TypeError(f"Unexpected type in subwaves: {type(w)}")

            sw_data = dict(w)
            if shared_arrays is not None:
                for field in MonoWave.NP_ARRAY_FIELDS:
                    if field not in sw_data and field in shared_arrays:
                        sw_data[field] = shared_arrays[field]

            mono_type = sw_data.get("mono_type")
            if mono_type == "MonoWaveUp":
                wave_list.append(MonoWaveUp.from_dict(sw_data))
            elif mono_type == "MonoWaveDown":
                wave_list.append(MonoWaveDown.from_dict(sw_data))
            else:
                raise TypeError(f"Unknown subwave type: {mono_type}")

        restored["subwaves"] = wave_list

        # 删除 storage 额外字段，避免传给 dataclass 构造函数。
        restored.pop(cls.STORAGE_SUBWAVES_ARRAYS_FIELD, None)
        restored.pop("storage_format", None)

        return cls(**{field_name: restored.get(field_name) for field_name in cls.__dataclass_fields__})

    def to_storage_json(self) -> str:
        try:
            return json.dumps(self.to_storage_dict())
        except Exception as e:
            print(f"{self.__class__.__name__}.to_storage_json error: {e}")
            return None

    @classmethod
    def from_storage_json(cls, json_str) -> "ElliottWave":
        try:
            data = json.loads(json_str)
            return cls.from_storage_dict(data)
        except Exception as e:
            print(f"{cls.__name__}.from_storage_json error: {e}")
            return None

    #
    #   序列化成 JSON 字符串
    #
    def to_json(self) -> str:
        try:
            dict_data = self.to_dict()
            return json.dumps(dict_data)
        except Exception as e:
            print(f"{self.__class__.__name__}.to_json error: {e}")
            return None

    #
    #   从 JSON 字符串开始反序列化为类实例
    #
    @classmethod
    def from_json(cls, json_str) -> "ElliottWave":
        try:
            data = json.loads(json_str)
            return cls.from_dict(data)
        except Exception as e:
            print(f"{cls.__name__}.from_json error: {e}")
            return None


#
#   获取一个空的 Elliott 波浪结构
#
def get_empty_elliott_wave(
    market_trend: "DNextsEnumMarketTrend" = None,
    wave_category: "DNextsEnumWaveCategory" = None,
    wave_type: "DNextsEnumWaveType" = None,
    timeframe: "DNextsEnumTimeframe" = None,
) -> ElliottWave:
    """
    返回一个空的 elliott wave
    """
    return ElliottWave(
        market_trend=market_trend,
        wave_category=wave_category,
        wave_type=wave_type,
        wave_result=None,
        wave_option=None,
        timeframe=timeframe,
        wave_timestamp_start=None,
        wave_timestamp_end=None,
        subwaves=[],
    )


#
#   检测是否是合法的 Elliott 结构
#
def is_valid_elliott_wave(obj) -> bool:
    if not isinstance(obj, ElliottWave):
        return False

    if not isinstance(obj.subwaves, list):
        return False
    for mono_wave in obj.subwaves:
        if not isinstance(mono_wave, MonoWave):
            return False

    return True
