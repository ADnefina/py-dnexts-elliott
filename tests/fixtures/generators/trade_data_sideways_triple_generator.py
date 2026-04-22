from typing import List
from datetime import datetime
import numpy as np
import pandas as pd

from dnextsutils.enums import DNextsEnumMarketTrend
from models.elliott_wave import ElliottWave
from dnextsutils.enums import DNEXTS_TIMEFRAME_SECOND_MAP, DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from options.wave_option_generator5 import WaveOptionGenerator5
from utils.price_util import PriceUtil
from utils.structure_util import StructureUtil
from rules.conditions.sideways_triple_rule import SidewaysTripleRule
from tests.fixtures.generators.generator_validation import filter_valid_waves
from waves.analyzers.wave_analyzer_corrective5 import WaveAnalyzerCorrective5


class TradeDataSidewaysTripleGenerator:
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
        df = TradeDataSidewaysTripleGenerator.generate_downtrend_wave()

        # #   生成模拟数据
        # df: pd.DataFrame = TradeDataSidewaysTripleGenerator.generate_valid_wave_df(
        #     start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        # )
        # markdown = PriceUtil.dataframe_to_markdown(df=df)
        # print(markdown)

        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=9)
        wa = WaveAnalyzerCorrective5(df=df, job_payload=job_payload)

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
            elliott_wave = wa.find_corrective5_wave(wave_option_values=wave_option.values, wxyxxz_wave=True)
            if not elliott_wave:
                continue

            candidate_waves.append(elliott_wave)

        return filter_valid_waves(waves=candidate_waves, job_payload=job_payload, wave_rule=SidewaysTripleRule())

    @staticmethod
    def generate_downtrend_wave():
        data = """| timestamp | open | high | low | close | volume |
| -------: | -------: | -------: | -------: | -------: | -------: |
| 1640966400000 | 20000.38 | 20005.67 | 19999.68 | 20001.48 | 0.00 |
| 1641571200000 | 19963.41 | 19970.04 | 19963.41 | 19967.53 | 0.00 |
| 1642176000000 | 19928.23 | 19931.06 | 19928.00 | 19930.04 | 0.00 |
| 1642780800000 | 19896.81 | 19901.35 | 19895.42 | 19895.62 | 0.00 |
| 1643385600000 | 19863.12 | 19867.32 | 19859.23 | 19863.95 | 0.00 |
| 1643990400000 | 19828.59 | 19830.00 | 19824.59 | 19827.90 | 0.00 |
| 1644595200000 | 19792.23 | 19796.91 | 19787.06 | 19789.59 | 0.00 |
| 1645200000000 | 19757.99 | 19762.92 | 19753.39 | 19758.61 | 0.00 |
| 1645804800000 | 19722.86 | 19724.40 | 19718.12 | 19724.40 | 0.00 |
| 1646409600000 | 19688.51 | 19693.44 | 19687.03 | 19687.50 | 0.00 |
| 1647014400000 | 19651.33 | 19654.13 | 19650.54 | 19652.35 | 0.00 |
| 1647619200000 | 19620.60 | 19620.60 | 19613.86 | 19619.57 | 0.00 |
| 1648224000000 | 19587.49 | 19589.94 | 19582.18 | 19582.18 | 0.00 |
| 1648828800000 | 19547.20 | 19553.18 | 19544.16 | 19547.87 | 0.00 |
| 1649433600000 | 19517.03 | 19519.52 | 19511.53 | 19516.56 | 0.00 |
| 1650038400000 | 19477.96 | 19483.72 | 19475.49 | 19480.86 | 0.00 |
| 1650643200000 | 19446.72 | 19449.06 | 19441.33 | 19445.70 | 0.00 |
| 1651248000000 | 19409.76 | 19412.75 | 19409.76 | 19411.04 | 0.00 |
| 1651852800000 | 19377.99 | 19381.80 | 19373.15 | 19375.49 | 0.00 |
| 1652457600000 | 19374.52 | 19377.25 | 19372.60 | 19375.09 | 0.00 |
| 1653062400000 | 19401.52 | 19403.81 | 19401.31 | 19401.31 | 0.00 |
| 1653667200000 | 19430.51 | 19431.45 | 19429.10 | 19429.32 | 0.00 |
| 1654272000000 | 19456.05 | 19458.99 | 19456.05 | 19457.06 | 0.00 |
| 1654876800000 | 19483.48 | 19485.85 | 19483.48 | 19485.27 | 0.00 |
| 1655481600000 | 19511.03 | 19512.63 | 19510.23 | 19512.63 | 0.00 |
| 1656086400000 | 19539.77 | 19541.42 | 19538.07 | 19538.65 | 0.00 |
| 1656691200000 | 19566.88 | 19567.90 | 19563.73 | 19567.90 | 0.00 |
| 1657296000000 | 19594.43 | 19595.09 | 19590.89 | 19593.17 | 0.00 |
| 1657900800000 | 19619.96 | 19623.76 | 19618.29 | 19622.02 | 0.00 |
| 1658505600000 | 19647.51 | 19649.11 | 19646.88 | 19649.11 | 0.00 |
| 1659110400000 | 19676.98 | 19677.76 | 19672.86 | 19675.17 | 0.00 |
| 1659715200000 | 19673.62 | 19679.39 | 19673.62 | 19677.08 | 0.00 |
| 1660320000000 | 19646.78 | 19649.74 | 19646.78 | 19648.69 | 0.00 |
| 1660924800000 | 19618.50 | 19623.38 | 19615.53 | 19620.76 | 0.00 |
| 1661529600000 | 19593.00 | 19595.45 | 19590.19 | 19595.45 | 0.00 |
| 1662134400000 | 19564.78 | 19568.83 | 19562.93 | 19567.13 | 0.00 |
| 1662739200000 | 19537.79 | 19538.63 | 19536.44 | 19536.93 | 0.00 |
| 1663344000000 | 19509.97 | 19515.65 | 19508.92 | 19508.92 | 0.00 |
| 1663948800000 | 19481.56 | 19487.67 | 19481.56 | 19481.96 | 0.00 |
| 1664553600000 | 19455.96 | 19457.51 | 19452.39 | 19453.97 | 0.00 |
| 1665158400000 | 19429.10 | 19431.60 | 19425.16 | 19430.70 | 0.00 |
| 1665763200000 | 19402.76 | 19402.76 | 19397.62 | 19401.19 | 0.00 |
| 1666368000000 | 19374.56 | 19374.83 | 19369.34 | 19374.83 | 0.00 |
| 1666972800000 | 19345.64 | 19347.96 | 19342.94 | 19346.31 | 0.00 |
| 1667577600000 | 19318.10 | 19323.50 | 19315.71 | 19319.66 | 0.00 |
| 1668182400000 | 19293.14 | 19294.66 | 19288.67 | 19294.35 | 0.00 |
| 1668787200000 | 19263.61 | 19265.04 | 19260.99 | 19264.32 | 0.00 |
| 1669392000000 | 19238.06 | 19239.61 | 19232.83 | 19238.58 | 0.00 |
| 1669996800000 | 19212.28 | 19213.28 | 19206.56 | 19210.68 | 0.00 |
| 1670601600000 | 19180.09 | 19186.77 | 19180.09 | 19183.32 | 0.00 |
| 1671206400000 | 19185.29 | 19186.94 | 19179.75 | 19185.58 | 0.00 |
| 1671811200000 | 19224.78 | 19226.80 | 19220.51 | 19224.50 | 0.00 |
| 1672416000000 | 19264.67 | 19269.83 | 19262.69 | 19265.78 | 0.00 |
| 1673020800000 | 19307.79 | 19310.80 | 19304.64 | 19309.93 | 0.00 |
| 1673625600000 | 19348.63 | 19351.29 | 19346.97 | 19351.29 | 0.00 |
| 1674230400000 | 19392.76 | 19395.57 | 19388.21 | 19393.44 | 0.00 |
| 1674835200000 | 19433.05 | 19434.94 | 19430.58 | 19432.26 | 0.00 |
| 1675440000000 | 19474.06 | 19477.97 | 19473.17 | 19473.22 | 0.00 |
| 1676044800000 | 19515.80 | 19519.99 | 19514.07 | 19515.25 | 0.00 |
| 1676649600000 | 19559.37 | 19560.21 | 19553.33 | 19556.84 | 0.00 |
| 1677254400000 | 19600.94 | 19602.71 | 19597.77 | 19597.77 | 0.00 |
| 1677859200000 | 19638.60 | 19642.58 | 19638.60 | 19642.58 | 0.00 |
| 1678464000000 | 19644.32 | 19644.32 | 19640.42 | 19641.25 | 0.00 |
| 1679068800000 | 19622.64 | 19626.44 | 19622.38 | 19625.62 | 0.00 |
| 1679673600000 | 19606.66 | 19606.68 | 19604.51 | 19606.68 | 0.00 |
| 1680278400000 | 19588.33 | 19589.37 | 19583.68 | 19586.85 | 0.00 |
| 1680883200000 | 19570.22 | 19572.47 | 19563.64 | 19570.10 | 0.00 |
| 1681488000000 | 19548.26 | 19551.55 | 19547.24 | 19551.55 | 0.00 |
| 1682092800000 | 19533.33 | 19533.33 | 19528.90 | 19529.03 | 0.00 |
| 1682697600000 | 19513.93 | 19515.27 | 19511.58 | 19514.01 | 0.00 |
| 1683302400000 | 19492.91 | 19496.03 | 19491.38 | 19491.38 | 0.00 |
| 1683907200000 | 19475.32 | 19476.45 | 19470.34 | 19476.45 | 0.00 |
| 1684512000000 | 19455.01 | 19459.11 | 19453.85 | 19454.61 | 0.00 |
| 1685116800000 | 19439.20 | 19442.50 | 19436.32 | 19437.40 | 0.00 |
| 1685721600000 | 19417.74 | 19421.34 | 19417.74 | 19418.65 | 0.00 |
| 1686326400000 | 19399.59 | 19404.90 | 19399.59 | 19399.64 | 0.00 |
| 1686931200000 | 19380.86 | 19385.31 | 19380.86 | 19383.20 | 0.00 |
| 1687536000000 | 19365.76 | 19365.76 | 19360.85 | 19363.28 | 0.00 |
| 1688140800000 | 19346.40 | 19347.89 | 19342.47 | 19346.71 | 0.00 |
| 1688745600000 | 19326.03 | 19330.74 | 19324.56 | 19326.34 | 0.00 |
| 1689350400000 | 19305.40 | 19310.26 | 19303.87 | 19306.50 | 0.00 |
| 1689955200000 | 19290.96 | 19290.96 | 19286.57 | 19286.57 | 0.00 |
| 1690560000000 | 19271.72 | 19273.81 | 19266.20 | 19272.32 | 0.00 |
| 1691164800000 | 19251.92 | 19256.29 | 19250.14 | 19250.97 | 0.00 |
| 1691769600000 | 19234.41 | 19234.41 | 19229.21 | 19233.11 | 0.00 |
| 1692374400000 | 19212.46 | 19217.26 | 19212.46 | 19215.76 | 0.00 |
| 1692979200000 | 19196.73 | 19198.09 | 19192.96 | 19198.09 | 0.00 |
| 1693584000000 | 19177.22 | 19179.61 | 19176.62 | 19176.88 | 0.00 |
| 1694188800000 | 19158.46 | 19160.82 | 19157.96 | 19157.96 | 0.00 |
| 1694793600000 | 19140.66 | 19142.71 | 19135.74 | 19141.46 | 0.00 |"""
        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe=DNextsEnumTimeframe.one_week
    ) -> pd.DataFrame:
        step_sec = DNEXTS_TIMEFRAME_SECOND_MAP[timeframe]

        tf = DNextsEnumTimeframe(timeframe)
        if timeframe == DNextsEnumTimeframe.one_hour:
            max_candle = max(100, min(max_candle, 180))
            max_candle = 140
        else:
            # min_c, max_c = win_size_map.get(timeframe, (20, 40))
            # max_candle = max(min_c, min(max_candle, max_c))
            compute_window = StructureUtil.calc_compute_window(wave_type=DNextsEnumWaveType.SIDEWAYS_TRIPLE, timeframe=tf)
            min_c = compute_window.min
            max_candle = compute_window.normal

        w_candles = int(max_candle * 0.22)
        x_candles = int(max_candle * 0.14)
        y_candles = int(max_candle * 0.22)
        xx_candles = int(max_candle * 0.14)
        z_candles = max_candle - (w_candles + x_candles + y_candles + xx_candles)

        if timeframe == DNextsEnumTimeframe.one_hour:
            base_wave_len = start_price * 0.015
        else:
            base_wave_len = start_price * 0.03

        def gen_wave(start_p, length, candles, direction="down") -> pd.DataFrame:
            prices = []
            noise_high = length * 0.01
            noise_low = length * 0.01
            noise_oc = length * 0.005

            end_p = start_p + length if direction == "up" else start_p - length
            base_line = np.linspace(start_p, end_p, candles)

            for p in base_line:
                high = p + np.random.uniform(0, noise_high)
                low = p - np.random.uniform(0, noise_low)
                open_p = p + np.random.uniform(-noise_oc, noise_oc)
                close_p = p + np.random.uniform(-noise_oc, noise_oc)
                hi = max(high, open_p, close_p)
                lo = min(low, open_p, close_p)
                prices.append((open_p, hi, lo, close_p))

            return pd.DataFrame(prices, columns=["open", "high", "low", "close"])

        def calc_gross_movement(df: pd.DataFrame) -> float:
            return max(df["high"].iloc[0], df["high"].iloc[-1]) - min(df["low"].iloc[0], df["low"].iloc[-1])

        # ===== Wave Construction =====
        df_w = gen_wave(start_price, base_wave_len * np.random.uniform(0.95, 1.05), w_candles, direction="down")
        df_x = gen_wave(df_w["close"].iloc[-1], base_wave_len * 0.5, x_candles, direction="up")
        waveW_gross = calc_gross_movement(df_w)

        waveY_len = base_wave_len * np.random.uniform(0.75, 1.15)
        df_y = gen_wave(df_x["close"].iloc[-1], waveY_len, y_candles, direction="down")
        waveY_gross = calc_gross_movement(df_y)

        # ------- waveXX 生成，满足 >= 0.7 * Y --------
        attempt = 0
        max_attempt = 10
        df_xx = None
        while attempt < max_attempt:
            waveXX_len = waveY_len * np.random.uniform(0.75, 1.2)
            df_xx_candidate = gen_wave(df_y["close"].iloc[-1], waveXX_len, xx_candles, direction="up")
            waveXX_gross = calc_gross_movement(df_xx_candidate)
            if waveXX_gross / waveY_gross >= 0.7:
                df_xx = df_xx_candidate
                break
            attempt += 1
        else:
            df_xx = df_xx_candidate  # fallback

        # ------- waveZ 生成，满足 wwyz_a 和 wxxz_a --------
        waveZ_gross_max = None
        enforce_max = False
        enforce_min = False

        if timeframe == DNextsEnumTimeframe.one_hour:
            if waveY_gross > waveW_gross:
                waveZ_gross_max = 2 * waveW_gross
                enforce_max = True
            waveXX_gross = calc_gross_movement(df_xx)
            enforce_min = True

        attempt = 0
        max_attempt = 10
        df_z = None
        while attempt < max_attempt:
            # 增加上限灵活性（保守选取）
            waveZ_len_upper = waveW_gross * 2 * 1.05 if enforce_max else waveXX_len * 1.3
            waveZ_len = np.random.uniform(waveXX_len, waveZ_len_upper)

            df_z_candidate = gen_wave(df_xx["close"].iloc[-1], waveZ_len, z_candles, direction="down")
            waveZ_gross = calc_gross_movement(df_z_candidate)

            if (not enforce_max or waveZ_gross <= waveZ_gross_max) and (not enforce_min or waveZ_gross >= waveXX_gross):
                df_z = df_z_candidate
                break

            attempt += 1
        else:
            # fallback 优先满足 wxxz_a
            if enforce_min and waveXX_gross:
                waveZ_len = waveXX_len * 1.05
                df_z = gen_wave(df_xx["close"].iloc[-1], waveZ_len, z_candles, direction="down")
            else:
                df_z = df_z_candidate

        # ===== Final Merge =====
        df_all = pd.concat([df_w, df_x, df_y, df_xx, df_z], ignore_index=True)

        start_ts = int(start_time.timestamp() * 1000)
        step_ms = step_sec * 1000
        df_all["timestamp"] = [start_ts + i * step_ms for i in range(len(df_all))]

        return df_all[["timestamp", "open", "high", "low", "close"]]
