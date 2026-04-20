from enum import Enum
from typing import List, Optional


#
#   分析结果的类型
#
class EnumCheckType(str, Enum):
    rules = "rules"  # 数学和逻辑规则检查
    geometries = "geometries"  # 几何规则检查
    children = "children"  # 子浪检查检查


def is_valid_enum_check_type(value: str) -> bool:
    try:
        EnumCheckType(value)
        return True
    except ValueError:
        return False


def is_valid_enum_check_type_list(values: List[any]) -> bool:
    try:
        if not isinstance(values, list):
            return False

        for check_type in values:
            if not is_valid_enum_check_type(check_type):
                return False

        return True
    except ValueError:
        return False


def to_enum_check_type(value: str | EnumCheckType) -> Optional[EnumCheckType]:
    try:
        if isinstance(value, EnumCheckType):
            return value
        return EnumCheckType(value)
    except Exception:
        return None
