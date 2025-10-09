from enum import Enum
from typing import Optional, Self


#
#   交易方向
#
class EnumOrderSide(str, Enum):
    BUY = "BUY"  # value 默认是大写字母，买
    SELL = "SELL"  # 卖

    def is_buy(self) -> bool:
        return EnumOrderSide.BUY == self

    def is_sell(self) -> bool:
        return EnumOrderSide.SELL == self

    #   二元反转
    def opposite(self) -> Self:
        if EnumOrderSide.BUY == self:
            return EnumOrderSide.SELL
        elif EnumOrderSide.SELL == self:
            return EnumOrderSide.BUY
        else:
            raise ValueError(f"{ self.__class__.__name__ }.opposite :: Unsupported trading side: {self}")


def is_valid_enum_order_side(value: str) -> bool:
    try:
        EnumOrderSide(value)
        return True
    except ValueError:
        return False


def to_enum_order_side(value: str | EnumOrderSide) -> Optional[EnumOrderSide]:
    try:
        if isinstance(value, EnumOrderSide):
            return value
        return EnumOrderSide(value)
    except Exception:
        return None
