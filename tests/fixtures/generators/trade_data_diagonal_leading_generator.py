from typing import List
from datetime import datetime, timedelta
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
from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule
from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker
from tests.fixtures.generators.generator_validation import filter_valid_waves
from waves.analyzers.wave_analyzer_motive import WaveAnalyzerMotive


# 按级别定义第1浪振幅比例（Leading Diagonal 第1浪）
AMP_SCALE = {
    DNextsEnumTimeframe.one_minutes: 0.08,
    DNextsEnumTimeframe.five_minutes: 0.09,
    DNextsEnumTimeframe.fifteen_minutes: 0.10,
    DNextsEnumTimeframe.thirty_minutes: 0.12,
    DNextsEnumTimeframe.one_hour: 0.15,
    DNextsEnumTimeframe.four_hours: 0.18,
    DNextsEnumTimeframe.one_day: 0.10,
    DNextsEnumTimeframe.one_week: 0.20,
    DNextsEnumTimeframe.one_month: 0.25,
    DNextsEnumTimeframe.one_year: 0.30,
}

# 按级别定义噪声强度（high/low 抖动比例）
NOISE_SCALE = {
    DNextsEnumTimeframe.one_minutes: 0.005,
    DNextsEnumTimeframe.five_minutes: 0.004,
    DNextsEnumTimeframe.fifteen_minutes: 0.003,
    DNextsEnumTimeframe.thirty_minutes: 0.002,
    DNextsEnumTimeframe.one_hour: 0.0015,
    DNextsEnumTimeframe.four_hours: 0.0012,
    DNextsEnumTimeframe.one_day: 0.001,
    DNextsEnumTimeframe.one_week: 0.001,
    DNextsEnumTimeframe.one_month: 0.0008,
    DNextsEnumTimeframe.one_year: 0.0005,
}


class TradeDataDiagonalLeadingGenerator:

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
        df = TradeDataDiagonalLeadingGenerator.generate_uptrend_wave()

        # #   生成模拟数据
        # df: pd.DataFrame = TradeDataDiagonalLeadingGenerator.generate_valid_wave_df(
        #     start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        # )
        # markdown = PriceUtil.dataframe_to_markdown(df=df)
        # print(markdown)

        #   生成五段结构推动波（Impulse）12345 的参数组合
        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=15)
        wa = WaveAnalyzerMotive(df=df, job_payload=job_payload)

        #
        #   will run up to 579,195 combinations.
        #   loop over all combinations of wave options [i,j,k,l,m] for impulsive waves sorted from small, e.g.  [0,1,...] to
        #   large e.g. [3,2, ...]
        #
        candidate_waves = []  #   analyzer candidates; final return is rule/geometry-verified.
        for wave_option in wave_option_gen.sorted_options:
            #
            #   option : WaveOption = [0, 0, 0, 0, 0]
            #   to find 1,2,3,4,5 waves
            #
            elliott_wave = wa.find_motive_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            candidate_waves.append(elliott_wave)

        return filter_valid_waves(
            waves=candidate_waves,
            job_payload=job_payload,
            wave_rule=DiagonalLeadingRule(),
            geometry_checker=DiagonalGeometryChecker,
        )

    @staticmethod
    def generate_uptrend_wave():
        data = """| timestamp | open | high | low | close | volume |
| -------: | -------: | -------: | -------: | -------: | -------: |
| 1640995200000 | 20000.00 | 20674.41 | 19987.85 | 20666.67 | 0.00 |
| 1641600000000 | 20666.67 | 21353.62 | 20663.14 | 21333.33 | 0.00 |
| 1642204800000 | 21333.33 | 22016.10 | 21331.95 | 22000.00 | 0.00 |
| 1642809600000 | 22000.00 | 22680.24 | 21979.12 | 22666.67 | 0.00 |
| 1643414400000 | 22666.67 | 23336.97 | 22644.78 | 23333.33 | 0.00 |
| 1644019200000 | 23333.33 | 24003.74 | 23314.47 | 24000.00 | 0.00 |
| 1644624000000 | 24000.00 | 24001.39 | 23592.81 | 23600.00 | 0.00 |
| 1645228800000 | 23600.00 | 23620.44 | 23197.73 | 23200.00 | 0.00 |
| 1645833600000 | 23200.00 | 23213.95 | 22784.40 | 22800.00 | 0.00 |
| 1646438400000 | 22800.00 | 22816.14 | 22390.14 | 22400.00 | 0.00 |
| 1647043200000 | 22400.00 | 22400.46 | 21997.32 | 22000.00 | 0.00 |
| 1647648000000 | 22000.00 | 22021.34 | 21599.30 | 21600.00 | 0.00 |
| 1648252800000 | 21600.00 | 22151.76 | 21598.26 | 22133.33 | 0.00 |
| 1648857600000 | 22133.33 | 22671.48 | 22113.21 | 22666.67 | 0.00 |
| 1649462400000 | 22666.67 | 23204.22 | 22660.80 | 23200.00 | 0.00 |
| 1650067200000 | 23200.00 | 23737.69 | 23184.63 | 23733.33 | 0.00 |
| 1650672000000 | 23733.33 | 24274.05 | 23725.94 | 24266.67 | 0.00 |
| 1651276800000 | 24266.67 | 24813.01 | 24254.05 | 24800.00 | 0.00 |
| 1651881600000 | 24800.00 | 24810.71 | 24453.29 | 24466.67 | 0.00 |
| 1652486400000 | 24466.67 | 24473.79 | 24128.87 | 24133.33 | 0.00 |
| 1653091200000 | 24133.33 | 24148.10 | 23776.92 | 23800.00 | 0.00 |
| 1653696000000 | 23800.00 | 23803.32 | 23448.48 | 23466.67 | 0.00 |
| 1654300800000 | 23466.67 | 23473.52 | 23111.60 | 23133.33 | 0.00 |
| 1654905600000 | 23133.33 | 23141.81 | 23011.60 | 23198.00 | 0.00 |
| 1655510400000 | 22800.00 | 23277.28 | 23010.37 | 23266.67 | 0.00 |
| 1656115200000 | 23266.67 | 23751.97 | 23245.22 | 23733.33 | 0.00 |
| 1656720000000 | 23733.33 | 24204.83 | 23731.23 | 24200.00 | 0.00 |
| 1657324800000 | 24200.00 | 24679.35 | 24195.26 | 24666.67 | 0.00 |
| 1657929600000 | 24666.67 | 25148.22 | 24665.55 | 25133.33 | 0.00 |
| 1658534400000 | 25133.33 | 25601.19 | 25125.16 | 25600.00 | 0.00 |"""
        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def generate_valid_wave_df(
        start_price: float = 20000,
        start_time: datetime = datetime(2022, 1, 1),
        max_candle: int = None,
        timeframe: str = DNextsEnumTimeframe.one_week,
    ) -> pd.DataFrame:
        np.random.seed(42)  # 固定随机，让测试可复现

        tf = DNextsEnumTimeframe(timeframe)
        # 确定蜡烛数量
        compute_window = StructureUtil.calc_compute_window(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING, timeframe=tf)
        min_w = compute_window.min
        max_w = compute_window.normal
        n_candles = max(min_w, min(max_candle, max_w)) if max_candle is not None else (min_w + max_w) // 2

        # 时间序列
        delta_s = DNEXTS_TIMEFRAME_SECOND_MAP[tf]
        times = [start_time + timedelta(seconds=i * delta_s) for i in range(n_candles)]

        # 分成 5 段浪
        segments = np.array_split(np.arange(n_candles), 5)

        # 动态振幅
        base_amp = start_price * AMP_SCALE[tf]
        amps = [
            base_amp,
            base_amp * 0.6,
            base_amp * 0.8,
            base_amp * 0.5,
            base_amp * 0.7,
        ]

        # 依次计算每浪极值
        p0 = start_price
        highs = [None] * 5
        lows = [None] * 5

        # 1 浪上升
        highs[0] = p0 + amps[0]
        lows[0] = p0
        # 2 浪回撤
        lows[1] = highs[0] - amps[1]
        highs[1] = highs[0]
        # 3 浪再升
        highs[2] = lows[1] + amps[2]
        lows[2] = lows[1]
        # 4 浪再回
        lows[3] = highs[2] - amps[3]
        highs[3] = highs[2]
        # 5 浪最终上
        highs[4] = lows[3] + amps[4]
        lows[4] = lows[3]

        # 生成 open/close
        opens = np.zeros(n_candles)
        closes = np.zeros(n_candles)
        for w in range(5):
            idxs = segments[w]
            if w % 2 == 0:
                # 上涨段
                o = np.linspace(lows[w], highs[w], len(idxs), endpoint=False)
                c = np.linspace(lows[w], highs[w], len(idxs), endpoint=False) + (amps[w] / len(idxs))
            else:
                # 下跌段
                o = np.linspace(highs[w], lows[w], len(idxs), endpoint=False)
                c = np.linspace(highs[w], lows[w], len(idxs), endpoint=False) - (amps[w] / len(idxs))
            opens[idxs] = o
            closes[idxs] = c

        # 生成高低价，加入噪声
        noise = NOISE_SCALE[tf]
        high_arr = np.maximum(opens, closes) * (1 + np.random.rand(n_candles) * noise)
        low_arr = np.minimum(opens, closes) * (1 - np.random.rand(n_candles) * noise)

        df = pd.DataFrame(
            {
                "timestamp": pd.to_datetime(times).astype(np.int64) // 10**6,
                "open": opens,
                "high": high_arr,
                "low": low_arr,
                "close": closes,
            }
        )
        return df
