import json
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

import numpy as np


#   只在类型检查阶段导入，不在运行时导入
# if TYPE_CHECKING:
from models.derivable_dataclass import DerivableDataclass
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_result import EnumWaveResult
from enums.enum_wave_type import EnumWaveType
from enums.enum_timeframe import EnumTimeframe
from waves.mono_wave import MonoWave
from options.wave_option import WaveOption


@dataclass
class ElliottWave(DerivableDataclass):

    #   市场趋势：牛市（向上）、熊市（向下）
    market_trend: EnumMarketTrend = None

    #   波浪大类：驱动浪、调整浪
    wave_category: EnumWaveCategory = None

    #   波浪类型：推动浪、引导楔形 ……
    wave_type: EnumWaveType = None

    #   分析结果
    wave_result: EnumWaveResult = None

    #   WaveOption
    wave_option: WaveOption = None

    #   timeframe
    timeframe: EnumTimeframe = None

    #   开始时间戳，结束时间戳
    wave_timestamp_start: int = None
    wave_timestamp_end: int = None

    #   子浪数量：3、5
    @property
    def subwave_count(self) -> int:
        return len(self.subwaves)

    #   波浪列表：[ MonoWaveUp, MonoWaveDown, ... ]
    subwaves: List[MonoWave] = None

    #   错误信息
    err: str = None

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
                int(self.wave_timestamp_start) if self.wave_timestamp_start is not None else None,
                int(self.wave_timestamp_end) if self.wave_timestamp_end is not None else None,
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

    #
    #   获取所有单一波拐点的时间戳
    #
    def get_pivot_indexes(self) -> Optional[List[int]]:
        if not self.is_valid_subwaves():
            return None

        pivot_indexes = [self.subwaves[0].idx_start]
        for wave in self.subwaves:
            pivot_indexes.append[wave.idx_end]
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
        #   尝试导入
        try:
            from options.wave_option import WaveOption
        except ImportError:
            WaveOption = None
        try:
            from waves.mono_wave_up import MonoWaveUp
            from waves.mono_wave_down import MonoWaveDown
        except ImportError:
            MonoWaveUp = None
            MonoWaveDown = None

        if "wave_option" in data and data["wave_option"]:
            data["wave_option"] = WaveOption.from_dict(data["wave_option"])
        if "subwaves" in data and data["subwaves"]:
            wave_list = []
            for w in data["subwaves"]:
                if "MonoWaveUp" == w["mono_type"]:
                    wave_list.append(MonoWaveUp.from_dict(w))
                elif "MonoWaveDown" == w["mono_type"]:
                    wave_list.append(MonoWaveDown.from_dict(w))
            data["subwaves"] = wave_list
        return cls(**{field_name: data.get(field_name) for field_name in cls.__dataclass_fields__})

    #
    #   序列化成 JSON 字符串
    #
    def to_json(self) -> str:
        try:
            return json.dumps(self.to_dict())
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
    market_trend: "EnumMarketTrend" = None,
    wave_category: "EnumWaveCategory" = None,
    wave_type: "EnumWaveType" = None,
    timeframe: "EnumTimeframe" = None,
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
