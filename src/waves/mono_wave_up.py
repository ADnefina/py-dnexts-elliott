from __future__ import annotations
from typing import Optional, Tuple
import numpy as np
from dnextsutils.utils import DNextsDatetimeUtil
from waves.core import (
    find_peak,
    find_next_higher_peak,
)
from waves.mono_wave import SCAN_MIN_CANDLES, MonoWave


#
#   单一上升波
#   Describes a upwards movement, which can have [skip_n] smaller downtrends
#
class MonoWaveUp(MonoWave):

    #
    #   constructor
    #
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.idx_end = None
        self.timestamp_end = None

        #   波谷
        self.low_idx = self.idx_start  #   WaveAnalyzer 分析得到的开始位置，赋值给 low_idx

        #   下面的 if else 逻辑用来查找确认：
        #   .high_idx, .low_idx, .idx_start, .idx_end
        if DNextsDatetimeUtil.is_valid_millisecond_timestamp(self.pivot_timestamp):
            #   .pivot_timestamp 是毫秒级的时间戳，表示结束时间戳
            #   用户自定义：波峰、波谷
            self.high_idx = self.find_timestamp_index(target=self.pivot_timestamp)  #   指定结束的低点
        else:
            #   波峰
            _, self.high_idx = self.find_end_with_cache()  #   找到最高价格以及最高价格对应的索引

        if self.high_idx is not None:
            self.idx_end = self.high_idx
            self.high = self.highs_arr[self.high_idx]
            self.low = self.lows_arr[self.low_idx]
            self.timestamp_start = self.timestamps_arr[self.idx_start]
            self.timestamp_end = self.timestamps_arr[self.idx_end]

        #
        self.end_cache = None

    #
    #   返回该波段的价格范围（最低点、最高点）
    #
    @property
    def points(self) -> Tuple[float, float]:
        return self.low, self.high

    #
    #   up - find end with cache
    #
    def find_end_with_cache(
        self,
        min_candles: int = SCAN_MIN_CANDLES,
        tolerance: float = 0.001,
    ):
        if self.end_cache is None:
            return self.find_end(min_candles=min_candles, tolerance=tolerance)

        #   cache key
        key = (
            "up",
            id(self.lows_arr),
            id(self.highs_arr),
            int(self.idx_start),
            int(self.skip_n),
            int(min_candles),
            float(tolerance),
        )
        if key not in self.end_cache:
            self.end_cache[key] = self.find_end(min_candles=min_candles, tolerance=tolerance)

        return self.end_cache[key]

    #
    #   Finds the end of this MonoWave
    #
    def find_end(self, min_candles: int = SCAN_MIN_CANDLES, tolerance: float = 0.001) -> Tuple[Optional[int], Optional[int]]:
        """
        Return:
            high, high_idx
        """

        #   此波浪开始点蜡烛的 low 值
        low_at_start = self.lows_arr[self.idx_start]

        #   从起点 idx_start 开始，在给定的价格序列中找到一个初步的局部最高点
        high, high_idx = find_peak(
            lows_arr=self.lows_arr,
            highs_arr=self.highs_arr,
            idx_start=self.idx_start,
            tolerance=tolerance,
        )
        if -1 == high_idx:
            return None, None
        # #   added @20250806:
        # #   or (min_candles > 0 and (high_idx - self.idx_start + 1) < min_candles)
        # if -1 == high_idx or (min_candles > 0 and (high_idx - self.idx_start + 1) < min_candles):
        #     #   尝试用 prev_high = low_at_start 找第一个突破并形成初始 high
        #     high, high_idx = find_next_higher_peak(
        #         lows_arr=self.lows_arr,
        #         highs_arr=self.highs_arr,
        #         idx_start=self.idx_start,
        #         prev_high=low_at_start,
        #         tolerance=tolerance,
        #     )
        #     if high_idx == -1:
        #         #   依然无法找到，就真不行
        #         return None, None

        #
        #   根据 WavaOptions.skip_n 尝试跳过一些小的下跌段，以寻找更大的上升波段
        #   self.skip_n 的取值范围 0～15，取决于用户自己定义的跳跃范围
        #
        for _ in range(self.skip_n):
            #   在初步高点之后，再尝试找 skip_n 个后续的突破指定高点（high）后的新高点（“跳过”中间小幅调整）。
            new_high, new_high_idx = find_next_higher_peak(
                lows_arr=self.lows_arr,
                highs_arr=self.highs_arr,
                idx_start=high_idx,
                prev_high=high,
                tolerance=tolerance,
            )
            if -1 == new_high_idx or new_high_idx <= self.idx_start:
                #   return None, None
                #   不需要返回 None, None，因为上面的 low, low_idx 也许可用
                #   此时，只需要 break，然后判断数据是否可用即可
                break

            if new_high > high:
                #   若找到，则更新 high, high_idx
                high = new_high
                high_idx = new_high_idx

        if high_idx > self.idx_start and np.min(self.lows_arr[self.idx_start : high_idx]) < low_at_start:
            #   如果在上涨的过程中有回调得比起点还低，那么这个上涨趋势就无效了，直接中断。
            #   如果在上涨波段的过程中，出现了比起点还低的价格，说明趋势已经被破坏了，就不再认为是一个有效的上涨波段
            return None, None
        #
        if min_candles > 0 and (high_idx - self.idx_start + 1) < min_candles:
            #   min_candles == 0 表示不限制
            return None, None

        #
        return high, high_idx
