from enum import Enum


#
#   定义 fetch direction
#
class EnumFetchDirection(str, Enum):
    HEAD = "head"  # 从前面取
    TAIL = "tail"  # 从后面取


def is_valid_enum_fetch_direction(value: str) -> bool:
    try:
        EnumFetchDirection(value)
        return True
    except ValueError:
        return False
