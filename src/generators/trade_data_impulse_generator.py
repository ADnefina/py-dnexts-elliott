from typing import List, Optional
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

from models.elliott_wave import ElliottWave
from enums.enum_timeframe import TIMEFRAME_SECOND_MAP, EnumTimeframe
from enums.enum_wave_type import EnumWaveType
from models.job_payload import JobPayload
from options.wave_option_generator5 import WaveOptionGenerator5
from services.data.pg_price_service import PgPriceService
from utils.datetime_util import DatetimeUtil
from utils.structure_util import StructureUtil
from waves.analyzers.wave_analyzer_motive import WaveAnalyzerMotive


class TradeDataImpulseGenerator:

    @staticmethod
    def generate_valid_elliott_waves(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe=EnumTimeframe.ONE_WEEK.value
    ) -> Optional[List[ElliottWave]]:
        """
        模拟生成 ElliottWave
        """

        #   生成模拟数据
        df: pd.DataFrame = TradeDataImpulseGenerator.generate_valid_wave_df(
            start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        )

        #   生成五段结构推动波（Impulse）12345 的参数组合
        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=15)
        wa = WaveAnalyzerMotive(df=df, wave_type=EnumWaveType.IMPULSE, timeframe=timeframe)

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
            elliott_wave = wa.find_motive_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            if elliott_wave not in unique_set:
                unique_set.add(elliott_wave)

        if len(unique_set) > 0:
            return list(unique_set)
        else:
            return None

    @staticmethod
    def generate_valid_wave_df(
        start_price: float = 20000.0, start_time: datetime = datetime(2022, 1, 1), max_candle: int = 200, timeframe: str = "1d"
    ) -> pd.DataFrame:
        # 转换 timeframe
        tf = EnumTimeframe(timeframe)
        period_sec = TIMEFRAME_SECOND_MAP[tf]
        win_min, win_max = StructureUtil.get_safe_candle_range(wave_type=EnumWaveType.IMPULSE, timeframe=tf)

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

    @staticmethod
    def generate_valid_elliott_waves_from_db(job_payload: JobPayload) -> Optional[List[ElliottWave]]:
        """
        模拟生成 ElliottWave
        """

        #   生成模拟数据
        df: pd.DataFrame = TradeDataImpulseGenerator.load_wave_df_from_db()

        #   生成五段结构推动波（Impulse）12345 的参数组合
        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=15)
        wa = WaveAnalyzerMotive(df=df, job_payload=job_payload)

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
            elliott_wave = wa.find_motive_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            if elliott_wave not in unique_set:
                unique_set.add(elliott_wave)

        if len(unique_set) > 0:
            return list(unique_set)
        else:
            return None

    @staticmethod
    def load_wave_df_from_db():

        # scan_symbol = YmlConfigUtil.load_string("scan.data_frame.symbol", "")
        # scan_exchange = YmlConfigUtil.load_string("scan.data_frame.exchange", "binance")
        # timeframe = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe", EnumTimeframe.ONE_WEEK))
        # timeframe_stop = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe_stop", EnumTimeframe.ONE_HOUR))

        job_payload = JobPayload(
            symbol="BTC/USDT",
            exchange="binance",
            timeframe=EnumTimeframe.ONE_WEEK,
            timeframe_stop=EnumTimeframe.FOUR_HOURS,
            skip=9,
            timestamp_start=DatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
            timestamp_end=DatetimeUtil.iso_to_timestamp("2025-00-01 00:00:00"),
        )
        price_service = PgPriceService()
        df = price_service.query_dataframe(
            symbol=job_payload.symbol,
            exchange=job_payload.exchange,
            timeframe=job_payload.timeframe,
            timestamp_start=job_payload.timestamp_start,
            timestamp_end=job_payload.timestamp_end,
            offset=0,
            limit=10000,
        )
        return df
