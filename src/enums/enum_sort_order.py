from enum import Enum


#
#   定义 sort order
#
class EnumSortOrder(str, Enum):
    ASC = "ASC"
    DESC = "DESC"


def is_valid_enum_sort_order(value: str) -> bool:
    try:
        EnumSortOrder(value)
        return True
    except ValueError:
        return False
