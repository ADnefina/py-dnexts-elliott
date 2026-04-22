from __future__ import annotations
from typing import Optional, Tuple
import numpy as np
from dnextsutils.utils import DNextsDatetimeUtil
from waves.core import (
    find_valley,
    find_next_lower_valley,
)
from waves.mono_wave import SCAN_MIN_CANDLES, MonoWave


#
#   单一下降波
#
class MonoWaveDown(MonoWave):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.idx_end = None
        self.timestamp_end = None

        #   波峰
        self.high_idx = self.idx_start  #   WaveAnalyzer 分析得到的开始位置，赋值给 high_idx

        #   下面的 if else 逻辑用来查找确认：
        #   .high_idx, .low_idx, .idx_start, .idx_end
        if DNextsDatetimeUtil.is_valid_millisecond_timestamp(self.pivot_timestamp):
            #   .pivot_timestamp 是毫秒级的时间戳，表示结束时间戳
            #   用户自定义：波峰、波谷
            self.low_idx = self.find_timestamp_index(target=self.pivot_timestamp)  #   指定结束的低点
        else:
            #   波谷
            self.low, self.low_idx = self.find_end_with_cache()  #   分析最低价格以及对应的索引

        if self.low_idx is not None:
            self.idx_end = self.low_idx
            self.high = self.highs_arr[self.high_idx]
            self.low = self.lows_arr[self.low_idx]
            self.timestamp_start = self.timestamps_arr[self.idx_start]
            self.timestamp_end = self.timestamps_arr[self.idx_end]

        #
        self.end_cache = None

    #
    #   返回这波下降趋势的高点和低点
    #
    @property
    def points(self) -> Tuple[float, float]:
        return self.high, self.low

    #
    #   down - find end with cache
    #
    def find_end_with_cache(
        self,
        min_candles: int = SCAN_MIN_CANDLES,
        tolerance: float = 0.001,
    ):
        if self.end_cache is None:
            return self.find_end(min_candles=min_candles, tolerance=tolerance)

        key = (
            "down",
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
    #   Finds the end of this MonoWave (downwards)
    #
    def find_end(self, min_candles: int = SCAN_MIN_CANDLES, tolerance: float = 0.001) -> Tuple[Optional[int], Optional[int]]:

        #   记录该波浪第一个蜡烛的最高价格
        high_at_start = self.highs_arr[self.idx_start]

        #   沿着时间序列向后查找“连续下降的最低点”，一旦遇到不再下降的点就停止，返回当前的最低值和它的索引
        #   find_valley 错误时，返回 0.0, -1
        low, low_idx = find_valley(
            lows_arr=self.lows_arr,
            highs_arr=self.highs_arr,
            idx_start=self.idx_start,
            tolerance=tolerance,
        )
        if -1 == low_idx:
            return None, None
        # #   added @20250806:
        # #   or (min_candles > 0 and (high_idx - self.idx_start + 1) < min_candles)
        # if -1 == low_idx or (min_candles > 0 and (low_idx - self.idx_start + 1) < min_candles):
        #     #   尝试用 prev_low = high_at_start 找第一个突破并形成初始 high
        #     low, low_idx = find_next_lower_valley(
        #         lows_arr=self.lows_arr,
        #         highs_arr=self.highs_arr,
        #         idx_start=self.idx_start,
        #         prev_low=high_at_start,
        #         tolerance=tolerance,
        #     )
        #     if -1 == low_idx:
        #         return None, None

        #
        #   连续 self.skip_n 次，寻找跌破 low 的点
        #   寻找连续的多个跌破指定的低点的更低点
        #
        for _ in range(self.skip_n):
            #
            #   在价格向下突破前低之后，识别下一个更低的结构性低点。
            #   在价格向下跌破一个既定低点（prev_low）之后，识别下一个更低的有效低点，并返回该低点及其位置。
            #   用来判断：下跌趋势是否延续，并且新低点在哪儿形成。
            #
            new_low, new_low_idx = find_next_lower_valley(
                lows_arr=self.lows_arr, highs_arr=self.highs_arr, idx_start=low_idx, prev_low=low
            )
            if -1 == new_low_idx or new_low_idx <= self.idx_start:
                #   return None, None
                #   不需要返回 None, None，因为上面的 low, low_idx 也许可用
                #   此时，只需要 break，然后判断数据是否可用即可
                break

            if new_low < low:
                #   找到的新低点比当前的低点更低，则更新当前的最低点和其索引
                low = new_low
                low_idx = new_low_idx

            # TODO
            # what to do if no more minima can be found?
            # if act_low > low:
            #    return None, None
        # if low > np.min(self.lows_arr[low_idx:]):
        #    return None, None
        # else:

        if low_idx > self.idx_start and np.max(self.highs_arr[self.idx_start : low_idx]) > high_at_start:
            #   如果在此期间的任何高点的价格高于初始点的高点价格，说明下跌趋势发生了变化（可能出现反转），此时返回 None, None
            return None, None
        #
        if min_candles > 0 and (low_idx - self.idx_start + 1) < min_candles:
            #   min_candles == 0 表示不限制
            return None, None

        #   找到合适的：最低点和最低点的索引
        return low, low_idx
