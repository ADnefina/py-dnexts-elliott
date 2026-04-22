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
from rules.conditions.zigzag_double_rule import ZigzagDoubleRule
from tests.fixtures.generators.generator_validation import filter_valid_waves
from waves.analyzers.wave_analyzer_corrective3 import WaveAnalyzerCorrective3


class TradeDataZigzagDoubleGenerator:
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
        timeframe=DNextsEnumTimeframe.one_week.value,
    ) -> List[ElliottWave]:
        """
        模拟生成 ElliottWave
        """
        df = TradeDataZigzagDoubleGenerator.generate_downtrend_wave()

        # #   生成模拟数据
        # df: pd.DataFrame = TradeDataZigzagDoubleGenerator.generate_valid_wave_df(
        #     start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        # )
        # markdown = PriceUtil.dataframe_to_markdown(df=df)
        # print(markdown)

        #   generates WaveOption up to [15, 15, 15]
        wave_option_gen = WaveOptionGenerator3(up_to=9)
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

        return filter_valid_waves(waves=candidate_waves, job_payload=job_payload, wave_rule=ZigzagDoubleRule())

    @staticmethod
    def generate_downtrend_wave():
        data = """| timestamp | open | high | low | close | volume |
| -------: | -------: | -------: | -------: | -------: | -------: |
| 1640966400000 | 20000.00 | 20006.25 | 19931.25 | 19937.50 | 0.00 |
| 1641571200000 | 19937.50 | 19943.75 | 19868.75 | 19875.00 | 0.00 |
| 1642176000000 | 19875.00 | 19881.25 | 19806.25 | 19812.50 | 0.00 |
| 1642780800000 | 19812.50 | 19818.75 | 19743.75 | 19750.00 | 0.00 |
| 1643385600000 | 19750.00 | 19756.25 | 19681.25 | 19687.50 | 0.00 |
| 1643990400000 | 19687.50 | 19693.75 | 19618.75 | 19625.00 | 0.00 |
| 1644595200000 | 19625.00 | 19631.25 | 19556.25 | 19562.50 | 0.00 |
| 1645200000000 | 19562.50 | 19568.75 | 19493.75 | 19500.00 | 0.00 |
| 1645804800000 | 19500.00 | 19506.25 | 19431.25 | 19437.50 | 0.00 |
| 1646409600000 | 19437.50 | 19443.75 | 19368.75 | 19375.00 | 0.00 |
| 1647014400000 | 19375.00 | 19381.25 | 19306.25 | 19312.50 | 0.00 |
| 1647619200000 | 19312.50 | 19318.75 | 19243.75 | 19250.00 | 0.00 |
| 1648224000000 | 19250.00 | 19256.25 | 19181.25 | 19187.50 | 0.00 |
| 1648828800000 | 19187.50 | 19193.75 | 19118.75 | 19125.00 | 0.00 |
| 1649433600000 | 19125.00 | 19131.25 | 19056.25 | 19062.50 | 0.00 |
| 1650038400000 | 19062.50 | 19068.75 | 18993.75 | 19000.00 | 0.00 |
| 1650643200000 | 19000.00 | 19021.16 | 18998.08 | 19019.24 | 0.00 |
| 1651248000000 | 19019.24 | 19040.40 | 19017.31 | 19038.47 | 0.00 |
| 1651852800000 | 19038.47 | 19059.64 | 19036.55 | 19057.71 | 0.00 |
| 1652457600000 | 19057.71 | 19078.87 | 19055.79 | 19076.95 | 0.00 |
| 1653062400000 | 19076.95 | 19098.11 | 19075.03 | 19096.19 | 0.00 |
| 1653667200000 | 19096.19 | 19117.35 | 19094.26 | 19115.42 | 0.00 |
| 1654272000000 | 19115.42 | 19136.59 | 19113.50 | 19134.66 | 0.00 |
| 1654876800000 | 19134.66 | 19155.82 | 19132.74 | 19153.90 | 0.00 |
| 1655481600000 | 19153.90 | 19175.06 | 19151.98 | 19173.14 | 0.00 |
| 1656086400000 | 19173.14 | 19194.30 | 19171.21 | 19192.38 | 0.00 |
| 1656691200000 | 19192.38 | 19203.23 | 19073.05 | 19083.90 | 0.00 |
| 1657296000000 | 19083.90 | 19094.75 | 18964.57 | 18975.42 | 0.00 |
| 1657900800000 | 18975.42 | 18986.26 | 18856.09 | 18866.93 | 0.00 |
| 1658505600000 | 18866.93 | 18877.78 | 18747.60 | 18758.45 | 0.00 |
| 1659110400000 | 18758.45 | 18769.30 | 18639.12 | 18649.97 | 0.00 |
| 1659715200000 | 18649.97 | 18660.82 | 18530.64 | 18541.49 | 0.00 |
| 1660320000000 | 18541.49 | 18552.34 | 18422.16 | 18433.01 | 0.00 |
| 1660924800000 | 18433.01 | 18443.85 | 18313.67 | 18324.52 | 0.00 |
| 1661529600000 | 18324.52 | 18335.37 | 18205.19 | 18216.04 | 0.00 |
| 1662134400000 | 18216.04 | 18226.89 | 18096.71 | 18107.56 | 0.00 |
| 1662739200000 | 18107.56 | 18118.41 | 17988.23 | 17999.08 | 0.00 |
| 1663344000000 | 17999.08 | 18009.92 | 17879.75 | 17890.59 | 0.00 |
| 1663948800000 | 17890.59 | 17901.44 | 17771.26 | 17782.11 | 0.00 |
| 1664553600000 | 17782.11 | 17792.96 | 17662.78 | 17673.63 | 0.00 |"""
        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def calculate_gross_price_movement(wave):
        high = max(wave[0]["high"], wave[-1]["high"])
        low = min(wave[0]["low"], wave[-1]["low"])
        return high - low

    @staticmethod
    def generate_wave(start_price, length, is_down, amplitude_ratio):
        """
        生成单个波浪数据
        amplitude_ratio: 该浪相对起始价格的最大振幅比例（百分比）
        is_down: 是否为下降浪
        """
        wave = []
        base_price = start_price
        step = amplitude_ratio * base_price / length  # 平均每根蜡烛振幅

        for i in range(length):
            if is_down:
                open_p = base_price - step * i
                close_p = base_price - step * (i + 1)
                high_p = max(open_p, close_p) + step * 0.1
                low_p = min(open_p, close_p) - step * 0.1
            else:
                open_p = base_price + step * i
                close_p = base_price + step * (i + 1)
                high_p = max(open_p, close_p) + step * 0.1
                low_p = min(open_p, close_p) - step * 0.1

            candle = {
                "open": round(open_p, 2),
                "close": round(close_p, 2),
                "high": round(high_p, 2),
                "low": round(low_p, 2),
            }
            wave.append(candle)
        return wave

    @staticmethod
    def to_df(waves, start_time, timeframe_seconds):
        """
        waves: list of candle dicts
        start_time: datetime
        timeframe_seconds: int
        """
        rows = []
        for i, candle in enumerate(waves):
            timestamp = start_time + timedelta(seconds=i * timeframe_seconds)
            rows.append(
                {
                    "timestamp": int(timestamp.timestamp() * 1000),  # 毫秒时间戳
                    "open": candle["open"],
                    "high": candle["high"],
                    "low": candle["low"],
                    "close": candle["close"],
                }
            )
        return pd.DataFrame(rows)

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        timeframe=DNextsEnumTimeframe.one_week,
        max_candle=None,  # 新增参数，默认 None
    ) -> pd.DataFrame:

        # 如果没传max_candle，则根据时间框架取中间值
        if max_candle is None:
            tf = DNextsEnumTimeframe(timeframe)
            compute_window = StructureUtil.calc_compute_window(
                wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE, timeframe=tf
            )
            min_candle = compute_window.min
            max_candle_in_map = compute_window.normal
            max_candle = (min_candle + max_candle_in_map) // 2

        total_candle = max_candle

        # 三浪长度分配，保证每浪≥3根
        w_len = max(3, int(total_candle * 0.4))
        x_len = max(3, int(total_candle * 0.25))
        y_len = max(3, total_candle - w_len - x_len)

        # 计算 W 浪的振幅基准
        # 参考 BTC 波动，假设 W 浪振幅约为5%价格波动（可根据需要调整）
        base_amplitude_ratio = 0.05

        # 生成 W 浪（下降浪）
        wave_w = TradeDataZigzagDoubleGenerator.generate_wave(
            start_price, w_len, is_down=True, amplitude_ratio=base_amplitude_ratio
        )
        gross_w = TradeDataZigzagDoubleGenerator.calculate_gross_price_movement(wave_w)

        # X 浪是回撤，必须至少为 W 的20%振幅，且为上升浪
        # X 浪振幅 = gross_w * 0.2（确保满足约束）
        amplitude_x_ratio = 0.2 * gross_w / start_price

        # 生成 X 浪（上升浪）
        start_price_x = wave_w[-1]["close"]
        wave_x = TradeDataZigzagDoubleGenerator.generate_wave(
            start_price_x, x_len, is_down=False, amplitude_ratio=amplitude_x_ratio
        )
        # gross_x = TradeDataZigzagDoubleGenerator.calculate_gross_price_movement(wave_x)

        # Y 浪振幅在 [0.9 * gross_w, 5 * gross_w] 区间内，下降浪
        # 为稳定，取 Y 振幅为 1.5 倍 gross_w
        amplitude_y_ratio = 1.5 * gross_w / wave_x[-1]["close"]

        # 生成 Y 浪（下降浪）
        start_price_y = wave_x[-1]["close"]
        wave_y = TradeDataZigzagDoubleGenerator.generate_wave(
            start_price_y, y_len, is_down=True, amplitude_ratio=amplitude_y_ratio
        )
        # gross_y = TradeDataZigzagDoubleGenerator.calculate_gross_price_movement(wave_y)

        # 拼接三浪数据
        full_wave = wave_w + wave_x + wave_y

        df = TradeDataZigzagDoubleGenerator.to_df(full_wave, start_time, DNEXTS_TIMEFRAME_SECOND_MAP[timeframe])

        return df
