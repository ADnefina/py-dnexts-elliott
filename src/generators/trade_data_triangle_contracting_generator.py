import random
from typing import List, Optional
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

from models.elliott_wave import ElliottWave
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_timeframe import TIMEFRAME_SECOND_MAP, EnumTimeframe
from models.job_payload import JobPayload
from options.wave_option_generator5 import WaveOptionGenerator5
from utils.price_util import PriceUtil
from waves.analyzers.wave_analyzer_corrective5 import WaveAnalyzerCorrective5


class TradeDataTriangleContractingGenerator:
    """
    三角形（Triangle）是一种常见的五浪结构，标记为 A-B-C-D-E，方向通常与主趋势相反，属于调整性质的波浪形态。三角形结构运行在两条通道线之间，这两条通道线分别连接浪A 与浪C，以及浪B 与浪D。
    根据通道线的走势，三角形可分为收敛三角形和扩张三角形：
    若通道线逐渐靠拢，则为收敛三角形（CT）；若通道线逐渐张开，则为扩张三角形（ET）。
    """

    # @staticmethod
    # def generate_valid_elliott_waves(
    #     job_payload: JobPayload,
    #     start_price=20000,
    #     start_time=datetime(2022, 1, 1),
    #     max_candle=40,
    #     timeframe=EnumTimeframe.ONE_WEEK.value,
    # ) -> Optional[List[ElliottWave]]:
    #     """
    #     模拟生成 ElliottWave
    #     """

    #     #   生成模拟数据
    #     df: pd.DataFrame = TradeDataTriangleContractingGenerator.generate_valid_wave_df(
    #         start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
    #     )

    #     #   generates WaveOption up to [15, 15, 15]
    #     wave_option_gen = WaveOptionGenerator5(up_to=15)
    #     job_payload = job_payload.derive(
    #         timeframe=EnumTimeframe.ONE_WEEK,
    #         wave_type=EnumWaveType.TRIANGLE_CONTRACTING,
    #     )
    #     wa = WaveAnalyzerCorrective5(df=df, job_payload=job_payload)

    #     #
    #     #   will run up to 579,195 combinations.
    #     #   loop over all combinations of wave options [i,j,k,l,m] for impulsive waves sorted from small, e.g.  [0,1,...] to
    #     #   large e.g. [3,2, ...]
    #     #
    #     unique_set = set()  #   这个 set 主要是用于除重
    #     for wave_option in wave_option_gen.sorted_options:
    #         #
    #         #   option : WaveOption = [0, 0, 0, 0, 0]
    #         #   to find A-B-C-D-E waves
    #         #
    #         elliott_wave = wa.find_corrective5_wave(wave_option_values=wave_option.values)
    #         if not elliott_wave:
    #             continue

    #         if elliott_wave not in unique_set:
    #             unique_set.add(elliott_wave)

    #     if len(unique_set) > 0:
    #         return list(unique_set)
    #     else:
    #         return None

    @staticmethod
    def generate_valid_elliott_waves_by_market_trend(job_payload: JobPayload) -> Optional[List[ElliottWave]]:
        if EnumMarketTrend.UPTREND == job_payload.market_trend:
            df = TradeDataTriangleContractingGenerator.generate_uptrend_wave()
        else:
            df = TradeDataTriangleContractingGenerator.generate_downtrend_wave()

        #   generates WaveOption up to [15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=9)
        wa = WaveAnalyzerCorrective5(df=df, job_payload=job_payload)

        #
        #   will run up to 579,195 combinations.
        #   loop over all combinations of wave options [i,j,k,l,m] for impulsive waves sorted from small, e.g.  [0,1,...] to
        #   large e.g. [3,2, ...]
        #
        unique_set = set()  #   这个 set 主要是用于除重
        for wave_option in wave_option_gen.sorted_options:
            #
            #   option : WaveOption = [0, 0, 0, 0, 0]
            #   to find A-B-C-D-E waves
            #
            elliott_wave = wa.find_corrective5_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            if elliott_wave not in unique_set:
                unique_set.add(elliott_wave)

        if len(unique_set) > 0:
            return list(unique_set)
        else:
            return None

    #   📈 牛市中的收敛三角形
    @staticmethod
    def generate_downtrend_wave():

        data = """| timestamp     |     open |     high |      low |    close |   volume |
| ------------- | -------: | -------: | -------: | -------: | -------: |
| 1744502400000 | 67200.00 | 69150.99 | 65846.57 | 67200.00 | 12434.51 |
| 1745107200000 | 67200.00 | 69100.69 | 60498.94 | 62432.00 | 47694.87 |
| 1745712000000 | 62432.00 | 64069.64 | 56703.30 | 57664.00 | 59022.65 |
| 1746316800000 | 57664.00 | 58808.38 | 51990.51 | 52896.00 | 58156.29 |
| 1746921600000 | 52896.00 | 53754.63 | 51500.23 | 52896.00 | 45911.68 |
| 1747526400000 | 52896.00 | 57656.99 | 52172.22 | 56960.00 | 17742.43 |
| 1748131200000 | 56960.00 | 61611.23 | 56010.17 | 61024.00 | 67014.78 |
| 1748736000000 | 61024.00 | 65707.33 | 60042.36 | 65088.00 | 40303.97 |
| 1749340800000 | 65088.00 | 65845.68 | 64617.66 | 65088.00 | 47837.01 |
| 1749945600000 | 65088.00 | 65667.45 | 61609.53 | 62352.00 | 50406.49 |
| 1750550400000 | 62352.00 | 63061.08 | 58979.38 | 59616.00 | 25731.33 |
| 1751155200000 | 59616.00 | 60598.63 | 55000.61 | 56880.00 | 40611.90 |
| 1751760000000 | 56880.00 | 57187.23 | 56377.56 | 56880.00 | 12004.32 |
| 1752364800000 | 56880.00 | 58778.07 | 56401.04 | 58428.00 | 34598.04 |
| 1752969600000 | 58428.00 | 60284.80 | 57914.39 | 59976.00 | 22577.69 |
| 1753574400000 | 59976.00 | 62015.97 | 59639.48 | 61524.00 | 68521.59 |
| 1754179200000 | 61524.00 | 63932.69 | 60894.76 | 63072.00 | 19900.55 |
| 1754784000000 | 63072.00 | 63258.42 | 62932.53 | 63072.00 | 26704.93 |
| 1755388800000 | 63072.00 | 63358.90 | 62061.07 | 62232.00 | 20177.86 |
| 1755993600000 | 62232.00 | 62559.31 | 61218.33 | 61392.00 | 60817.95 |
| 1756598400000 | 61392.00 | 61549.96 | 60325.13 | 60552.00 | 33749.68 |
| 1757203200000 | 60552.00 | 60778.38 | 59387.18 | 59712.00 | 41260.98 |"""
        return PriceUtil.read_tsohlcv(data=data)

    #   📉 熊市中的收敛三角形
    @staticmethod
    def generate_uptrend_wave():

        data = """| timestamp  | open     | high     | low      | close    | volume |
        | ---------- | -------- | -------- | -------- | -------- | ------ |
        | 1690000000 | 30000.00 | 30500.00 | 29800.00 | 30400.00 | 1000   |  -- 第一浪起点
        | 1690600000 | 30400.00 | 31000.00 | 30200.00 | 30800.00 | 1100   |
        | 1691200000 | 30800.00 | 31200.00 | 30600.00 | 31000.00 | 1200   |
        | 1691800000 | 31000.00 | 31100.00 | 30400.00 | 30600.00 | 1300   |  -- 第二浪下跌开始
        | 1692400000 | 30600.00 | 30800.00 | 30000.00 | 30200.00 | 1250   |
        | 1693000000 | 30200.00 | 30700.00 | 30100.00 | 30500.00 | 1350   |
        | 1693600000 | 30500.00 | 31500.00 | 30300.00 | 31200.00 | 1450   |  -- 第三浪上涨
        | 1694200000 | 31200.00 | 31800.00 | 31000.00 | 31600.00 | 1500   |
        | 1694800000 | 31600.00 | 31900.00 | 31100.00 | 31300.00 | 1550   |
        | 1695400000 | 31300.00 | 31400.00 | 30800.00 | 31000.00 | 1600   |  -- 第四浪下跌
        | 1696000000 | 31000.00 | 31200.00 | 30600.00 | 30800.00 | 1580   |
        | 1696600000 | 30800.00 | 31100.00 | 30700.00 | 31000.00 | 1620   |
        | 1697200000 | 31000.00 | 31500.00 | 30900.00 | 31400.00 | 1700   |  -- 第五浪上涨
        | 1697800000 | 31400.00 | 31700.00 | 31200.00 | 31600.00 | 1750   |
        | 1698400000 | 31600.00 | 31750.00 | 31300.00 | 31500.00 | 1780   |
        | 1699000000 | 31500.00 | 31600.00 | 31200.00 | 31300.00 | 1800   |  -- 收缩继续
        | 1699600000 | 31300.00 | 31500.00 | 31150.00 | 31400.00 | 1850   |
        | 1700200000 | 31400.00 | 31600.00 | 31300.00 | 31500.00 | 1900   |
        | 1700800000 | 31500.00 | 31600.00 | 31400.00 | 31550.00 | 1920   |
        | 1701400000 | 31550.00 | 31700.00 | 31500.00 | 31600.00 | 1950   |"""
        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe="1d", max_retries=20
    ) -> pd.DataFrame:

        def gross_price_movement(wave_df):
            return max(wave_df.iloc[0]["high"], wave_df.iloc[-1]["high"]) - min(wave_df.iloc[0]["low"], wave_df.iloc[-1]["low"])

        def create_wave(last_close, direction, wave_len, amplitude, current_time, seconds_per_candle):
            prices = np.linspace(last_close, last_close + direction * amplitude, wave_len)
            candles = []
            for price in prices:
                open_p = price + random.uniform(-10, 10)
                close_p = price + random.uniform(-10, 10)
                high_p = max(open_p, close_p) + random.uniform(2, 10)
                low_p = min(open_p, close_p) - random.uniform(2, 10)
                candles.append(
                    {
                        "timestamp": int(current_time.timestamp() * 1000),
                        "open": round(open_p, 2),
                        "high": round(high_p, 2),
                        "low": round(low_p, 2),
                        "close": round(close_p, 2),
                    }
                )
                current_time += timedelta(seconds=seconds_per_candle)
            return pd.DataFrame(candles), candles[-1]["close"], current_time

        for attempt in range(max_retries):
            try:
                tf_enum = EnumTimeframe(timeframe)
                seconds_per_candle = TIMEFRAME_SECOND_MAP[tf_enum]
                wave_lengths = [max_candle // 5 + random.randint(-1, 1) for _ in range(5)]
                wave_dfs = []
                movement_values = []
                direction = -1
                current_time = start_time
                last_close = start_price
                contraction_ratios = [1 - i * 0.15 for i in range(5)]

                wave_range_map = {}
                for i in range(5):
                    amplitude = start_price * 0.05 * contraction_ratios[i]
                    df, last_close, current_time = create_wave(
                        last_close, direction, wave_lengths[i], amplitude, current_time, seconds_per_candle
                    )
                    wave_dfs.append(df)
                    movement_values.append(gross_price_movement(df))
                    direction *= -1

                    if i == 0:
                        wave_range_map["a_low"] = df["low"].min()
                        wave_range_map["a_high"] = df["high"].max()
                    if i == 3:
                        wave_range_map["d_last_high"] = df.iloc[-1]["high"]
                        wave_range_map["d_gross"] = gross_price_movement(df)
                    if i == 4:
                        wave_range_map["e_low"] = df["low"].min()
                        wave_range_map["e_high"] = df["high"].max()
                        wave_range_map["e_last_close"] = df.iloc[-1]["close"]

                # ---------- 约束验证开始 ----------
                retrace_25 = wave_range_map["d_last_high"] - wave_range_map["d_gross"] * 0.25

                cond1 = wave_range_map["a_low"] < wave_range_map["e_last_close"] < wave_range_map["a_high"]
                cond2 = wave_range_map["a_low"] < retrace_25 < wave_range_map["a_high"]
                cond3 = wave_range_map["e_low"] < retrace_25 < wave_range_map["e_high"]
                cond4 = np.argmax(movement_values) in [0, 1]

                if cond1 and cond2 and cond3 and cond4:
                    return pd.concat(wave_dfs, ignore_index=True)

            except Exception:
                continue

        raise ValueError("Failed to generate valid triangle pattern after retries.")
