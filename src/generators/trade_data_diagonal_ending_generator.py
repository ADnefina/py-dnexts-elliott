import json
import os
from typing import List, Optional
from datetime import datetime, timedelta
import random
import pandas as pd

from models.elliott_wave import ElliottWave
from enums.enum_timeframe import TIMEFRAME_SECOND_MAP, EnumTimeframe
from models.job_payload import JobPayload
from options.wave_option_generator5 import WaveOptionGenerator5
from services.data.pg_price_service import PgPriceService
from utils.datetime_util import DatetimeUtil
from waves.analyzers.wave_analyzer_motive import WaveAnalyzerMotive


class TradeDataDiagonalEndingGenerator:

    @staticmethod
    def generate_valid_elliott_waves_with_cache(job_payload: JobPayload) -> Optional[List[ElliottWave]]:
        #
        json_filename = "src/generators/trade_data_diagonal_ending.json.tmp"
        elliott_waves: List[ElliottWave] = None
        #   从磁盘装载
        if os.path.exists(json_filename) and os.path.getsize(json_filename) > 0:
            with open(json_filename, "r", encoding="utf-8") as f:
                json_list = json.load(f)
            # 转回对象数组
            if isinstance(json_list, list) and len(json_list) > 0:
                elliott_waves = [ElliottWave.from_json(json.dumps(item)) for item in json_list]

        #
        if not isinstance(elliott_waves, list) or 0 == len(elliott_waves):
            #   开始构建
            # LogUtil.debug(f"will generate valid elliott wave patterns using the timeframe={timeframe}")
            elliott_waves = TradeDataDiagonalEndingGenerator.generate_valid_elliott_waves(job_payload=job_payload)
            # assert elliott_waves is not None, f"[test_geometries]failed to generate_valid_elliott_waves"
            # assert len(elliott_waves) > 0

            # #   通过规则验证过滤一部分
            # verified_elliott_wave_set = set()
            # elliott_wave: ElliottWave
            # for elliott_wave in elliott_waves:
            #     up_diagonal_leading_rule = DiagonalLeadingRule()
            #     validator = RuleValidator(elliott_wave)
            #     err, validation_passed = validator.check_rule(up_diagonal_leading_rule)
            #     if validation_passed and elliott_wave not in verified_elliott_wave_set:
            #         verified_elliott_wave_set.add(elliott_wave)
            # elliott_waves = list(verified_elliott_wave_set)
            # assert len(elliott_waves) > 0

            # 保存到磁盘
            if len(elliott_waves) > 0:
                with open(json_filename, "w", encoding="utf-8") as f:
                    json_list = []
                    for obj in elliott_waves:
                        json_str = obj.to_json()
                        if json_str is not None:
                            json_list.append(json.loads(json_str))
                    # 写入文件
                    json.dump(json_list, f, ensure_ascii=False, indent=4)

        #
        return elliott_waves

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
        #   生成模拟数据
        # df: pd.DataFrame = TradeDataDiagonalEndingGenerator.generate_valid_wave_df(
        #     start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        # )
        # timeframe = EnumTimeframe.ONE_DAY
        df: pd.DataFrame = TradeDataDiagonalEndingGenerator.load_wave_df_from_db()

        #   生成五段结构推动波（Impulse）12345 的参数组合
        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=15)
        wa = WaveAnalyzerMotive(df=df, job_payload=job_payload)

        #
        #   will run up to 579,195 combinations.
        #   loop over all combinations of wave options [i,j,k,l,m] for impulsive waves sorted from small, e.g.  [0,1,...] to
        #   large e.g. [3,2, ...]
        #
        unique_elliott_wave_set = set()  #   这个 set 主要是用于除重
        for wave_option in wave_option_gen.sorted_options:
            #
            #   option : WaveOption = [0, 0, 0, 0, 0]
            #   to find 1,2,3,4,5 waves
            #
            elliott_wave = wa.find_motive_wave(wave_option_values=wave_option.values)
            if not elliott_wave:
                continue

            if elliott_wave not in unique_elliott_wave_set:
                unique_elliott_wave_set.add(elliott_wave)

        if len(unique_elliott_wave_set) > 0:
            return list(unique_elliott_wave_set)

        #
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
            timeframe=EnumTimeframe.ONE_DAY,
            timeframe_stop=EnumTimeframe.FOUR_HOURS,
            skip=9,
            timestamp_start=DatetimeUtil.iso_to_timestamp("2025-04-07 00:00:00"),
            timestamp_end=DatetimeUtil.iso_to_timestamp("2025-08-22 00:00:00"),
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

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe="1d"
    ) -> pd.DataFrame:

        def generate_candle(datetime_obj: datetime, open_p, high_p, low_p, close_p, wave_id):
            #   将 timestamp 时间对象转换为以秒为单位的 Unix 时间戳，并保留到小数点后三位（毫秒级）
            ms_timestamp = int(datetime_obj.timestamp() * 1000)
            return {
                # "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                "timestamp": ms_timestamp,
                "open": round(open_p, 2),
                "high": round(high_p, 2),
                "low": round(low_p, 2),
                "close": round(close_p, 2),
                "wave_id": wave_id,
            }

        def get_gross_price_movement(wave):
            h1, h2 = wave[0]["high"], wave[-1]["high"]
            l1, l2 = wave[0]["low"], wave[-1]["low"]
            return abs(max(h1, h2) - min(l1, l2))

        def get_wave_length(wave):
            highs = [c["high"] for c in wave]
            lows = [c["low"] for c in wave]
            return abs(max(highs) - min(lows))

        seconds_per_candle = TIMEFRAME_SECOND_MAP[timeframe]
        ms_delta = timedelta(seconds=seconds_per_candle)

        current_time = start_time
        current_price = start_price
        wave_lengths = [max(2, max_candle // 10)] * 5
        wave_amplitudes = [0.05, -0.03, 0.04, -0.025, 0.02]  # 初始幅度

        waves = []

        # Step 1: Generate waves 1-4
        for wave_id in range(1, 5):
            candles = []
            amp = wave_amplitudes[wave_id - 1]
            length = wave_lengths[wave_id - 1]

            for i in range(length):
                open_p = current_price
                delta = amp * current_price * (1 - i / length)
                close_p = open_p + delta * random.uniform(0.9, 1.1)
                high_p = max(open_p, close_p) + abs(delta) * random.uniform(0.1, 0.3)
                low_p = min(open_p, close_p) - abs(delta) * random.uniform(0.1, 0.3)

                candle = generate_candle(current_time, open_p, high_p, low_p, close_p, wave_id)
                candles.append(candle)
                current_price = close_p
                current_time += ms_delta

            waves.append(candles)

        # Step 2: Compute required gross movement for Wave 5
        wave4 = waves[3]
        wave4_gross = get_gross_price_movement(wave4)
        target_wave5_gross = wave4_gross * 0.8

        # Step 3: Generate Wave 5 to satisfy gross >= 80% of Wave 4
        candles = []
        wave_id = 5
        length = wave_lengths[4]
        delta_price = target_wave5_gross / length * 1.2  # 预留波动空间
        amp = delta_price / current_price

        for i in range(length):
            open_p = current_price
            delta = amp * current_price
            close_p = open_p + delta * random.uniform(0.9, 1.1)
            high_p = max(open_p, close_p) + abs(delta) * random.uniform(0.1, 0.3)
            low_p = min(open_p, close_p) - abs(delta) * random.uniform(0.1, 0.3)

            candle = generate_candle(current_time, open_p, high_p, low_p, close_p, wave_id)
            candles.append(candle)
            current_price = close_p
            current_time += ms_delta

        waves.append(candles)

        # Step 4: Post-adjust Wave 3 if needed
        wave1_len = get_wave_length(waves[0])
        wave3_len = get_wave_length(waves[2])
        wave5_len = get_wave_length(waves[4])

        if wave3_len <= wave1_len and wave3_len <= wave5_len:
            # 强制放大 Wave 3
            for i in range(len(waves[2])):
                delta = 0.02 * (i + 1)
                waves[2][i]["high"] += delta
                waves[2][i]["low"] -= delta
                waves[2][i]["close"] += delta * 0.5
                waves[2][i]["open"] += delta * 0.5

        # 合并所有数据
        all_candles = [c for wave in waves for c in wave]
        return pd.DataFrame(all_candles).reset_index(drop=True)
