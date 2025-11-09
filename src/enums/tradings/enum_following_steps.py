from enum import Enum
from typing import Optional


class EnumFollowingSteps(str, Enum):
    W123_AW = "W123_AW"
    W123_BX = "W123_BX"
    W123_CY = "W123_CY"
    W123_DXX = "W123_DXX"
    W123_EZ = "W123_EZ"


def is_valid_enum_following_steps(value: str) -> bool:
    try:
        EnumFollowingSteps(value)
        return True
    except ValueError:
        return False


def to_enum_following_steps(value: str | EnumFollowingSteps) -> Optional[EnumFollowingSteps]:
    try:
        if isinstance(value, EnumFollowingSteps):
            return value
        return EnumFollowingSteps(value)
    except Exception:
        return None
