from enum import Enum


#
#   rule types
#
class EnumRuleType(str, Enum):

    #   反转浪规则
    TD_WAVE = "TD Wave"


def is_valid_enum_rule_type(value: str) -> bool:
    try:
        EnumRuleType(value)
        return True
    except ValueError:
        return False
