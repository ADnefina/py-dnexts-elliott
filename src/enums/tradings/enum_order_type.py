from enum import Enum
from typing import Optional


class EnumOrderType(str, Enum):

    LIMIT = "LIMIT"
    MARKET = "MARKET"
    STOP_LOSS = "STOP_LOSS"
    STOP_LOSS_LIMIT = "STOP_LOSS_LIMIT"
    TAKE_PROFIT = "TAKE_PROFIT"
    TAKE_PROFIT_LIMIT = "TAKE_PROFIT_LIMIT"
    LIMIT_MAKER = "LIMIT_MAKER"

    TAKE_PROFIT_MARKET = "TAKE_PROFIT_MARKET"  #   仓位止盈
    STOP_MARKET = "STOP_MARKET"  #   仓位止损


def is_valid_enum_order_type(value: str) -> bool:
    try:
        EnumOrderType(value)
        return True
    except ValueError:
        return False


def to_enum_order_type(value: str | EnumOrderType) -> Optional[EnumOrderType]:
    try:
        if isinstance(value, EnumOrderType):
            return value
        return EnumOrderType(value)
    except Exception:
        return None
