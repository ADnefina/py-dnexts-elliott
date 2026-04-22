import random
from typing import List
from datetime import datetime, timedelta
import pandas as pd

from dnextsutils.enums import DNextsEnumMarketTrend
from models.elliott_wave import ElliottWave
from dnextsutils.enums import DNEXTS_TIMEFRAME_SECOND_MAP, DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from options.wave_option_generator3 import WaveOptionGenerator3
from utils.price_util import PriceUtil
from utils.structure_util import StructureUtil
from rules.conditions.sideways_double_rule import SidewaysDoubleRule
from tests.fixtures.generators.generator_validation import filter_valid_waves
from waves.analyzers.wave_analyzer_corrective3 import WaveAnalyzerCorrective3


# ✅ 模拟单个波段（上涨或下跌）蜡烛图数据
def generate_wave_segment(start_price, end_price, num_candles, tf_seconds, start_time):
    data = []
    price_step = (end_price - start_price) / num_candles
    timestamp = start_time

    for i in range(num_candles):
        base = start_price + price_step * i
        candle_range = abs(price_step) * 0.1
        open_price = base + random.uniform(-0.2, 0.2) * candle_range
        close_price = base + price_step + random.uniform(-0.2, 0.2) * candle_range
        high_price = max(open_price, close_price) + random.uniform(0, 0.05) * abs(price_step)
        low_price = min(open_price, close_price) - random.uniform(0, 0.05) * abs(price_step)

        data.append(
            {
                "timestamp": timestamp,
                "open": round(open_price, 2),
                "high": round(high_price, 2),
                "low": round(low_price, 2),
                "close": round(close_price, 2),
            }
        )
        timestamp += timedelta(seconds=tf_seconds)
    return data


# ✅ 计算 gross price movement
def compute_gross_price_movement(segment):
    first = segment[0]
    last = segment[-1]
    return abs(max(first["high"], last["high"]) - min(first["low"], last["low"]))


# ✅ 计算 price distance
def compute_length(segment):
    first = segment[0]
    last = segment[-1]
    return abs(last["close"] - first["close"])


class TradeDataSidewaysDoubleGenerator:
    """
    双重横向结构（Double Sideways，简称 D3）与三重横向结构（Triple Sideways，简称 T3）与平台形（Flat）类似，
    通常由两个或三个调整结构通过一个称为 x浪 的连接浪组合而成，整体属于修正性质的波浪形态。
    双重结构在市场中并不常见，三重结构则更为罕见。双重结构的标记方式为 w-x-y，三重结构的标记方式为 w-x-y-xx-z。
    这两类结构均包含在下方的规则与指引中。

    说明：
    D3 和 T3 属于复合修正形态，其组成部分通常为平台形（Flat）、不规则平台（Expanded Flat）、三角形（Triangle）或锯齿（Zigzag）等调整结构的任意组合。
    这类形态常见于更大级别趋势的中继阶段，用以延长整理时间并增加市场的不确定性。
    与“锯齿类别结构”相比，D3/T3 更侧重横向整理，被归类为“钝型结构（Sideways or Flat-type corrections）”。
    """

    @staticmethod
    def generate_valid_elliott_waves(
        job_payload: JobPayload,
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        max_candle=40,
        timeframe=DNextsEnumTimeframe.one_week.value,
    ) -> List[ElliottWave]:
        """
        模拟生成 ElliottWave
        """
        df = TradeDataSidewaysDoubleGenerator.generate_downtrend_wave()

        # # #   生成模拟数据
        # df: pd.DataFrame = TradeDataSidewaysDoubleGenerator.generate_valid_wave_df(
        #     start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        # )
        # markdown = PriceUtil.dataframe_to_markdown(df=df)
        # print(markdown)

        #   generates WaveOption up to [15, 15, 15]
        wave_option_gen = WaveOptionGenerator3(up_to=15)
        wa = WaveAnalyzerCorrective3(df=df, job_payload=job_payload)

        #
        #   will run up to 579,195 combinations.
        #   loop over all combinations of wave options [i,j,k,l,m] for impulsive waves sorted from small, e.g.  [0,1,...] to
        #   large e.g. [3,2, ...]
        #
        candidate_waves = []  #   analyzer candidates; final return is rule-verified.
        for wave_option in wave_option_gen.sorted_options:
            #
            #   option : WaveOption = [0, 0, 0]
            #   to find W-X-Y wave patterns
            #
            elliott_wave = wa.find_corrective3_wave(wave_option_values=wave_option.values, wxy_wave=True)
            if not elliott_wave:
                continue

            candidate_waves.append(elliott_wave)

        return filter_valid_waves(waves=candidate_waves, job_payload=job_payload, wave_rule=SidewaysDoubleRule())

    @staticmethod
    def generate_downtrend_wave():
        data = """| timestamp | open | high | low | close | volume |
| -------: | -------: | -------: | -------: | -------: | -------: |
| 2022-01-01 00:00:00 | 19998.01 | 20003.41 | 19650.53 | 19659.34 | 0.00 |
| 2022-01-08 00:00:00 | 19658.33 | 19671.56 | 19299.07 | 19308.19 | 0.00 |
| 2022-01-15 00:00:00 | 19310.19 | 19313.67 | 18945.99 | 18962.34 | 0.00 |
| 2022-01-22 00:00:00 | 18966.12 | 18982.00 | 18609.20 | 18615.79 | 0.00 |
| 2022-01-29 00:00:00 | 18619.75 | 18631.06 | 18274.66 | 18277.77 | 0.00 |
| 2022-02-05 00:00:00 | 18274.97 | 18286.12 | 17926.03 | 17928.51 | 0.00 |
| 2022-02-12 00:00:00 | 17932.30 | 17941.09 | 17579.76 | 17590.93 | 0.00 |
| 2022-02-19 00:00:00 | 17583.28 | 17589.58 | 17242.53 | 17247.36 | 0.00 |
| 2022-02-26 00:00:00 | 17241.59 | 17256.49 | 16893.91 | 16903.31 | 0.00 |
| 2022-03-05 00:00:00 | 16893.35 | 16909.69 | 16550.48 | 16550.56 | 0.00 |
| 2022-03-12 00:00:00 | 16550.90 | 16555.49 | 16205.97 | 16210.64 | 0.00 |
| 2022-03-19 00:00:00 | 16211.13 | 16580.35 | 16207.71 | 16571.82 | 0.00 |
| 2022-03-26 00:00:00 | 16560.71 | 16938.79 | 16554.64 | 16921.05 | 0.00 |
| 2022-04-02 00:00:00 | 16931.26 | 17291.31 | 16927.26 | 17278.95 | 0.00 |
| 2022-04-09 00:00:00 | 17275.87 | 17645.89 | 17270.51 | 17645.65 | 0.00 |
| 2022-04-16 00:00:00 | 17634.55 | 18001.41 | 17630.25 | 17995.15 | 0.00 |
| 2022-04-23 00:00:00 | 17996.40 | 18373.53 | 17978.70 | 18362.85 | 0.00 |
| 2022-04-30 00:00:00 | 18359.09 | 18731.84 | 18351.08 | 18718.97 | 0.00 |
| 2022-05-07 00:00:00 | 18721.66 | 19082.48 | 18715.32 | 19071.70 | 0.00 |
| 2022-05-14 00:00:00 | 19072.57 | 19446.05 | 19061.39 | 19430.37 | 0.00 |
| 2022-05-21 00:00:00 | 19432.04 | 19790.63 | 19424.21 | 19784.81 | 0.00 |
| 2022-05-28 00:00:00 | 19791.58 | 19793.65 | 19624.99 | 19629.98 | 0.00 |
| 2022-06-04 00:00:00 | 19631.23 | 19633.51 | 19468.10 | 19469.89 | 0.00 |
| 2022-06-11 00:00:00 | 19470.83 | 19473.83 | 19302.16 | 19309.70 | 0.00 |
| 2022-06-18 00:00:00 | 19310.11 | 19313.26 | 19142.01 | 19148.38 | 0.00 |
| 2022-06-25 00:00:00 | 19146.86 | 19149.67 | 18985.03 | 18987.81 | 0.00 |
| 2022-07-02 00:00:00 | 18984.61 | 18988.69 | 18819.46 | 18826.02 | 0.00 |
| 2022-07-09 00:00:00 | 18826.83 | 18829.98 | 18657.57 | 18664.70 | 0.00 |
| 2022-07-16 00:00:00 | 18666.94 | 18674.75 | 18498.29 | 18506.17 | 0.00 |
| 2022-07-23 00:00:00 | 18502.73 | 18503.58 | 18340.88 | 18341.70 | 0.00 |
| 2022-07-30 00:00:00 | 18344.14 | 18350.61 | 18173.91 | 18179.73 | 0.00 |
| 2022-08-06 00:00:00 | 18184.87 | 18189.04 | 18019.22 | 18020.25 | 0.00 |
| 2022-08-13 00:00:00 | 18023.19 | 18025.92 | 17849.21 | 17856.80 | 0.00 |
| 2022-08-20 00:00:00 | 17858.15 | 17865.79 | 17693.84 | 17700.13 | 0.00 |
| 2022-08-27 00:00:00 | 17698.15 | 17701.43 | 17532.98 | 17537.13 | 0.00 |
| 2022-09-03 00:00:00 | 17538.94 | 17542.88 | 17375.83 | 17376.69 | 0.00 |
| 2022-09-10 00:00:00 | 17379.06 | 17385.85 | 17209.83 | 17215.37 | 0.00 |
| 2022-09-17 00:00:00 | 17213.02 | 17213.96 | 17047.68 | 17054.79 | 0.00 |
| 2022-09-24 00:00:00 | 17052.31 | 17055.66 | 16887.76 | 16893.21 | 0.00 |
| 2022-10-01 00:00:00 | 16891.97 | 16898.44 | 16725.35 | 16732.84 | 0.00 |"""
        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe=DNextsEnumTimeframe.one_week
    ) -> pd.DataFrame:
        tf_seconds = DNEXTS_TIMEFRAME_SECOND_MAP[timeframe]
        tf = DNextsEnumTimeframe(timeframe)
        compute_window = StructureUtil.calc_compute_window(wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE, timeframe=tf)
        min_candle = compute_window.min
        max_candle_range = compute_window.normal

        for _ in range(500):  # 尝试最多 500 次
            try:
                # 合理拆分 candle 数
                total_candle = min(max_candle, max_candle_range)
                w_candle = random.randint(total_candle // 6, total_candle // 3)
                x_candle = random.randint(total_candle // 6, total_candle // 3)
                y_candle = total_candle - w_candle - x_candle

                if y_candle < total_candle // 6:
                    continue  # y 太短，跳过

                # Wave W - 明确下跌
                w_drop_pct = random.uniform(0.15, 0.25)
                w_end_price = start_price * (1 - w_drop_pct)
                wave_w = generate_wave_segment(start_price, w_end_price, w_candle, tf_seconds, start_time)

                # Wave X - retrace 至少 70%，即 X 要反弹起码 W 幅度的 70%
                gross_w = compute_gross_price_movement(wave_w)
                x_min_retrace = w_end_price + 0.7 * (start_price - w_end_price)
                x_end_price = x_min_retrace + random.uniform(0, 0.3) * (start_price - w_end_price)
                wave_x = generate_wave_segment(
                    w_end_price, x_end_price, x_candle, tf_seconds, wave_w[-1]["timestamp"] + timedelta(seconds=tf_seconds)
                )

                # Wave Y - 再次下跌
                y_drop_pct = random.uniform(0.7, 1.2)
                y_end_price = x_end_price - gross_w * y_drop_pct
                wave_y = generate_wave_segment(
                    x_end_price, y_end_price, y_candle, tf_seconds, wave_x[-1]["timestamp"] + timedelta(seconds=tf_seconds)
                )

                # 校验约束
                gross_x = compute_gross_price_movement(wave_x)
                len_x = compute_length(wave_x)
                len_w = compute_length(wave_w)
                len_y = compute_length(wave_y)

                if gross_x / gross_w >= 0.7 and len_x <= 1.5 * len_w and len_x <= 1.5 * len_y:
                    df = pd.DataFrame(wave_w + wave_x + wave_y)
                    df["timestamp"] = pd.to_datetime(df["timestamp"])
                    return df

            except Exception:
                continue

        # 最后兜底返回一个空 df，避免抛出异常
        return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close"])
