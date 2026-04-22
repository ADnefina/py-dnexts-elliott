from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   双锯齿形规则（W-X-Y）
#
class ZigzagDoubleRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.ZIGZAG_DOUBLE.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        # condition returns TRUE -> no exit
        #   w 开头的 key 表示英文文档里的规则
        #   p 开头的 key 表示非英文文档里要求的
        #
        #   1 2 3
        #   w x y
        conditions = {
            #   wwx
            "wwx_a": {
                #   🌈 🍏 X 浪的 结构运行总量 必须小于 W 浪。
                "waves": ["waveW", "waveX"],
                "function": lambda waveW, waveX: waveX.gross_price_movement < waveW.gross_price_movement,
                "message": "The gross price movement of Wave X is longer than that of Wave W",
            },
            "wwx_b": {
                #   🌈 🍏 X 浪在结构运行总量上 必须回撤至少 W 浪的 20%
                "waves": ["waveW", "waveX"],
                "function": lambda waveW, waveX: waveX.gross_price_movement / waveW.gross_price_movement >= 0.2,
                "message": "The X wave failed to retrace at least 20% of the W wave’s gross price movement",
            },
            "wwx_c": {
                #   🌈 🍏 X 浪的结构运行总量必须小于 W 浪的 3 倍
                "waves": ["waveW", "waveX"],
                "function": lambda waveW, waveX: waveX.gross_price_movement < waveW.gross_price_movement * 3,
                "message": "The gross price movement of wave X exceeded or equaled three times that of wave W",
            },
            "wwx_d": {
                #   🌈 🍏 X 浪在时间上不得超过 W 浪的 5 倍
                "waves": ["waveW", "waveX"],
                "function": lambda waveW, waveX: waveX.duration < waveW.duration * 5,
                "message": "The duration of Wave X is more than 5 times that of Wave W",
            },
            #   wwxy
            "wwxy_a": {
                #   🌈 🍏 Y 浪在结构运行总量或时间上，均不得超过 X 浪或 W 浪的 5 倍。
                "waves": ["waveW", "waveX", "waveY"],
                "function": lambda waveW, waveX, waveY: waveY.gross_price_movement
                < max(waveW.gross_price_movement, waveX.gross_price_movement) * 5
                and waveY.duration < max(waveW.duration, waveX.duration) * 5,
                "message": "Wave Y is more than 5 times either Wave X or W in price or time",
            },
            #   wwy
            "wwy_a": {
                #   🌈 🍏 Y 浪的结构运行总量必须大于 W 浪的 90%，且 Y 浪的结构运行总量不得超过 W 浪的 5 倍
                # "enabled": False,
                "waves": ["waveW", "waveY"],
                "function": lambda waveW, waveY: waveY.gross_price_movement >= waveW.gross_price_movement * 0.9
                and waveY.gross_price_movement <= waveW.gross_price_movement * 5,
                "message": "The gross price movement of Wave Y did not exceed 90% of Wave W, or it exceeded 5 times that of Wave W",
            },
            #   wxy
            "wxy_a": {
                #   🌈 🍏 Y 浪的结构运行总量必须大于或等于 X 浪
                # "enabled": False,
                "waves": ["waveX", "waveY"],
                "function": lambda waveX, waveY: waveY.gross_price_movement >= waveX.gross_price_movement,
                "message": "The gross price movement of Wave Y is shorter than that of Wave X",
            },
        }

        return conditions
