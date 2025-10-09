from enum import Enum
from typing import Optional, Self


#
#   持仓方向
#
class EnumPositionSide(str, Enum):
    BOTH = "BOTH"  #   BOTH 单一持仓方向
    LONG = "LONG"  #    多头(双向持仓下)
    SHORT = "SHORT"  # 空头(双向持仓下)

    def is_long(self) -> bool:
        return EnumPositionSide.LONG == self

    def is_short(self) -> bool:
        return EnumPositionSide.SHORT == self

    #   二元反转
    def opposite(self) -> Self:
        if EnumPositionSide.LONG == self:
            return EnumPositionSide.SHORT
        elif EnumPositionSide.SHORT == self:
            return EnumPositionSide.LONG
        else:
            raise ValueError(f"{ self.__class__.__name__ }.opposite :: unsupported position side: {self}")


def is_valid_enum_position_side(value: str) -> bool:
    try:
        EnumPositionSide(value)
        return True
    except ValueError:
        return False


def to_enum_enum_position_side(value: str | EnumPositionSide) -> Optional[EnumPositionSide]:
    try:
        if isinstance(value, EnumPositionSide):
            return value
        return EnumPositionSide(value)
    except Exception:
        return None
