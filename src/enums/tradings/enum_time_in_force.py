from enum import Enum
from typing import Optional


class EnumTimeInForce(str, Enum):

    # Good Til Canceled
    # An order will be on the book unless the order is canceled.
    # 挂单有效，直到成交或被手动取消
    # Good-Til-Cancel，订单会一直有效，直到被成交或取消
    GTC = "GTC"

    # Immediate Or Cancel
    # An order will try to fill the order as much as it can before the order expires.
    # 尽快成交，未成交部分立即取消
    # Immediate-Or-Cancel，立即成交剩余取消
    IOC = "IOC"

    # Fill or Kill
    # An order will expire if the full order cannot be filled upon execution.
    # 必须完全成交，否则全部取消
    # Fill-Or-Kill，必须全部成交，否则取消
    FOK = "FOK"


def is_valid_enum_time_in_force(value: str) -> bool:
    try:
        EnumTimeInForce(value)
        return True
    except ValueError:
        return False


def to_enum_time_in_force(value: str | EnumTimeInForce) -> Optional[EnumTimeInForce]:
    try:
        if isinstance(value, EnumTimeInForce):
            return value
        return EnumTimeInForce(value)
    except Exception:
        return None
