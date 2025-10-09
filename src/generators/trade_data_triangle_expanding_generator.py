import random
from typing import List, Optional
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

from models.elliott_wave import ElliottWave
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_timeframe import TIMEFRAME_SECOND_MAP, EnumTimeframe
from enums.enum_wave_type import EnumWaveType
from models.job_payload import JobPayload
from options.wave_option_generator5 import WaveOptionGenerator5
from utils.price_util import PriceUtil
from utils.structure_util import StructureUtil
from waves.analyzers.wave_analyzer_corrective3 import WaveAnalyzerCorrective3
from waves.analyzers.wave_analyzer_corrective5 import WaveAnalyzerCorrective5


def generate_wave_segment(start_price, direction, length, volatility=0.02):
    candles = []
    price = start_price
    for _ in range(length):
        change_pct = random.uniform(0.002, volatility)
        if direction == "up":
            open_price = price
            close_price = price * (1 + change_pct)
        else:
            open_price = price
            close_price = price * (1 - change_pct)
        high = max(open_price, close_price) * (1 + random.uniform(0.001, 0.005))
        low = min(open_price, close_price) * (1 - random.uniform(0.001, 0.005))
        candles.append((open_price, high, low, close_price))
        price = close_price
    return candles, close_price


def gross_price_movement(segment):
    if not segment:
        return 0.0
    first_high = segment[0][1]
    first_low = segment[0][2]
    last_high = segment[-1][1]
    last_low = segment[-1][2]
    return max(first_high, last_high) - min(first_low, last_low)


class TradeDataTriangleExpandingGenerator:
    """
    三角形（Triangle）是一种常见的五浪结构，标记为 A-B-C-D-E，方向通常与主趋势相反，属于调整性质的波浪形态。三角形结构运行在两条通道线之间，这两条通道线分别连接浪A 与浪C，以及浪B 与浪D。
    根据通道线的走势，三角形可分为收敛三角形和扩张三角形：
    若通道线逐渐靠拢，则为收敛三角形（CT）；若通道线逐渐张开，则为扩张三角形（ET）。
    """

    @staticmethod
    def generate_valid_elliott_waves_by_market_trend(job_payload: JobPayload) -> Optional[List[ElliottWave]]:
        if EnumMarketTrend.UPTREND == job_payload.market_trend:
            df = TradeDataTriangleExpandingGenerator.generate_uptrend_wave()
        else:
            df = TradeDataTriangleExpandingGenerator.generate_downtrend_wave()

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

    #   📈 牛市中的扩张三角形
    @staticmethod
    def generate_downtrend_wave():

        data = """| timestamp     |      open |      high |      low |     close |    volume |
                | ------------- | --------: | --------: | -------: | --------: | --------: |
                | 1744502400000 |  67200.00 |  69150.99 | 65846.57 |  67200.00 |  12434.51 |
                | 1745107200000 |  67200.00 |  69120.11 | 64820.33 |  66200.00 |  20800.72 |
                | 1745712000000 |  66200.00 |  68050.74 | 64010.28 |  64800.00 |  25611.90 |
                | 1746316800000 |  64800.00 |  67522.16 | 60888.88 |  66000.00 |  29544.63 |1OK下跌
                | 1746921600000 |  67000.00 |  70210.25 | 64222.12 |  69000.00 |  31022.74 |
                | 1747526400000 |  69000.00 |  72055.49 | 65050.13 |  70200.00 |  34155.80 |
                | 1748131200000 |  70200.00 |  74220.37 | 65888.34 |  72500.00 |  37220.25 |
                | 1748736000000 |  72500.00 |  79510.62 | 64850.23 |  76000.00 |  41440.91 |2OK上涨
                | 1749340800000 |  76000.00 |  77210.77 | 63022.54 |  70000.00 |  46620.33 |
                | 1749945600000 |  71000.00 |  73000.22 | 61011.33 |  66010.00 |  51233.44 |
                | 1750550400000 |  70000.00 |  72011.78 | 58822.69 |  70500.00 |  52888.12 |
                | 1751155200000 |  60500.00 |  64520.44 | 57050.42 |  64400.00 |  55220.61 |3OK下跌
                | 1751760000000 |  60600.00 |  65511.16 | 57020.77 |  63000.00 |  58211.03 |12
                | 1752364800000 |  79000.00 |  80522.49 | 76044.25 |  80100.00 |  62044.26 |
                | 1752969600000 |  81000.00 |  84050.74 | 70011.39 |  83600.00 |  66400.55 |
                | 1753574400000 |  86000.00 |  86555.62 | 77550.25 |  86000.00 |  70844.19 |4上涨
                | 1754179200000 |  76000.00 |  80555.77 | 65000.16 |  65510.00 |  76022.88 |16
                | 1754784000000 |  75000.00 |  75222.88 | 63044.55 |  63100.00 |  81210.17 |
                | 1755388800000 |  70000.00 |  70555.11 | 60200.28 |  61000.00 |  85644.52 |
                | 1755993600000 |  60000.00 |  65999.49 | 57522.17 |  57600.00 |  90233.61 |
                | 1756598400000 |  58500.00 |  60222.25 | 55033.61 |  55100.00 |  94810.75 |
                | 1757203200000 |  54000.00 |  55500.37 | 54000.00 |  54200.00 | 100555.20 |"""
        return PriceUtil.read_tsohlcv(data=data)

    #   📉 熊市中的收敛三角形
    @staticmethod
    def generate_uptrend_wave():
        data = """| timestamp     |    open |    high |    low |   close |  volume |
| ------------- | -------: | -------: | -----: | -------: | -------: |
| 1744502400000 | 32250.00 | 32715.20 | 32157.10 | 32500.00 | 11984.33 |
| 1744574400000 | 32500.00 | 33169.18 | 32446.71 | 32750.00 | 12543.42 |
| 1744646400000 | 32750.00 | 33470.51 | 32685.35 | 33000.00 | 12943.45 |
| 1744718400000 | 33000.00 | 33816.42 | 32979.90 | 33250.00 | 13511.47 |
| 1744790400000 | 33250.00 | 33952.25 | 33145.30 | 33500.00 | 13862.13 |
| 1744862400000 | 33500.00 | 34158.41 | 33453.46 | 33750.00 | 14364.02 | 1浪上涨
| 1744934400000 | 33750.00 | 33810.18 | 33006.87 | 33393.33 | 16670.68 |
| 1745006400000 | 33393.33 | 33473.23 | 32393.31 | 33036.67 | 17021.92 |
| 1745078400000 | 33036.67 | 33080.95 | 31927.60 | 32680.00 | 17645.77 |
| 1745150400000 | 32680.00 | 32700.49 | 31583.24 | 32323.33 | 18014.05 |
| 1745222400000 | 32323.33 | 32364.85 | 31289.02 | 31966.67 | 18593.06 |
| 1745294400000 | 31966.67 | 32014.74 | 31129.30 | 31610.00 | 19004.49 | 2浪下跌（总量≈2680.88）
| 1745366400000 | 31610.00 | 32730.28 | 31591.58 | 32193.33 | 21019.43 |
| 1745438400000 | 32193.33 | 33714.53 | 32149.63 | 32776.67 | 21433.92 |
| 1745510400000 | 32776.67 | 34508.97 | 32709.21 | 33360.00 | 22193.93 |
| 1745582400000 | 33360.00 | 35143.11 | 33291.67 | 33943.33 | 22628.49 |
| 1745654400000 | 33943.33 | 35625.75 | 33892.04 | 34526.67 | 22970.56 |
| 1745726400000 | 34526.67 | 35886.72 | 34411.15 | 35110.00 | 23576.30 | 3浪上涨（总量≈4295.14）
| 1745798400000 | 35110.00 | 35176.89 | 33022.68 | 34060.00 | 25530.42 |
| 1745870400000 | 34060.00 | 34132.89 | 31233.47 | 33010.00 | 25908.21 |
| 1745942400000 | 33010.00 | 33126.95 | 29791.89 | 31960.00 | 26633.16 |
| 1746014400000 | 31960.00 | 31981.14 | 28642.74 | 30910.00 | 27154.05 |
| 1746086400000 | 30910.00 | 30980.29 | 27837.89 | 29860.00 | 27696.82 |
| 1746158400000 | 29860.00 | 29927.04 | 27371.82 | 28810.00 | 27891.70 | 4浪下跌（总量≈7805.07）
| 1746230400000 | 28810.00 | 31416.04 | 28723.16 | 30126.67 | 29821.42 |
| 1746302400000 | 30126.67 | 33581.47 | 30033.42 | 31443.33 | 30345.47 |
| 1746374400000 | 31443.33 | 35408.43 | 31338.31 | 32760.00 | 30923.37 |
| 1746446400000 | 32760.00 | 36852.75 | 32641.93 | 34076.67 | 31532.31 |
| 1746518400000 | 34076.67 | 37845.42 | 33968.10 | 35393.33 | 32019.78 |
| 1746590400000 | 35393.33 | 38492.45 | 35283.71 | 36710.00 | 32641.69 | 5浪上涨（总量≈9769.29）"""

        return PriceUtil.read_tsohlcv(data=data)

    @staticmethod
    def generate_valid_elliott_waves(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe=EnumTimeframe.ONE_WEEK.value
    ) -> Optional[List[ElliottWave]]:
        """
        模拟生成 ElliottWave
        """

        #   生成模拟数据
        df: pd.DataFrame = TradeDataTriangleExpandingGenerator.generate_valid_wave_df(
            start_price=start_price, start_time=start_time, max_candle=max_candle, timeframe=timeframe
        )

        #   generates WaveOption up to [15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=15)
        wa = WaveAnalyzerCorrective3(df=df, wave_type=EnumWaveType.TRIANGLE_EXPANDING, timeframe=timeframe)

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
            elliott_wave = wa.find_corrective_abcde_wave(wave_option_values=wave_option.values)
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
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe="1d", max_retries=5
    ) -> pd.DataFrame:
        """
        生成扩张三角形(ET)的5浪结构数据
        A-B-C-D-E浪结构，价格波动幅度递增
        增加重试机制确保稳定性
        """
        for attempt in range(max_retries):
            try:
                # 1. 验证并调整蜡烛数量
                tf = EnumTimeframe(timeframe)
                min_candles, max_candles = StructureUtil.get_safe_candle_range(
                    wave_type=EnumWaveType.TRIANGLE_EXPANDING, timeframe=tf
                )
                total_candles = min(max(max_candle, min_candles), max_candles)

                # 2. 分配蜡烛给5个子浪 (A-B-C-D-E)
                candles_per_wave = TradeDataTriangleExpandingGenerator.distribute_candles(total_candles)

                # 3. 生成符合ET规则的波浪幅度
                wave_ranges = TradeDataTriangleExpandingGenerator.generate_wave_ranges(start_price)

                # 4. 生成价格序列
                candles = []
                current_price = start_price
                current_time = start_time
                timeframe_sec = TIMEFRAME_SECOND_MAP[timeframe]

                # 波浪方向: A(跌), B(涨), C(跌), D(涨), E(跌)
                directions = [-1, 1, -1, 1, -1]

                # 存储每个波浪的详细信息用于验证
                wave_info = []

                for i in range(5):
                    wave_candles, wave_data = TradeDataTriangleExpandingGenerator.generate_single_wave(
                        current_price,
                        wave_ranges[i],
                        directions[i],
                        candles_per_wave[i],
                        current_time,
                        timeframe_sec,
                        timeframe,
                    )

                    candles.extend(wave_candles)
                    wave_info.append(wave_data)

                    # 更新当前价格和时间
                    current_price = wave_candles[-1]["close"]
                    # 确保时间戳连续递增
                    current_time = candles[-1]["timestamp_obj"] + timedelta(seconds=timeframe_sec)

                # 5. 验证生成的波浪是否符合ET规则
                if TradeDataTriangleExpandingGenerator.validate_waves(wave_info, wave_ranges, directions):
                    df = pd.DataFrame(candles)
                    if "timestamp" not in df.columns:
                        raise ValueError("时间戳列在DataFrame中缺失")

                    # 添加波浪标签用于可视化
                    df["wave"] = ""
                    start_idx = 0
                    for i, count in enumerate(candles_per_wave):
                        df.iloc[start_idx : start_idx + count, df.columns.get_loc("wave")] = chr(65 + i)  # A, B, C, D, E
                        start_idx += count

                    return df

            except AssertionError as e:
                print(f"尝试 {attempt+1}/{max_retries} 失败: {str(e)}")
                if attempt == max_retries - 1:
                    raise RuntimeError(f"无法生成有效的波浪数据，达到最大尝试次数 {max_retries}")

        return pd.DataFrame()  # 返回空DataFrame表示失败

    @staticmethod
    def distribute_candles(total_candles):
        """分配蜡烛给5个浪，每个浪至少2根蜡烛"""
        base = total_candles // 5
        remainder = total_candles % 5
        distribution = [base] * 5

        # 确保每个浪至少有2根蜡烛
        if base < 2:
            distribution = [2] * 5
            remainder = total_candles - 10
            if remainder > 0:
                for i in range(remainder):
                    distribution[i % 5] += 1
        else:
            # 分配剩余蜡烛
            for i in range(remainder):
                distribution[i] += 1

        # 调整分布使中间浪(C,D)蜡烛数更多
        distribution[2] += 1  # C浪增加1根
        distribution[3] += 1  # D浪增加1根
        distribution[0] = max(2, distribution[0] - 1)  # A浪减少1根
        distribution[4] = max(2, distribution[4] - 1)  # E浪减少1根

        return distribution

    @staticmethod
    def generate_wave_ranges(start_price):
        """生成符合扩张三角形规则的波浪幅度"""
        # 基础波动幅度 (基于起始价格)
        base_range = start_price * 0.005  # 0.5%波动，更稳定

        # 生成递增的幅度序列
        ranges = [base_range * (1.0 + 0.25 * i) for i in range(5)]  # 减少递增幅度

        # 调整以满足ET特定规则
        # 规则1: C浪 >= D浪的50% 且 < D浪
        ranges[2] = max(ranges[1] * 1.2, min(ranges[3] * 0.95, ranges[3] * 0.6))

        # 规则2: B浪 >= C浪的50% 且 < C浪
        ranges[1] = max(ranges[0] * 1.2, min(ranges[2] * 0.95, ranges[2] * 0.6))

        # 规则3: D浪 >= E浪的50% 且 E浪 > D浪
        ranges[4] = ranges[3] * 1.3  # E浪 > D浪，减少幅度
        ranges[3] = max(ranges[2] * 1.2, ranges[4] * 0.6)  # D浪 >= E浪的50%

        # 最终验证所有规则
        assert ranges[1] < ranges[2], "B浪应小于C浪"
        assert ranges[2] < ranges[3], "C浪应小于D浪"
        assert ranges[3] < ranges[4], "D浪应小于E浪"
        assert ranges[2] >= ranges[3] * 0.5, "C浪应>=D浪的50%"
        assert ranges[1] >= ranges[2] * 0.5, "B浪应>=C浪的50%"
        assert ranges[3] >= ranges[4] * 0.5, "D浪应>=E浪的50%"

        return ranges

    @staticmethod
    def generate_single_wave(start_price, wave_range, direction, num_candles, start_time, timeframe_sec, timeframe):
        """生成单个波浪的价格序列"""
        # 根据时间框架调整波动率 - 短时间框架波动率更低
        if timeframe in ["1m", "5m", "15m", "30m", "1h"]:
            volatility_factor = 0.03  # 短时间框架波动率更低
        else:
            volatility_factor = 0.05

        volatility = wave_range * volatility_factor

        # 尝试生成波浪，最多尝试3次
        for attempt in range(3):
            candles = []
            current_time = start_time
            end_price = start_price + direction * wave_range

            # 生成价格路径 (带随机波动)
            price_path = np.linspace(start_price, end_price, num_candles)

            # 存储波浪的极值
            wave_high = -np.inf
            wave_low = np.inf

            for i in range(num_candles):
                # 基本价格水平
                base_price = price_path[i]

                # 生成OHLC - 更稳定的方法
                if i == 0:
                    open_price = start_price
                else:
                    open_price = candles[-1]["close"]

                # 收盘价更接近趋势方向
                trend_strength = min(0.9, 0.3 + i / (num_candles - 1) * 0.6)  # 趋势强度随时间增加
                close_price = base_price + direction * random.uniform(0.5, 1.0) * volatility * trend_strength

                # 确保趋势方向正确
                if direction > 0:  # 上涨浪
                    high_price = max(open_price, close_price) + random.uniform(0, volatility * 0.5)
                    low_price = min(open_price, close_price) - random.uniform(0, volatility * 0.3)
                else:  # 下跌浪
                    high_price = max(open_price, close_price) + random.uniform(0, volatility * 0.3)
                    low_price = min(open_price, close_price) - random.uniform(0, volatility * 0.5)

                # 确保价格不出现负值
                low_price = max(low_price, 0.8 * start_price)
                high_price = min(high_price, 1.2 * start_price)

                # 更新波浪极值
                wave_high = max(wave_high, high_price)
                wave_low = min(wave_low, low_price)

                # 添加时间戳 (精确到毫秒)
                ts_object_with_ms = current_time + timedelta(milliseconds=random.randint(0, 999))

                candle = {
                    "timestamp_obj": ts_object_with_ms,
                    "timestamp": int(ts_object_with_ms.timestamp() * 1000),
                    "open": open_price,
                    "high": high_price,
                    "low": low_price,
                    "close": close_price,
                }

                candles.append(candle)
                # 更新时间为下一个蜡烛的开始时间
                current_time += timedelta(seconds=timeframe_sec)

            # 计算实际波浪幅度
            actual_range = abs(wave_high - wave_low)

            # 检查实际幅度是否在目标范围内 (允许±15%误差)
            if abs(actual_range - wave_range) < wave_range * 0.15:
                # 返回蜡烛数据及波浪信息
                wave_data = {
                    "start_price": start_price,
                    "end_price": end_price,
                    "target_range": wave_range,
                    "actual_range": actual_range,
                    "wave_high": wave_high,
                    "wave_low": wave_low,
                }
                return candles, wave_data

        # 如果3次尝试都失败，使用最后生成的数据
        wave_data = {
            "start_price": start_price,
            "end_price": end_price,
            "target_range": wave_range,
            "actual_range": actual_range,
            "wave_high": wave_high,
            "wave_low": wave_low,
        }
        return candles, wave_data

    @staticmethod
    def validate_waves(wave_info, wave_ranges, directions):
        """验证生成的波浪是否符合扩张三角形规则"""
        # 1. 验证每个波浪的实际幅度接近目标幅度
        for i, info in enumerate(wave_info):
            if abs(info["actual_range"] - wave_ranges[i]) > wave_ranges[i] * 0.2:
                raise AssertionError(
                    f"波浪 {chr(65+i)} 实际幅度 {info['actual_range']:.2f} 与目标 {wave_ranges[i]:.2f} 相差过大"
                )

        # 2. 验证波浪幅度递增
        actual_ranges = [info["actual_range"] for info in wave_info]
        if not (actual_ranges[0] < actual_ranges[1] < actual_ranges[2] < actual_ranges[3] < actual_ranges[4]):
            raise AssertionError("波浪幅度未形成递增模式")

        # 3. 验证特定规则
        # 规则1: C浪 >= D浪的50% 且 < D浪
        if not (actual_ranges[2] >= actual_ranges[3] * 0.5 and actual_ranges[2] < actual_ranges[3]):
            raise AssertionError(
                f"规则1失败: C浪幅度 {actual_ranges[2]:.2f} 应 >= D浪的50%({actual_ranges[3]*0.5:.2f}) 且 < D浪 {actual_ranges[3]:.2f}"
            )

        # 规则2: B浪 >= C浪的50% 且 < C浪
        if not (actual_ranges[1] >= actual_ranges[2] * 0.5 and actual_ranges[1] < actual_ranges[2]):
            raise AssertionError(
                f"规则2失败: B浪幅度 {actual_ranges[1]:.2f} 应 >= C浪的50%({actual_ranges[2]*0.5:.2f}) 且 < C浪 {actual_ranges[2]:.2f}"
            )

        # 规则3: D浪 >= E浪的50% 且 E浪 > D浪
        if not (actual_ranges[3] >= actual_ranges[4] * 0.5 and actual_ranges[4] > actual_ranges[3]):
            raise AssertionError(
                f"规则3失败: D浪幅度 {actual_ranges[3]:.2f} 应 >= E浪的50%({actual_ranges[4]*0.5:.2f}) 且 E浪 {actual_ranges[4]:.2f} > D浪"
            )

        return True
