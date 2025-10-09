from typing import List, Optional
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

from enums.enum_market_trend import EnumMarketTrend
from models.elliott_wave import ElliottWave
from enums.enum_timeframe import TIMEFRAME_SECOND_MAP, EnumTimeframe
from models.job_payload import JobPayload
from options.wave_option_generator3 import WaveOptionGenerator3
from utils.price_util import PriceUtil
from waves.analyzers.wave_analyzer_corrective3 import WaveAnalyzerCorrective3


class TradeDataZigzagGenerator:
    """
    锯齿（ZigZag）是一种三浪结构，标记为 A-B-C，通常与大级别趋势方向相反。它是艾略特波浪理论中最常见的三浪形态，具有调整性质。

    """

    @staticmethod
    def generate_valid_elliott_waves(
        job_payload: JobPayload,
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        max_candle=40,
        timeframe=EnumTimeframe.ONE_WEEK.value,
    ) -> Optional[List[ElliottWave]]:
        """
        模拟生成 ElliottWave
        """
        if EnumMarketTrend.UPTREND == job_payload.market_trend:
            df = TradeDataZigzagGenerator.generate_downtrend_wave()
        else:
            df = TradeDataZigzagGenerator.generate_downtrend_wave()

        # #   生成模拟数据
        # df: pd.DataFrame = TradeDataZigzagGenerator.generate_valid_wave_df(
        #     start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        # )
        # markdown = PriceUtil.dataframe_to_markdown(df=df)
        # print(markdown)

        #   生成五段结构推动波（Impulse）12345 的参数组合
        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator3(up_to=9)
        wa = WaveAnalyzerCorrective3(df=df, job_payload=job_payload)

        #
        #   will run up to 579,195 combinations.
        #   loop over all combinations of wave options [i,j,k,l,m] for impulsive waves sorted from small, e.g.  [0,1,...] to
        #   large e.g. [3,2, ...]
        #
        unique_set = set()  #   这个 set 主要是用于除重
        for wave_option in wave_option_gen.sorted_options:
            #
            #   option : WaveOption = [0, 0, 0, 0, 0]
            #   to find 1,2,3,4,5 waves
            #
            elliott_wave = wa.find_corrective3_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            if elliott_wave not in unique_set:
                unique_set.add(elliott_wave)

        if len(unique_set) > 0:
            return list(unique_set)
        else:
            return None

    @staticmethod
    def generate_downtrend_wave():
        data = """| timestamp | open | high | low | close | volume |
| -------: | -------: | -------: | -------: | -------: | -------: |
| 1640966400000 | 20000.00 | 20190.14 | 19373.47 | 19549.82 | 0.00 |
| 1641571200000 | 19549.82 | 19580.32 | 18858.37 | 19197.39 | 0.00 |
| 1642176000000 | 19197.39 | 19363.68 | 18439.00 | 18643.77 | 0.00 |
| 1642780800000 | 18643.77 | 18647.61 | 18248.46 | 18348.48 | 0.00 |
| 1643385600000 | 18348.48 | 18387.44 | 17790.82 | 18103.51 | 0.00 |
| 1643990400000 | 18103.51 | 18158.59 | 17413.02 | 17626.81 | 0.00 |
| 1644595200000 | 17626.81 | 17678.14 | 17063.60 | 17250.28 | 0.00 |
| 1645200000000 | 17250.28 | 17300.68 | 16537.50 | 16780.90 | 0.00 |
| 1645804800000 | 16780.90 | 16912.66 | 16151.14 | 16430.54 | 0.00 |
| 1646409600000 | 16430.54 | 16527.88 | 15795.70 | 16106.61 | 0.00 |
| 1647014400000 | 16106.61 | 16134.07 | 15518.17 | 15819.12 | 0.00 |
| 1647619200000 | 15819.12 | 15971.87 | 15521.57 | 15644.75 | 0.00 |
| 1648224000000 | 15644.75 | 15660.03 | 15122.04 | 15270.72 | 0.00 |
| 1648828800000 | 15270.72 | 15644.14 | 15193.63 | 15625.07 | 0.00 |
| 1649433600000 | 15625.07 | 15941.09 | 15509.26 | 15797.44 | 0.00 |
| 1650038400000 | 15797.44 | 16320.12 | 15721.63 | 16269.40 | 0.00 |
| 1650643200000 | 16269.40 | 16729.81 | 16264.46 | 16698.94 | 0.00 |
| 1651248000000 | 16698.94 | 17416.35 | 16681.37 | 17254.24 | 0.00 |
| 1651852800000 | 17254.24 | 17899.78 | 17096.97 | 17736.28 | 0.00 |
| 1652457600000 | 17736.28 | 18026.07 | 17616.61 | 18017.92 | 0.00 |
| 1653062400000 | 18017.92 | 18458.14 | 17987.06 | 18408.19 | 0.00 |
| 1653667200000 | 18408.19 | 18842.08 | 18324.01 | 18789.29 | 0.00 |
| 1654272000000 | 18789.29 | 19209.49 | 18615.40 | 19056.62 | 0.00 |
| 1654876800000 | 19056.62 | 19964.38 | 18903.92 | 19811.39 | 0.00 |
| 1655481600000 | 19811.39 | 20062.28 | 19753.31 | 19900.00 | 0.00 |
| 1656086400000 | 19900.00 | 20053.48 | 19715.73 | 19900.00 | 0.00 |
| 1656691200000 | 19900.00 | 19923.06 | 18957.98 | 19119.00 | 0.00 |
| 1657296000000 | 19119.00 | 19182.27 | 17994.37 | 18520.56 | 0.00 |
| 1657900800000 | 18520.56 | 18580.78 | 17558.38 | 17767.32 | 0.00 |
| 1658505600000 | 17767.32 | 17924.95 | 16905.49 | 17218.78 | 0.00 |
| 1659110400000 | 17218.78 | 17341.59 | 16239.33 | 16419.62 | 0.00 |
| 1659715200000 | 16419.62 | 16546.21 | 15594.84 | 15875.12 | 0.00 |
| 1660320000000 | 15875.12 | 15942.99 | 14880.15 | 15330.32 | 0.00 |
| 1660924800000 | 15330.32 | 15335.13 | 14407.52 | 14613.42 | 0.00 |
| 1661529600000 | 14613.42 | 14687.74 | 13918.06 | 14020.56 | 0.00 |
| 1662134400000 | 14020.56 | 14078.10 | 13275.23 | 13424.39 | 0.00 |
| 1662739200000 | 13424.39 | 13434.73 | 12553.01 | 12845.32 | 0.00 |
| 1663344000000 | 12845.32 | 12964.74 | 12145.02 | 12265.18 | 0.00 |
| 1663948800000 | 12265.18 | 12372.07 | 11767.23 | 11884.99 | 0.00 |
| 1664553600000 | 11884.99 | 11991.07 | 11169.68 | 11357.26 | 0.00 |"""
        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe="1d"
    ) -> pd.DataFrame:
        np.random.seed(42)

        step = TIMEFRAME_SECOND_MAP[timeframe]
        total_candles = max(max_candle, 30)

        timestamps = [int((start_time + timedelta(seconds=i * step)).timestamp() * 1000) for i in range(total_candles)]

        prices = []
        price = start_price

        wave_len = total_candles // 3

        # Wave A: 明确下跌（调整开始）
        for _ in range(wave_len):
            open_price = price
            close_price = open_price * np.random.uniform(0.97, 0.99)
            high_price = max(open_price, close_price) * np.random.uniform(1.00, 1.01)
            low_price = min(open_price, close_price) * np.random.uniform(0.98, 0.995)
            prices.append((open_price, high_price, low_price, close_price))
            price = close_price

        # wave_a_end = price

        # Wave B: 反弹但不超过Wave A起点
        for _ in range(wave_len):
            open_price = price
            tentative_close = open_price * np.random.uniform(1.01, 1.04)
            close_price = min(tentative_close, start_price * 0.995)
            high_price = max(open_price, close_price) * np.random.uniform(1.00, 1.01)
            low_price = min(open_price, close_price) * np.random.uniform(0.99, 1.00)
            prices.append((open_price, high_price, low_price, close_price))
            price = close_price

        # wave_b_end = price

        # Wave C: 明显再度下跌，且通常超过 Wave A
        for _ in range(total_candles - 2 * wave_len):
            open_price = price
            close_price = open_price * np.random.uniform(0.95, 0.98)
            high_price = max(open_price, close_price) * np.random.uniform(1.00, 1.01)
            low_price = min(open_price, close_price) * np.random.uniform(0.97, 0.995)
            prices.append((open_price, high_price, low_price, close_price))
            price = close_price

        # wave_c_end = price

        # 组装 DataFrame
        df = pd.DataFrame(
            [
                {
                    "timestamp": timestamps[i],
                    "open": prices[i][0],
                    "high": prices[i][1],
                    "low": prices[i][2],
                    "close": prices[i][3],
                }
                for i in range(len(prices))
            ]
        )
        return df
