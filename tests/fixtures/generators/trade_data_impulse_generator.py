from typing import List
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

from models.elliott_wave import ElliottWave
from dnextsutils.enums import DNEXTS_TIMEFRAME_SECOND_MAP, DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from options.wave_option_generator5 import WaveOptionGenerator5
from rules.conditions.impulse_rule import ImpulseRule
from tests.fixtures.generators.generator_validation import filter_valid_waves
from utils.structure_util import StructureUtil
from waves.analyzers.wave_analyzer_motive import WaveAnalyzerMotive


class TradeDataImpulseGenerator:

    @staticmethod
    def generate_valid_elliott_waves(
        job_payload: JobPayload,
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        max_candle=200,
        timeframe=DNextsEnumTimeframe.one_week.value,
    ) -> List[ElliottWave]:
        """
        模拟生成 ElliottWave
        """

        #   生成模拟数据
        df: pd.DataFrame = TradeDataImpulseGenerator.generate_deterministic_valid_wave_df(
            start_time=start_time,
            timeframe=timeframe,
        )

        #   生成五段结构推动波（Impulse）12345 的参数组合
        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=15)
        wa = WaveAnalyzerMotive(df=df, job_payload=job_payload)

        #
        #   will run up to 579,195 combinations.
        #   loop over all combinations of wave options [i,j,k,l,m] for impulsive waves sorted from small, e.g.  [0,1,...] to
        #   large e.g. [3,2, ...]
        #
        candidate_waves = []  #   analyzer candidates; final return is rule-verified.
        for wave_option in wave_option_gen.sorted_options:
            #
            #   option : WaveOption = [0, 0, 0, 0, 0]
            #   to find 1,2,3,4,5 waves
            #
            elliott_wave = wa.find_motive_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            candidate_waves.append(elliott_wave)

        return filter_valid_waves(waves=candidate_waves, job_payload=job_payload, wave_rule=ImpulseRule())

    @staticmethod
    def generate_deterministic_valid_wave_df(start_time: datetime = datetime(2022, 1, 1), timeframe: str = "1w") -> pd.DataFrame:
        tf = DNextsEnumTimeframe(timeframe)
        period_sec = DNEXTS_TIMEFRAME_SECOND_MAP[tf]
        start_timestamp = int(start_time.timestamp() * 1000)

        prices = [
            (100, 101, 90, 100),
            (100, 110, 99, 109),
            (109, 120, 108, 119),
            (119, 130, 118, 129),
            (129, 128, 125, 126),
            (126, 126, 120, 121),
            (121, 122, 115, 116),
            (116, 140, 116, 139),
            (139, 160, 138, 159),
            (159, 180, 158, 179),
            (179, 175, 170, 171),
            (171, 170, 160, 161),
            (161, 162, 155, 156),
            (156, 170, 156, 169),
            (169, 190, 168, 189),
            (189, 200, 188, 199),
        ]

        return pd.DataFrame(
            [
                {
                    "timestamp": start_timestamp + i * period_sec * 1000,
                    "open": float(open_price),
                    "high": float(high),
                    "low": float(low),
                    "close": float(close),
                    "timeframe": tf.value,
                }
                for i, (open_price, high, low, close) in enumerate(prices)
            ]
        )

    @staticmethod
    def generate_valid_wave_df(
        start_price: float = 20000.0, start_time: datetime = datetime(2022, 1, 1), max_candle: int = 200, timeframe: str = "1d"
    ) -> pd.DataFrame:
        np.random.seed(42)
        # 转换 timeframe
        tf = DNextsEnumTimeframe(timeframe)
        period_sec = DNEXTS_TIMEFRAME_SECOND_MAP[tf]
        compute_window = StructureUtil.calc_compute_window(wave_type=DNextsEnumWaveType.IMPULSE, timeframe=tf)
        win_min = compute_window.min
        win_max = compute_window.normal

        # 确定蜡烛数量：确保至少 win_min，且不超 win_max；max_candle 可用作上限
        if max_candle < win_min:
            n_candles = win_min
        else:
            n_candles = np.random.randint(win_min, min(win_max, max_candle) + 1)

        # 按 5 段分配 candles，平均并分配余数
        base = n_candles // 5
        rem = n_candles % 5
        seg_counts = [base + 1 if i < rem else base for i in range(5)]

        # 五浪振幅（参考 BTC 波动）
        amps = [0.05, -0.038, 0.08, -0.025, 0.05]
        price = start_price
        data = []
        current_time = start_time

        for cnt, amp in zip(seg_counts, amps):
            end_price = price * (1 + amp)
            # 生成收盘价
            closes = np.linspace(price, end_price, cnt)
            opens = np.concatenate([[price], closes[:-1]])
            # 轻微随机噪声，保证高低无显著交叉
            highs = np.maximum(opens, closes) * (1 + np.random.rand(cnt) * 0.001)
            lows = np.minimum(opens, closes) * (1 - np.random.rand(cnt) * 0.001)

            for _open, _high, _low, _close in zip(opens, highs, lows, closes):
                ts = int(current_time.timestamp() * 1000)
                data.append(
                    {
                        "timestamp": ts,
                        "open": float(_open),
                        "high": float(_high),
                        "low": float(_low),
                        "close": float(_close),
                        "timeframe": timeframe,
                    }
                )
                current_time += timedelta(seconds=period_sec)

            price = end_price

        df = pd.DataFrame(data)

        # 验证 Wave1,2,4 不重叠约束
        idx1_end = seg_counts[0]
        idx2_end = idx1_end + seg_counts[1]
        idx4_start = sum(seg_counts[:3])
        idx4_end = idx4_start + seg_counts[3]

        w1 = df.iloc[:idx1_end]
        w2 = df.iloc[idx1_end:idx2_end]
        w4 = df.iloc[idx4_start:idx4_end]

        cond1 = (w4["low"].min() > w1["high"].max()) or (w1["low"].min() > w4["high"].max())
        cond2 = (w4["low"].min() > w2["high"].max()) or (w2["low"].min() > w4["high"].max())

        if not (cond1 and cond2):
            print(f"Warning: Wave1,2,4 overlap constraint not satisfied for {timeframe} with {n_candles} candles.")

        return df
