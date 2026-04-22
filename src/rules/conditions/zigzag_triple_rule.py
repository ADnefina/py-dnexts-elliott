from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   双锯齿形规则（W-X-Y-XX-Z）
#
class ZigzagTripleRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.ZIGZAG_TRIPLE.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        # condition returns TRUE -> no exit
        #   w 开头的 key 表示英文文档里的规则
        #   p 开头的 key 表示非英文文档里要求的
        #
        #   1 2 3 4  5
        #   w x y xx z
        conditions = {
            #   wwxyxxz
            "wwxyxxz_a": {
                #   🌈 ♦️ Z 浪在结构运行总量和时间上均不得超过 XX 浪、Y 浪、X 浪或 W 浪的 5 倍
                "waves": ["waveW", "waveX", "waveY", "waveXX", "waveZ"],
                "function": lambda waveW, waveX, waveY, waveXX, waveZ: waveZ.gross_price_movement
                <= 5
                * max(
                    waveW.gross_price_movement,
                    waveX.gross_price_movement,
                    waveY.gross_price_movement,
                    waveXX.gross_price_movement,
                )
                and waveZ.duration
                <= 5
                * max(
                    waveW.duration,
                    waveX.duration,
                    waveY.duration,
                    waveXX.duration,
                ),
                "message": "Wave Z exceeds 5 times the gross price movement and duration of one or more of the preceding waves — XX, Y, X, or W",
            },
            #   wwyz
            "wwyz_a": {
                #   🌈 ♦️ Z 浪的结构运行总量必须小于 Y 浪的 5 倍，同时也必须小于 W 浪的 5 倍
                "waves": ["waveW", "waveY", "waveZ"],
                "function": lambda waveW, waveY, waveZ: waveZ.gross_price_movement < waveY.gross_price_movement * 5
                and waveZ.gross_price_movement < waveW.gross_price_movement * 5,
                "message": "The gross price movement of Wave Z is not less than 5 times that of Wave Y, or not less than 5 times that of Wave W",
            },
            #   wyxx
            "wyxx_a": {
                #   🌈 ♦️ XX 浪在结构运行总量上必须小于 Y 浪
                # "enabled": False,
                "waves": ["waveY", "waveXX"],
                "function": lambda waveY, waveXX: waveXX.gross_price_movement < waveY.gross_price_movement,
                "message": "The gross price movement of Wave XX is longer than that of Wave Y",
            },
            "wyxx_b": {
                #   🌈 ♦️ XX 浪在结构运行总量上必须回撤至少 Y 浪的 20%
                #   Wave XX must retrace at least 20% of Y.
                "waves": ["waveY", "waveXX"],
                "function": lambda waveY, waveXX: waveXX.gross_price_movement / waveY.gross_price_movement >= 0.2,
                "message": "The XX wave failed to retrace at least 20% of the Y wave’s gross price movement",
            },
            #   wxxz
            "wxxz_a": {
                #   🌈 ♦️ Z 浪的结构运行总量必须大于或等于 XX 浪
                # "enabled": False,
                "waves": ["waveXX", "waveZ"],
                "function": lambda waveXX, waveZ: waveZ.gross_price_movement >= waveXX.gross_price_movement,
                "message": "The gross price movement of Wave Z is shorter than that of Wave XX",
            },
        }

        return conditions
