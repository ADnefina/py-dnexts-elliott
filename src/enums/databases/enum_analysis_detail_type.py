from enum import Enum


#
#   分析结果的类型
#
class EnumAnalysisDetailType(str, Enum):
    rules = "rules"  # 数学和逻辑规则检查
    geometries = "geometries"  # 几何规则检查
    children = "children"  # 子浪检查检查


def is_valid_enum_analysis_detail_type(value: str) -> bool:
    try:
        EnumAnalysisDetailType(value)
        return True
    except ValueError:
        return False
