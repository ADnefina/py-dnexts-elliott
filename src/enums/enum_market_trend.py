from enum import Enum
from typing import Self


#
#   is_bullish, is_bearish
#
class EnumMarketTrend(str, Enum):
    UPTREND = "uptrend"
    DOWNTREND = "downtrend"

    #   二元反转
    def opposite(self) -> Self:
        if EnumMarketTrend.UPTREND == self:
            return EnumMarketTrend.DOWNTREND
        elif EnumMarketTrend.DOWNTREND == self:
            return EnumMarketTrend.UPTREND
        else:
            raise ValueError(f"{ self.__class__.__name__ }.opposite :: Unsupported trend: {self}")


def is_valid_enum_market_trend(value: str) -> bool:
    try:
        EnumMarketTrend(value)
        return True
    except ValueError:
        return False
