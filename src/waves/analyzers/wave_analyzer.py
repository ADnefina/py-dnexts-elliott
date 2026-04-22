from abc import ABC
from typing import Optional

import numpy as np
import pandas as pd

from dnextsutils.enums import DNextsEnumWaveCategory
from models.job_payload import JobPayload
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveType
from waves.core import find_peak, find_valley


class WaveAnalyzer(ABC):
    def __init__(
        self,
        job_payload: JobPayload,
        df: pd.DataFrame,
        wave_category: DNextsEnumWaveCategory,
    ):
        if not isinstance(job_payload, JobPayload):
            raise ValueError(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid job_payload")
        err = job_payload.validate()
        if err is not None:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid job_payload, err={ err }"
            )

        if not isinstance(df, pd.DataFrame) or "low" not in df.columns or "high" not in df.columns:
            raise ValueError(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid df")

        #
        self.job_payload = job_payload.derive(wave_category=wave_category)
        self.df = df

        #
        #   self.df["low"]
        #   - type(Series)  # <class 'pandas.core.series.Series'>
        #   - Pandas 的 Series 对象
        #   1，取出 "low" 列
        #
        #   list(self.df["low"])
        #   - type(list)    # <class 'list'>
        #   - Python 的列表
        #   2，转换成 Python 列表
        #
        #   np.array(list(self.df["low"]))
        #   - type(NumPy)   # <class 'numpy.ndarray'>
        #   - NumPy 数组，也就是 numpy.ndarray 类型
        #   3，再转换成 NumPy 数组
        #
        #   Ohlc
        #   推荐：self.opens = self.df["open"].to_numpy()，实际测试中，to_numpy() 会快 30% 到 70%。
        # self.opens = np.array(list(self.df["open"]))
        # self.highs = np.array(list(self.df["high"]))
        # self.lows = np.array(list(self.df["low"]))
        # self.closes = np.array(list(self.df["close"]))
        # self.timestamps = np.array(list(self.df["timestamp"]))
        #
        self.opens = self.df["open"].to_numpy()
        self.highs = self.df["high"].to_numpy()
        self.lows = self.df["low"].to_numpy()
        self.closes = self.df["close"].to_numpy()
        self.timestamps = self.df["timestamp"].to_numpy()

        #
        self.size = len(self.highs)

        #   寻找整个波浪的起点
        #   根据 market_trend 和 wave_category，获得艾略特波浪组开始的索引值
        self.idx_start: int = self.__get_start_index()

        #   获取用户指定的 pivot_timestamps
        self.pivot_timestamps = self.job_payload.get_pivot_timestamps()

    def __get_start_index(self) -> Optional[int]:
        """
        根据 market_trend 和 wave_category，获得艾略特波浪组起点（开始的索引值）
        """
        #
        #   驱动浪
        #
        if self.job_payload.wave_type in [
            #   驱动浪
            DNextsEnumWaveType.IMPULSE,  #   标准推动浪
            DNextsEnumWaveType.DIAGONAL_LEADING,  #   引导楔形
            DNextsEnumWaveType.DIAGONAL_ENDING,  #   终结楔形
            #   调整浪
            DNextsEnumWaveType.ZIGZAG,  #   锯齿
            DNextsEnumWaveType.ZIGZAG_DOUBLE,  #   双锯齿
            DNextsEnumWaveType.ZIGZAG_TRIPLE,  #   三锯齿
        ]:
            if DNextsEnumMarketTrend.UPTREND == self.job_payload.market_trend:
                #   牛市整体向上
                #   起点为浪1的最低价
                return self.get_lowest_price_index()
            else:
                #   熊市整体向下
                #   起点为浪1的最高价
                return self.get_highest_price_index()

        elif self.job_payload.wave_type in [
            DNextsEnumWaveType.TRIANGLE_CONTRACTING,
            DNextsEnumWaveType.TRIANGLE_EXPANDING,
            DNextsEnumWaveType.FLAT,
            DNextsEnumWaveType.SIDEWAYS_DOUBLE,
            DNextsEnumWaveType.SIDEWAYS_TRIPLE,
        ]:
            #   牛市、熊市均横向整理，无法通过极值确定起点
            #   起点为第一个浪的起点，即索引为 0 的点
            return 0

        #
        raise ValueError(
            f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to find the start_index by wave_type={self.job_payload.wave_type}"
        )

    def get_lowest_price_index(self) -> int:
        """
        查找最小价格所在的元素的 index
        """
        try:
            return int(np.argmin(self.df["low"]))
        except ValueError:
            return -1

    def get_highest_price_index(self) -> int:
        """
        查找最高价格所在的元素的 index
        """
        try:
            return int(np.argmax(self.df["high"]))
        except ValueError:
            return -1

    def find_first_peak_index(self) -> int:
        """
        从 0 索引开始，找第一个局部峰值的 index
        """
        #   这里是为了找到 start_index 所以故意 min_candles=1
        __high, high_idx = find_peak(lows_arr=self.lows, highs_arr=self.highs, idx_start=0)
        return int(high_idx)

    def find_first_valley_index(self) -> int:
        """
        从 0 索引开始，找第一个局部地点的 index
        """
        #   这里是为了找到 start_index 所以故意 min_candles=1
        __low, low_idx = find_valley(lows_arr=self.lows, highs_arr=self.highs, idx_start=0)
        return int(low_idx)
