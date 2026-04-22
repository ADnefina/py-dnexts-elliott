from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   锯齿形规则（A-B-C）
#
class ZigzagRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.ZIGZAG.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        conditions = {
            #   wab
            "wab_a": {
                #   🌈 💎 波浪B的 价格变动 必须短于波浪A，需考虑其所有内部波动点
                "waves": ["waveA", "waveB"],
                "function": lambda waveA, waveB: waveB.length < waveA.length,
                "message": "The price movement of Wave B is longer than that of Wave A",
            },
            "wab_b": {
                #   🌈 💎 波浪B的 结构运行总量 至少必须达到波浪A的20%
                "waves": ["waveA", "waveB"],
                "function": lambda waveA, waveB: waveB.gross_price_movement >= waveA.gross_price_movement * 0.2,
                "message": "The gross price movement of Wave B is shorter than 20% that of Wave A",
            },
            "wab_c": {
                #   🌈 💎 虽然波浪B没有最短时间的限制，但其持续时间不得超过波浪A的10倍
                "waves": ["waveA", "waveB"],
                "function": lambda waveA, waveB: waveB.duration <= waveA.duration * 10,
                "message": "The duration of Wave B is more than 10 times that of Wave A",
            },
            #   wac
            "wac_a": {
                #   🌈 💎 浪C在 结构运行总量 不得超过 波浪A的 10 倍
                "waves": ["waveA", "waveC"],
                "function": lambda waveA, waveC: waveC.gross_price_movement <= waveA.gross_price_movement * 10,
                "message": "The gross price movement of Wave C is more than 10 times that of Wave A",
            },
            "wac_b": {
                #   🌈 💎 浪C在 运行时间 不得超过 波浪A的 10 倍
                "waves": ["waveA", "waveC"],
                "function": lambda waveA, waveC: waveC.duration <= waveA.duration * 10,
                "message": "The duration of Wave C is more than 10 times that of Wave A",
            },
            #   wbc
            "wbc_a": {
                #   🌈 💎 波浪C的 结构运行总量 必须超过波浪B的90%
                "enabled": False,
                "waves": ["waveB", "waveC"],
                "function": lambda waveB, waveC: waveC.gross_price_movement > waveB.gross_price_movement * 0.9,
                "message": "The gross price movement of Wave C is shorter than 90% that of Wave B",
            },
            "wbc_b": {
                #   🌈 💎 波浪C的 结构运行总量 不得超过波浪B的5倍
                "waves": ["waveB", "waveC"],
                "function": lambda waveB, waveC: waveC.gross_price_movement <= waveB.gross_price_movement * 5,
                "message": "The gross price movement of Wave C is more than 5 times that of Wave B",
            },
            "wbc_c": {
                #   🌈 💎 浪C在 结构运行总量 不得超过 波浪B的 10 倍
                "waves": ["waveB", "waveC"],
                "function": lambda waveB, waveC: waveC.gross_price_movement <= waveB.gross_price_movement * 10,
                "message": "The gross price movement of Wave C is more than 10 times that of Wave B",
            },
            "wbc_d": {
                #   🌈 💎 浪C在 持续运行时间 不得超过 波浪B的 10 倍
                "waves": ["waveB", "waveC"],
                "function": lambda waveB, waveC: waveC.duration <= waveB.duration * 10,
                "message": "The duration of Wave C is more than 10 times that of Wave B",
            },
        }

        return conditions
