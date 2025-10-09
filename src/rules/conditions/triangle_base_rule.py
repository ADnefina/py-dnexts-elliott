from enums.enum_wave_type import EnumWaveExtendedType
from rules.wave_rule import WaveRule


#
#   三角形规则（基础）
#
class TriangleBaseRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(EnumWaveExtendedType.TRIANGLE_BASE.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        # condition returns TRUE -> no exit
        #   w 开头的 key 表示英文文档里的规则
        #   p 开头的 key 表示非英文文档里要求的
        #
        #   1 2 3 4 5
        #   a b c d e
        conditions = {
            "wcd_a": {
                #   🌈 💎 浪D 的最长时间不得超过 浪C 的4倍
                "waves": ["wave3", "wave4"],
                "function": lambda waveC, waveD: waveD.duration <= waveC.duration * 4,
                "message": "The duration of Wave D is more than 4 times that of Wave C",
            },
        }

        return conditions
