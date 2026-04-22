from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   平台型（A-B-C）
#   平台形（Flat）是一种标记为 A-B-C 的三浪结构，整体走势通常呈横向整理。
#   它属于调整形态，方向与主趋势相反，是艾略特波浪理论中非常常见的一种三浪模式。
#
class FlatRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.FLAT.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        conditions = {
            #   wab
            "wab_a": {
                #   🌈 浪B 必须回撤超过浪A 的70%
                # "enabled": False,
                "waves": ["wave1", "wave2"],
                "function_up": lambda waveA, waveB: waveA.is_valid_up_retracement(retrace_wave=waveB, threshold=0.7),
                "function_down": lambda waveA, waveB: waveA.is_valid_down_retracement(retrace_wave=waveB, threshold=0.7),
                "message": "Wave B did not retrace more than 70% of Wave A",
            },
            "wab_b": {
                #   🌈 浪B 的 价格波动幅度（包括浪B内部的波动点，即：最高价-最低价）不得超过浪A 结构运行总量 的两倍
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveB.length <= waveA.gross_price_movement * 2,
                "message": "The length of Wave B is more than twice the gross price movement of Wave A",
            },
            "wab_c": {
                #   🌈 虽然浪B 没有最低时间限制，但其运行时间必须小于浪A 的10倍
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveB.duration < waveA.duration * 10,
                "message": "The duration of Wave B is more than 10 times that of Wave A",
            },
            #   wabc
            "wabc_a": {
                #   🌈 浪C 的 结构运行总量 必须小于浪A 和浪B 中较长者的两倍，且这一限制适用于浪C 内部所有子浪
                "waves": ["wave1", "wave2", "wave3"],
                "function": lambda waveA, waveB, waveC: waveC.gross_price_movement
                < max(waveA.gross_price_movement, waveB.gross_price_movement) * 2,
                "message": "The gross price movement of Wave C is more than twice that of the longer of waves A and B",
            },
            "wabc_b": {
                #   🌈 浪C 在 结构运行总量 上不得超过浪A 或浪B 中的任一浪的 10 倍
                "waves": ["wave1", "wave2", "wave3"],
                "function": lambda waveA, waveB, waveC: waveC.gross_price_movement <= waveA.gross_price_movement * 10
                and waveC.gross_price_movement <= waveB.gross_price_movement * 10,
                "message": "The gross price movement of Wave C is more than 10 times that of either waves A or B",
            },
            "wabc_c": {
                #   🌈 浪C 在 运行时间 上不得超过浪A 或浪B 中的任一浪的 10 倍
                "waves": ["wave1", "wave2", "wave3"],
                "function": lambda waveA, waveB, waveC: waveC.duration <= waveA.duration * 10
                and waveC.duration <= waveB.duration * 10,
                "message": "The duration of Wave C is more than 10 times that of either waves A or B",
            },
            #   wac
            "wac_a": {
                #   🌈 浪C 必须与浪A 共享部分价格区间，浪C 必须与浪A 有某些价格区域的重叠
                "waves": ["wave1", "wave3"],
                "function": lambda waveA, waveC: waveC.is_overlap(waveA.high, waveA.low),
                "message": "Wave C did not overlap with Wave A",
            },
            "wac_b": {
                #   🌈 浪C 的 结构运行总量 必须小于浪A 结构运行总量 的三倍
                "waves": ["wave1", "wave3"],
                "function": lambda waveA, waveC: waveC.gross_price_movement < waveA.gross_price_movement * 3,
                "message": "The gross price movement of Wave C is more than 3 times that of Wave A",
            },
        }

        return conditions

    #   上涨下跌趋势都适用
    def is_valid_wave_retracement(self, base_wave, retrace_wave, threshold=0.7) -> bool:
        """
        判断 retrace_wave浪 是否回撤超过70%的 base_wave浪（适配各种平台型结构）
        参数：
        base_wave       - 作为比对的基浪
        retrace_wave    - 需要回撤的浪
        返回：
        - result: 是否满足 >70%
        """
        if 0 == base_wave.gross_price_movement:
            return False  # 防除零

        waveA_length = base_wave.gross_price_movement  #   浪A 的价格长度
        waveB_length = retrace_wave.gross_price_movement  #   浪B 的价格长度
        retracement_ratio = abs(waveB_length / waveA_length)

        return retracement_ratio > threshold
