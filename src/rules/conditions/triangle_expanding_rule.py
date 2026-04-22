from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   扩张三角形规则
#
class TriangleExpandingRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.TRIANGLE_EXPANDING.value)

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
            #   wabcde
            "wabcde_a": {
                #   🌈 🍎 在扩张三角形（ET）中，浪A或浪B将是该形态中（所有浪）结构运行总量是最短的
                #   In an ET, either Wave A or B will be the shortest Wave in the pattern.
                "waves": ["waveA", "waveB", "waveC", "waveD", "waveE"],
                "function": lambda waveA, waveB, waveC, waveD, waveE: min(
                    waveA.gross_price_movement, waveB.gross_price_movement
                )
                < min(waveC.gross_price_movement, waveD.gross_price_movement, waveE.gross_price_movement),
                "message": "The gross price movement of Wave A or Wave B is not the shortest",
            },
            #   wbc
            "wbc_a": {
                #   🌈 🍎 对于扩张三角形（ET），浪B 的结构运行总量必须小于 浪C，但不得低于 浪C 结构运行总量的50%
                #   For an ET, Wave B must be less than Wave C by price and Wave B must be greater or equal to 50% of Wave C by price.
                "waves": ["wave2", "wave3"],
                "function": lambda waveB, waveC: waveC.gross_price_movement * 0.5
                <= waveB.gross_price_movement
                < waveC.gross_price_movement,
                "message": "The gross price movement of Wave B is not less than that of Wave C, or it exceeds 50% of Wave C's",
            },
            #   wcd
            "wcd_a": {
                #   🌈 🍎 在扩张三角形（ET）中，浪C的结构运行总量必须小于浪D，但不得低于浪D结构运行总量的50%
                #   In an ET, Wave C must be less than Wave D by price and Wave C must be more than 50% of Wave D by price.
                "waves": ["wave3", "wave4"],
                "function": lambda waveC, waveD: waveD.gross_price_movement * 0.5
                <= waveC.gross_price_movement
                < waveD.gross_price_movement,
                "message": "The gross price movement of Wave C is not less than that of Wave D, or it exceeds 50% of Wave D's",
            },
            #   wde
            "wde_a": {
                #   🌈 🍎 在扩张三角形（ET）中，浪E的结构运行总量必须大于浪D，且浪D的结构运行总量不得低于浪E的50%
                "waves": ["wave4", "wave5"],
                "function": lambda waveD, waveE: waveE.gross_price_movement > waveD.gross_price_movement
                and waveD.gross_price_movement >= waveE.gross_price_movement * 0.5,
                "message": "The gross price movement of wave E does not exceed that of wave D, or wave D's is less than 50% of wave E's",
            },
        }

        return conditions
