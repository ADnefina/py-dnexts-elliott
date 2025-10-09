import pandas as pd
import numpy as np

from enums.enum_market_trend import EnumMarketTrend
from enums.enum_timeframe import EnumTimeframe
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType
from models.job_payload import JobPayload
from waves.analyzers.wave_analyzer import WaveAnalyzer


def __generate_df():
    # 设置行数
    n = 10

    # 生成示例 OHLC 数据
    np.random.seed(42)  # 为了可复现
    open_prices = np.random.uniform(100, 200, size=n)
    high_prices = open_prices + np.random.uniform(0, 10, size=n)
    low_prices = open_prices - np.random.uniform(0, 10, size=n)
    close_prices = low_prices + np.random.uniform(0, high_prices - low_prices, size=n)

    # 生成毫秒级 timestamp
    start_ts = 1690000000000  # 任意起始时间戳（毫秒）
    timestamps = start_ts + np.arange(n) * 60000  # 每行间隔 1 分钟（60000 毫秒）

    # 构建 DataFrame
    df = pd.DataFrame(
        {"timestamp": timestamps, "open": open_prices, "high": high_prices, "low": low_prices, "close": close_prices}
    )

    return df


root_payload = JobPayload(
    market_trend=EnumMarketTrend.UPTREND,
    wave_category=EnumWaveCategory.MOTIVE,
    wave_type=EnumWaveType.IMPULSE,
    symbol="BTC/USDT",
    exchange="binance",
    timeframe=EnumTimeframe.ONE_WEEK,
    timeframe_stop=EnumTimeframe.ONE_HOUR,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)
root_df = __generate_df()

wave_analyzer = WaveAnalyzer(
    job_payload=root_payload,
    df=root_df,
    wave_category=EnumWaveCategory.MOTIVE,
)


def test_get_wave_label():
    pass
