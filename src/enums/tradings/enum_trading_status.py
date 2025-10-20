from enum import Enum
from typing import Optional


class EnumTradingStatus(str, Enum):
    LOCKED = "LOCKED"
    # ORDERED = "ORDERED"
    FOLLOWED = "FOLLOWED"
    COMPLETED = "COMPLETED"


def is_valid_enum_trading_status(value: str) -> bool:
    try:
        EnumTradingStatus(value)
        return True
    except ValueError:
        return False


def to_enum_trading_status(value: str | EnumTradingStatus) -> Optional[EnumTradingStatus]:
    try:
        if isinstance(value, EnumTradingStatus):
            return value
        return EnumTradingStatus(value)
    except Exception:
        return None
