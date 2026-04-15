import random
from typing import List
from datetime import datetime, timedelta
import pandas as pd

from models.elliott_wave import ElliottWave
from dnextsutils import TIMEFRAME_SECOND_MAP, EnumTimeframe
from enums.enum_wave_type import EnumWaveType
from models.job_payload import JobPayload
from options.wave_option_generator3 import WaveOptionGenerator3
from rules.conditions.flat_rule import FlatRule
from tests.fixtures.generators.generator_validation import filter_valid_waves
from utils.structure_util import StructureUtil
from waves.analyzers.wave_analyzer_corrective3 import WaveAnalyzerCorrective3


class TradeDataFlatGenerator:
    """
    平台形（Flat）是一种标记为 A-B-C 的三浪结构，整体走势通常呈横向整理。它属于调整形态，方向与主趋势相反，是艾略特波浪理论中非常常见的一种三浪模式。

    """

    @staticmethod
    def generate_downtrend_elliott_waves(
        job_payload: JobPayload,
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        max_candle=40,
    ) -> List[ElliottWave]:
        """
        模拟生成 ElliottWave
        """

        #   生成模拟数据
        df: pd.DataFrame = TradeDataFlatGenerator.generate_downtrend_wave_df(
            start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=job_payload.timeframe
        )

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
            #   to find A-B-C waves
            #
            elliott_wave = wa.find_corrective3_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            candidate_waves.append(elliott_wave)

        return filter_valid_waves(waves=candidate_waves, job_payload=job_payload, wave_rule=FlatRule())

    @staticmethod
    def generate_downtrend_wave_df(
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        max_candle=40,
        timeframe="1d",
    ) -> pd.DataFrame:

        step = TIMEFRAME_SECOND_MAP[timeframe]
        tf = EnumTimeframe(timeframe)
        win_size_map = StructureUtil.get_safe_candle_range(wave_type=EnumWaveType.FLAT, timeframe=tf)
        # if timeframe not in win_size_map:
        #     raise ValueError(f"Invalid timeframe: {timeframe}")

        min_candle, max_candle_range = win_size_map
        candles = min(max_candle, max_candle_range)

        # 平台型规则：A（下跌），B（至少70%的回撤），C（再次下跌，略破A）
        len_a = candles // 3
        len_b = candles // 3
        len_c = candles - len_a - len_b

        def generate_segment(start_price, length, total_pct_change, direction):
            prices = []
            segment_price = start_price
            step_pct = total_pct_change / length
            for _ in range(length):
                change = segment_price * step_pct * (0.9 + 0.2 * random.random())  # 稍加扰动
                if direction == "down":
                    segment_price -= change
                else:
                    segment_price += change
                high = segment_price * (1 + random.uniform(0.002, 0.01))
                low = segment_price * (1 - random.uniform(0.002, 0.01))
                open_ = segment_price * (1 + random.uniform(-0.01, 0.01))
                close = segment_price
                prices.append((open_, high, low, close))
            return prices, segment_price

        # A浪：下跌 15%
        prices_a, price_a_end = generate_segment(start_price, len_a, 0.15, "down")
        # B浪：回调 80%
        retrace_b = (start_price - price_a_end) * 0.8
        prices_b, price_b_end = generate_segment(price_a_end, len_b, retrace_b / price_a_end, "up")
        # C浪：跌破A底部一点，约为总幅度 16%
        prices_c, _ = generate_segment(price_b_end, len_c, 0.16, "down")

        all_prices = prices_a + prices_b + prices_c
        timestamps = [int((start_time + timedelta(seconds=i * step)).timestamp() * 1000) for i in range(len(all_prices))]

        df = pd.DataFrame(all_prices, columns=["open", "high", "low", "close"])
        df["timestamp"] = timestamps
        return df
