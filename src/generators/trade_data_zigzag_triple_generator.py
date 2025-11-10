import random
from typing import List, Optional
from datetime import datetime, timedelta
import pandas as pd

from enums.enum_market_trend import EnumMarketTrend
from models.elliott_wave import ElliottWave
from enums.enum_timeframe import EnumTimeframe
from models.job_payload import JobPayload
from options.wave_option_generator5 import WaveOptionGenerator5
from utils.price_util import PriceUtil
from waves.analyzers.wave_analyzer_corrective5 import WaveAnalyzerCorrective5


class TradeDataZigzagTripleGenerator:
    """
    双锯齿（Double Zigzag, 简称 DZ）和三锯齿（Triple Zigzag, 简称 TZ）与标准锯齿（Zigzag）结构类似，
    通常是由两个或三个锯齿结构通过一个称为 x浪 的连接浪组合而成，属于修正性质的波浪形态。

    双锯齿在市场中较为少见，三锯齿则极为罕见。
    锯齿、双锯齿与三锯齿统称为锯齿类别结构（Zigzag family patterns），也被称为“锐型结构”（Sharp patterns），因其走势通常快速而陡峭。
    双锯齿的标记方式为 w-x-y，三锯齿的标记方式为 w-x-y-xx-z。这些结构均包含在下方的规则与指引中。
    """

    @staticmethod
    def generate_valid_elliott_waves(
        job_payload: JobPayload,
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        max_candle=40,
        timeframe=EnumTimeframe.one_week.value,
    ) -> Optional[List[ElliottWave]]:
        """
        模拟生成 ElliottWave
        """
        if EnumMarketTrend.UPTREND == job_payload.market_trend:
            df = TradeDataZigzagTripleGenerator.generate_downtrend_wave()
        else:
            df = TradeDataZigzagTripleGenerator.generate_downtrend_wave()

        # #   生成模拟数据
        # df: pd.DataFrame = TradeDataZigzagTripleGenerator.generate_valid_wave_df(
        #     start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        # )
        # markdown = PriceUtil.dataframe_to_markdown(df=df)
        # print(markdown)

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
            #   to find W-X-Y-XX-Z wave patterns
            #
            elliott_wave = wa.find_corrective5_wave(wave_option_values=wave_option.values, wxyxxz_wave=True)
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
| 1640995200000 | 20000.00 | 20025.98 | 19842.45 | 19902.22 | 0.00 |
| 1641600000000 | 19902.22 | 19974.90 | 19729.14 | 19782.97 | 0.00 |
| 1642204800000 | 19782.97 | 19804.27 | 19619.55 | 19689.02 | 0.00 |
| 1642809600000 | 19689.02 | 19762.28 | 19505.66 | 19555.94 | 0.00 |
| 1643414400000 | 19555.94 | 19605.79 | 19433.13 | 19479.81 | 0.00 |
| 1644019200000 | 19479.81 | 19536.73 | 19347.20 | 19420.76 | 0.00 |
| 1644624000000 | 19420.76 | 19535.80 | 19375.60 | 19487.42 | 0.00 |
| 1645228800000 | 19487.42 | 19635.09 | 19451.88 | 19600.74 | 0.00 |
| 1645833600000 | 19600.74 | 19810.75 | 19547.72 | 19783.36 | 0.00 |
| 1646438400000 | 19783.36 | 19817.48 | 19575.47 | 19650.91 | 0.00 |
| 1647043200000 | 19650.91 | 19684.78 | 19418.37 | 19471.43 | 0.00 |
| 1647648000000 | 19471.43 | 19501.30 | 19328.24 | 19405.71 | 0.00 |
| 1648252800000 | 19405.71 | 19453.43 | 19148.50 | 19217.00 | 0.00 |
| 1648857600000 | 19217.00 | 19273.40 | 19073.30 | 19107.45 | 0.00 |
| 1649462400000 | 19107.45 | 19144.03 | 18910.17 | 18985.30 | 0.00 |
| 1650067200000 | 18985.30 | 19134.15 | 18932.75 | 19067.42 | 0.00 |
| 1650672000000 | 19067.42 | 19151.65 | 19024.56 | 19112.07 | 0.00 |
| 1651276800000 | 19112.07 | 19348.38 | 19049.47 | 19279.78 | 0.00 |
| 1651881600000 | 19279.78 | 19332.06 | 19015.35 | 19092.00 | 0.00 |
| 1652486400000 | 19092.00 | 19124.23 | 18860.77 | 18919.52 | 0.00 |
| 1653091200000 | 18919.52 | 18972.46 | 18728.11 | 18751.89 | 0.00 |
| 1653696000000 | 18751.89 | 18822.21 | 18661.86 | 18684.76 | 0.00 |
| 1654300800000 | 18684.76 | 18757.59 | 18609.54 | 18640.33 | 0.00 |
| 1654905600000 | 18640.33 | 18697.35 | 18455.58 | 18511.01 | 0.00 |
| 1655510400000 | 18511.01 | 18541.82 | 18386.34 | 18457.91 | 0.00 |
| 1656115200000 | 18457.91 | 18508.35 | 18243.48 | 18275.93 | 0.00 |"""
        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe=EnumTimeframe.one_week
    ) -> pd.DataFrame:

        # 初步分配：W X Y XX Z 比例为 6:3:6:3:8（和为 26）
        proportion = [6, 3, 6, 3, 8]
        total_unit = sum(proportion)

        # 以 max_candle 为上限分配
        if max_candle < total_unit:
            raise ValueError("max_candle 太小，无法分配成结构")

        # timeframe 对应的时间步长
        def get_time_delta(timeframe: EnumTimeframe):
            return {
                "1m": timedelta(minutes=1),
                "5m": timedelta(minutes=5),
                "15m": timedelta(minutes=15),
                "1h": timedelta(hours=1),
                "4h": timedelta(hours=4),
                "1d": timedelta(days=1),
                "1w": timedelta(weeks=1),
            }[timeframe]

        # 计算 gross price movement
        def calculate_gross_price_movement(df: pd.DataFrame) -> float:
            return max(df["high"].iloc[0], df["high"].iloc[-1]) - min(df["low"].iloc[0], df["low"].iloc[-1])

        # 生成 zigzag 单元（简化）
        def generate_zigzag_wave(start_price, candle_count, timeframe, direction, start_time):
            time_delta = get_time_delta(timeframe)
            t = start_time
            current_price = start_price
            candles = []

            for _ in range(candle_count):
                base_volatility = random.uniform(0.002, 0.01)
                delta = current_price * base_volatility

                if direction == "up":
                    close_price = current_price + delta
                else:
                    close_price = current_price - delta

                high = max(current_price, close_price) + random.uniform(0.001, 0.004) * current_price
                low = min(current_price, close_price) - random.uniform(0.001, 0.004) * current_price

                candles.append(
                    {
                        "timestamp": t,
                        "open": round(current_price, 2),
                        "high": round(high, 2),
                        "low": round(low, 2),
                        "close": round(close_price, 2),
                    }
                )

                current_price = close_price
                t += time_delta

            df = pd.DataFrame(candles)
            return df, current_price, t

        base_unit = max_candle // total_unit
        wave_lengths = [max(3, base_unit * p) for p in proportion]

        # 调整误差
        while sum(wave_lengths) > max_candle:
            wave_lengths[-1] -= 1

        directions = ["down", "up", "down", "up", "down"]
        wave_labels = ["W", "X", "Y", "XX", "Z"]

        all_waves = []
        current_price = start_price
        current_time = start_time
        segment_prices = {}

        for i in range(5):
            wave_df, current_price, current_time = generate_zigzag_wave(
                start_price=current_price,
                candle_count=wave_lengths[i],
                timeframe=timeframe,
                direction=directions[i],
                start_time=current_time,
            )
            all_waves.append(wave_df)
            segment_prices[wave_labels[i]] = wave_df

        # 关键校验：XX 至少回撤 Y 的 20%
        wave_y = segment_prices["Y"]
        wave_xx = segment_prices["XX"]
        y_gross = calculate_gross_price_movement(wave_y)
        xx_gross = calculate_gross_price_movement(wave_xx)

        if xx_gross < 0.2 * y_gross:
            # 如果不够，强制添加更剧烈的回撤（以 0.3 波动重建）
            corrected_xx, current_price, current_time = generate_zigzag_wave(
                start_price=segment_prices["Y"].iloc[-1]["close"],
                candle_count=wave_lengths[3],
                timeframe=timeframe,
                direction="up",
                start_time=segment_prices["Y"].iloc[-1]["timestamp"] + get_time_delta(timeframe),
            )
            if calculate_gross_price_movement(corrected_xx) >= 0.2 * y_gross:
                all_waves[3] = corrected_xx

        df = pd.concat(all_waves, ignore_index=True)
        return df
