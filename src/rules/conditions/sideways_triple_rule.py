from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   三重横向结构（Triple Sideways，简称 T3）（W-X-Y-XX-Z）
#
class SidewaysTripleRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.SIDEWAYS_TRIPLE.value)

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
                #   🌈 🍎 浪Z 的结构运行总量和时间均不得超过 浪XX、Y、X 或 W中的任意一个的 5 倍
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
                #   🌈 🍎 如果 浪Y 的结构运行总量大于 浪W，则浪Z 的最大结构运行总量变化为 浪W 的两倍
                #   If Wave Y is greater than Wave W by price, then the maximum Wave Z price movement is twice the price movement of Wave W.
                "waves": ["waveW", "waveY", "waveZ"],
                "function": lambda waveW, waveY, waveZ: (
                    waveZ.gross_price_movement <= waveW.gross_price_movement * 2
                    if waveY.gross_price_movement > waveW.gross_price_movement
                    else True
                ),
                "message": "When the gross price movement of Wave Y exceeds that of Wave W, Wave Z’s gross price movement exceeds twice that of Wave W",
            },
            #   wyxx
            "wyxx_a": {
                #   🌈 🍎 浪XX 的最小回撤幅度为 浪Y 的70%
                #   The minimum Wave XX retracement is 70% of Wave Y.
                "waves": ["waveY", "waveXX"],
                "function": lambda waveY, waveXX: waveXX.gross_price_movement / waveY.gross_price_movement >= 0.7,
                "message": "The XX wave failed to retrace at least 70% of the Y wave’s gross price movement",
            },
            #   wyxxz
            "wyxxz_a": {
                #   🌈 🍎 浪XX 的最大回撤幅度为前一浪（浪Y）和随后浪（浪Z）的150%，所有内部数据点均纳入考虑
                #   The maximum Wave XX retracement is 150% of previous Wave and ensuing Wave. All internal data points are considered.
                "waves": ["waveY", "waveXX", "waveZ"],
                "function": lambda waveY, waveXX, waveZ: waveXX.length <= waveY.length * 1.5
                and waveXX.length <= waveZ.length * 1.5,
                "message": "The price range of Wave XX exceeds 150% of that of either Wave Y or Wave Z",
            },
            #   wxxz
            "wxxz_a": {
                #   🌈 🍎 浪Z 的结构运行总量必须 大于或等于 波浪XX
                #   Wave Z is greater than or equal to XX by price.
                # "enabled": False,
                "waves": ["waveXX", "waveZ"],
                "function": lambda waveXX, waveZ: waveZ.gross_price_movement >= waveXX.gross_price_movement,
                "message": "The gross price movement of Wave Z is shorter than that of Wave XX",
            },
        }

        return conditions
