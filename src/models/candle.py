from dataclasses import dataclass
from numbers import Real


@dataclass
class Candle:

    open: Real  #   开盘价格
    high: Real  #   最高价格
    low: Real  #   最低价格
    close: Real  #   收盘价格
    timestamp: int  #   时间戳
