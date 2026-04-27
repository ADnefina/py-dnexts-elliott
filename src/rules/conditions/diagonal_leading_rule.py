from dnextsutils.enums import DNextsEnumWaveType
from rules.conditions.diagonal_base_rule import DiagonalBaseRule


#
#   引导楔形规则
#
class DiagonalLeadingRule(DiagonalBaseRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        # Leading Diagonal 目前没有额外的 numeric rules；
        # 它通过真正继承 DiagonalBaseRule 获得所有共用 numeric rules。
        return super().set_conditions()
