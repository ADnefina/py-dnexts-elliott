from typing import List

import numpy as np
from waves.mono_wave import MonoWave
from waves.mono_wave_down import MonoWaveDown
from waves.mono_wave_up import MonoWaveUp


class MonoWaveGenerator:

    @classmethod
    def generate_valid_mono_waves(cls, count: int = 3, num_candles: int = 10) -> List["MonoWave"]:
        waves = []
        for i in range(count):
            opens, highs, lows, closes, timestamps = cls.generate_random_ohlc(num_candles)
            if 0 == i % 2:
                wave = MonoWaveUp(opens=opens, highs=highs, lows=lows, closes=closes, timestamps=timestamps, idx_start=0)
            else:
                wave = MonoWaveDown(opens=opens, highs=highs, lows=lows, closes=closes, timestamps=timestamps, idx_start=0)

            # 设置高低点索引和价格
            wave.label = str(i + 1)
            wave.high_idx = int(np.argmax(highs))
            wave.low_idx = int(np.argmin(lows))
            wave.high = highs[wave.high_idx]
            wave.low = lows[wave.low_idx]
            wave.idx_end = num_candles - 1
            wave.timestamp_start = timestamps[0]
            wave.timestamp_end = timestamps[-1]

            waves.append(wave)
        return waves

    #
    # 用随机数据生成随机的 MonoWave 类的实例
    #
    @classmethod
    def generate_random_ohlc(cls, num_candles: int, start_price: float = 100.0, volatility: float = 1.0):
        """生成随机 OHLC 数据"""
        opens = [start_price]
        highs = []
        lows = []
        closes = []

        for i in range(num_candles):
            # 随机涨跌
            change = np.random.uniform(-volatility, volatility)
            open_price = opens[-1] if i > 0 else start_price
            close_price = max(open_price + change, 0.01)  # 保证价格 > 0
            high_price = max(open_price, close_price) + np.random.uniform(0, volatility / 2)
            low_price = min(open_price, close_price) - np.random.uniform(0, volatility / 2)
            low_price = max(low_price, 0.01)

            opens.append(close_price)
            highs.append(high_price)
            lows.append(low_price)
            closes.append(close_price)

        timestamps = np.arange(1, num_candles + 1)
        return np.array(opens[:-1]), np.array(highs), np.array(lows), np.array(closes), timestamps
