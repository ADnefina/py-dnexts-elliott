from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   引导楔形规则
#
class DiagonalLeadingRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.DIAGONAL_LEADING.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        # condition returns TRUE -> no exit
        #   w 开头的 key 表示英文文档里的规则
        #   p 开头的 key 表示非英文文档里要求的
        conditions = {}

        return conditions
