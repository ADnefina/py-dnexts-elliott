from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   双重横向结构（Double Sideways，简称 D3）（W-X-Y）
#
class SidewaysDoubleRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.SIDEWAYS_DOUBLE.value)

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
                #   🌈 🍏 波浪 X 的最小回撤幅度为波浪 W 的 70%
                #   The minimum X Wave retracement is 70% of Wave W.
                # "enabled": False,
                "waves": ["waveW", "waveX"],
                "function": lambda waveW, waveX: waveX.gross_price_movement / waveW.gross_price_movement >= 0.7,
                "message": "The X wave failed to retrace at least 70% of the W wave’s gross price movement",
            },
            "wwx_b": {
                #   🌈 🍏 虽然波 浪X 没有最低时间限制，但其最长持续时间为波 浪W 持续时间的10倍
                "waves": ["waveW", "waveX"],
                "function": lambda waveW, waveX: waveX.duration < waveW.duration * 10,
                "message": "The duration of Wave X is more than 10 times that of Wave W",
            },
            #   wwxy
            "wwxy_a": {
                #   🌈 🍏 波浪X的最大价格波动幅度为前一波浪（浪W）和随后波浪（浪Y）价格幅度的150%，所有内部数据点均纳入考虑
                #   The maximum price distance of Wave X is 150% of both the previous Wave and ensuing Wave. All internal data points are considered.
                # "enabled": False,
                "waves": ["waveW", "waveX", "waveY"],
                "function": lambda waveW, waveX, waveY: waveX.length <= waveW.length * 1.5
                and waveX.length <= waveY.length * 1.5,
                "message": "The price range of Wave X exceeds 150% of that of either Wave W or Wave Y",
            },
            "wwxy_b": {
                #   🌈 🍏 浪Y 的结构运行总量和时间均不得超过 浪X 或 浪W 的 5 倍
                "waves": ["waveW", "waveX", "waveY"],
                "function": lambda waveW, waveX, waveY: waveY.gross_price_movement
                <= max(waveX.gross_price_movement, waveW.gross_price_movement) * 5
                and waveY.duration <= max(waveW.duration, waveX.duration) * 5,
                "message": "The gross price movement or duration of Wave Y exceeds 5 times that of either Wave X or Wave W",
            },
        }

        return conditions
