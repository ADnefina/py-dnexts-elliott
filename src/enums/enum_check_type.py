from enum import Enum
from typing import Optional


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


def to_enum_check_type(value: str | EnumCheckType) -> Optional[EnumCheckType]:
    try:
        if isinstance(value, EnumCheckType):
            return value
        return EnumCheckType(value)
    except Exception:
        return None
