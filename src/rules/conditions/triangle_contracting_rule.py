from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   收敛三角形规则
#
class TriangleContractingRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.TRIANGLE_CONTRACTING.value)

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
            #   wab
            "wab_a": {
                #   🌈 🍏 在收敛三角形（CT）中，浪B 的长度 < 浪A 结构运行总量的 105%
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveB.gross_price_movement < waveA.gross_price_movement * 1.05,
                "message": "Wave B exceeds 105% of the gross price movement of Wave A",
            },
            "wab_b": {
                #   🌈 🍏 收敛三角形（CT）的 浪B 必须回撤 浪A 的50%
                #   回撤率 = 浪B结构运行重量 / 浪A结构运行总量
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: (waveB.gross_price_movement / waveA.gross_price_movement) >= 0.5,
                "message": "Wave B has not retraced at least 50% of Wave A's gross price movement",
            },
            #   wabcde
            "wabcde_a": {
                #   🌈 🍏 在收敛三角形（CT）中，浪A 或 浪B 将是该形态中（所有浪）价格运行总量是最大的
                #   In a CT, either Wave A or B will be the longest Wave in the pattern.
                "waves": ["wave1", "wave2", "wave3", "wave4", "wave5"],
                "function": lambda waveA, waveB, waveC, waveD, waveE: max(
                    waveA.gross_price_movement, waveB.gross_price_movement
                )
                > max(waveC.gross_price_movement, waveD.gross_price_movement, waveE.gross_price_movement),
                "message": "The gross price movement of Wave A or Wave B is not the largest",
            },
            #   wade
            "wade_a": {
                #   🌈 ⭐️⭐️⭐️⭐️⭐️
                #   🍏 收敛三角形（CT）中，浪E从D点开始必须至少回撤到浪D价格运行总量的25%，并且回撤后价格必须进入浪A的价格区间
                #   D点（浪D终点，也是浪E起点）价格：最外层大趋势上涨取D点最高价，最外层大趋势下跌取D点最低价；
                #   即：浪E 必须回撤到 浪D 的 25%；浪E 必须与 浪A 有价格重叠
                #
                "waves": ["wave1", "wave4", "wave5"],
                "function_up": lambda waveA, waveD, waveE: waveD.is_valid_up_retracement(retrace_wave=waveE, threshold=0.25)
                and waveE.is_overlap_w(target_wave=waveA),
                "function_down": lambda waveA, waveD, waveE: waveD.is_valid_down_retracement(retrace_wave=waveE, threshold=0.25)
                and waveE.is_overlap_w(target_wave=waveA),
                "message": "Wave E did not retrace at least 25% of the gross price movement of Wave D, or after retracement, it did not enter the price territory of Wave A",
            },
            #   wae
            "wae_a": {
                #   ⭐️
                #   🌈 🍏 在收敛三角形（CT）中，浪E 必须终结于 浪A 的价格区间内
                #   TODO
                #   只要浪E终点的 high，low、close 任意一个终结于 浪A 的价格范围内就算成功
                "waves": ["wave1", "wave5"],
                "function": lambda waveA, waveE: waveA.is_price_in_range(price=waveE.candle_end.high)
                or waveA.is_price_in_range(price=waveE.candle_end.low)
                or waveA.is_price_in_range(price=waveE.candle_end.close),
                "message": "Wave E does not end in the price territory of Wave A",
            },
            #   wbc
            "wbc_a": {
                #   🌈 🍏 在收敛三角形（CT）中，浪C 的长度 < 浪B 结构运行总量的 105%
                "waves": ["wave2", "wave3"],
                "function": lambda waveB, waveC: waveC.gross_price_movement < waveB.gross_price_movement * 1.05,
                "message": "Wave C exceeds 105% of the gross price movement of Wave B",
            },
            "wbc_b": {
                #   🌈 🍏 收敛三角形（CT），浪C的 结构运行总量 必须小于浪B，但不得低于浪B 结构运行总量 的50%
                "waves": ["wave2", "wave3"],
                "function": lambda waveB, waveC: waveB.gross_price_movement * 0.5
                <= waveC.gross_price_movement
                < waveB.gross_price_movement,
                "message": "The gross price movement of Wave C is not less than that of Wave B, or it exceeds 50% of Wave B's",
            },
            #   wcd
            "wcd_a": {
                #   🌈 🍏 在收敛三角形（CT）中，浪D 的长度 < 浪C 结构运行总量的 105%
                "waves": ["wave3", "wave4"],
                "function": lambda waveC, waveD: waveD.gross_price_movement < waveC.gross_price_movement * 1.05,
                "message": "Wave D exceeds 105% of the gross price movement of Wave C",
            },
            "wcd_b": {
                #   🌈 🍏 在收敛三角形（CT）中，浪D的价格幅度必须小于浪C，但不得低于浪C价格幅度的50%
                "waves": ["wave3", "wave4"],
                "function": lambda waveC, waveD: waveC.gross_price_movement * 0.5
                <= waveD.gross_price_movement
                < waveC.gross_price_movement,
                "message": "The gross price movement of Wave D is not less than that of Wave C, or it exceeds 50% of Wave C's",
            },
            #   wce
            "wce_a": {
                #   🌈 🍏 在收敛三角形（CT）中，浪E的最长时间不得超过浪C的4倍
                "waves": ["wave3", "wave5"],
                "function": lambda waveC, waveE: waveE.duration < waveC.duration * 4,
                "message": "The duration of Wave E is more than 4 times that of Wave C",
            },
            #   wde
            "wde_a": {
                #   🌈 🍏 在收敛三角形（CT）中，浪E的价格幅度必须小于浪D，但不得低于浪D价格幅度的25%
                "waves": ["wave4", "wave5"],
                "function": lambda waveD, waveE: waveD.gross_price_movement * 0.25
                <= waveE.gross_price_movement
                < waveD.gross_price_movement,
                "message": "The gross price movement of Wave E is less than 25% of Wave D, or it is not less than Wave D",
            },
        }

        return conditions
