from dnextsutils.enums import DNextsEnumWaveType
from rules.wave_rule import WaveRule


#
#   推动浪规则
#
#   Rules for an uptrend impulsive wave according to
#   https://www.goldseiten-forum.com/attachment/113839-elliottwellentutorial-pdf/
#
class ImpulseRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(DNextsEnumWaveType.IMPULSE.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        # condition returns TRUE -> no exit
        conditions = {
            #
            #   w12
            #
            "w12_a": {
                #   🌈 🟢 波浪2的任何部分都不得回撤超过波浪1的起点
                #   浪2任何部分 必须大于 浪1的起点
                #   浪2的最低点 必须大于 浪1的起点（最低点）
                #   wave2.low > wave1.low
                "waves": ["wave1", "wave2"],
                "function_up": lambda wave1, wave2: wave2.low > wave1.low,
                "function_down": lambda wave1, wave2: wave2.high < wave1.high,
                "message_up": "End of Wave2 is lower than Start of Wave1.",
                "message_down": "End of Wave2 is higher than Start of Wave1.",
            },
            "w12_b": {
                #   🌈 🟢 浪2必须至少回撤到浪1的20%
                #   经过博士确认使用结构运行总量 gross_price_movement 相对 length 来计算单一浪的长度更合适
                #
                #   calss MonoWave.length 属性的定义如下：
                #   @property
                #   def length(self) -> float:
                #       return abs(self.high - self.low)
                #
                #       /\
                #      /  \ 浪2
                #     /    \
                #    /
                #   浪1
                #
                #   ⭐️ 重点，非常多
                "waves": ["wave1", "wave2"],
                "function": lambda wave1, wave2: wave2.gross_price_movement >= 0.2 * wave1.gross_price_movement,
                "message": "Wave2 is shorten than 20% of Wave1.",
            },
            "w12_c": {
                #   🌈 🟢 浪2的运行时间 不得超过 浪1运行时间的 9 倍
                #   wave2.duration < 9 * wave1.duration
                "waves": ["wave1", "wave2"],
                # "function": lambda wave1, wave2: 9 * wave2.duration > wave1.duration,
                "function": lambda wave1, wave2: wave2.duration < wave1.duration * 9,
                "message": "Wave2 is longer than 9x Wave1",
            },
            #
            #   w124
            #
            "w124_a": {
                #   🌈 🟢 浪4不能进入浪1的价格区域，也不能进入浪2的价格区域
                #
                #   Waves 1, 2 and 4 cannot overlap except by 15% of Wave 2 with leveraged securities, and then only for a maximum of less than two days.
                "waves": ["wave1", "wave2", "wave4"],
                "function": lambda wave1, wave2, wave4: not (
                    wave4.is_overlap_w(target_wave=wave1) or wave4.is_overlap_w(target_wave=wave2)
                ),
                "message": "The price territory of Wave 4 overlaps with that of Wave 1 or Wave 2",
            },
            #
            #   w13
            #
            "w13_a": {
                #   🌈 🟢 浪3的结构运行总量 不能小于 浪1的结构运行总量的1/3
                "waves": ["wave1", "wave3"],
                "function": lambda wave1, wave3: wave3.gross_price_movement >= wave1.gross_price_movement / 3.0,
                "message": "The gross price movement of Wave 3 is shorter than 1/3 that of Wave 1",
            },
            "w13_b": {
                #   🌈 🟢 浪3的结构运行总量 不得大于 浪1的结构运行总量的7倍
                "waves": ["wave1", "wave3"],
                "function": lambda wave1, wave3: wave3.gross_price_movement <= wave1.gross_price_movement * 7,
                "message": "The gross price movement of Wave 3 is more than 7 times that of Wave 1",
            },
            "w13_c": {
                #   🌈 🟢 浪3虽无最短时间限制，但其最长运行时间不得超过浪1的7倍
                "waves": ["wave1", "wave3"],
                "function": lambda wave1, wave3: wave3.duration <= wave1.duration * 7,
                "message": "The duration of Wave 3 is more than 7 times that of Wave 1",
            },
            # "w3_2": {
            #     "waves": ["wave1", "wave3"],
            #     "function": lambda wave1, wave3: wave3.high > wave1.high,
            #     "message": "End of Wave3 is lower than End of Wave1",
            # },
            #
            #   w135
            #
            "w135_a": {
                #   🌈 🟢 浪3的结构运行总量 不能同时短于 浪1和浪5的结构运行总量
                "waves": ["wave1", "wave3", "wave5"],
                "function": lambda wave1, wave3, wave5: not (
                    wave3.gross_price_movement < wave1.gross_price_movement
                    and wave3.gross_price_movement < wave5.gross_price_movement
                ),
                "message": "The gross price movement of Wave 3 is shorter than that of both Wave 1 and Wave 5",
            },
            "w135_b": {
                #   🌈 🟢 浪3的价格变动百分比 不能同时短于 浪1和浪5的价格变动百分比
                "waves": ["wave1", "wave3", "wave5"],
                "function": lambda wave1, wave3, wave5: not (
                    wave3.gross_percentage_movement < wave1.gross_percentage_movement
                    and wave3.gross_percentage_movement < wave5.gross_percentage_movement
                ),
                "message": "The gross percentage movement of Wave 3 is shorter than that of both Wave 1 and Wave 5",
            },
            #
            #   w23
            #
            "w23_a": {
                #   🌈 🟢 波浪3的结构运行总量 必须大于 波浪2的结构运行总量
                #
                "waves": ["wave2", "wave3"],
                "function": lambda wave2, wave3: wave3.gross_price_movement > wave2.gross_price_movement,
                "message": "The gross price movement of Wave 3 is shorter than that of Wave 2",
            },
            #
            #   w14
            #
            # "w4_1": {
            #     "waves": ["wave1", "wave4"],
            #     "function": lambda wave1, wave4: wave4.low > wave1.high,
            #     "message": "End of Wave4 is lower than End of Wave1",
            # },
            #
            #   w15
            #
            # "w5_2": {
            #     "waves": ["wave1", "wave5"],
            #     "function": lambda wave1, wave5: wave5.length < 2.0 * wave1.length,
            #     "message": "Wave5 is longer (value wise) than Wave1",
            # },
            #
            #   w24
            #
            "w24_a": {
                #   🌈 🟢 波浪4的结构运行总量 必须大于 浪2的结构运行总量的 1/3
                "waves": ["wave2", "wave4"],
                "function": lambda wave2, wave4: wave4.gross_price_movement > wave2.gross_price_movement / 3.0,
                "message": "The gross price movement of Wave 4 is shorter than 1/3 that of Wave 2",
            },
            "w24_b": {
                #   🌈 🟢 浪4的价格变动百分比 必须大于 浪2的价格波动百分比的 1/3
                "waves": ["wave2", "wave4"],
                "function": lambda wave2, wave4: wave4.gross_percentage_movement > wave2.gross_percentage_movement / 3.0,
                "message": "The gross percentage movement of Wave 4 is shorter than 1/3 that of Wave 2",
            },
            "w24_c": {
                #   🌈 🟢 浪4的结构运行总量 不能超过 浪2的结构运行总量的 3 倍
                "waves": ["wave2", "wave4"],
                "function": lambda wave2, wave4: wave4.gross_price_movement <= wave2.gross_price_movement * 3,
                "message": "The gross price movement of Wave 4 is more than 3 times that of Wave 2",
            },
            "w24_d": {
                #   🌈 🟢 浪4的价格变动百分比 不能超过 浪2的价格波动百分比的 3 倍
                "waves": ["wave2", "wave4"],
                "function": lambda wave2, wave4: wave4.gross_percentage_movement <= wave2.gross_percentage_movement * 3,
                "message": "The gross percentage movement of Wave 4 is more than 3 times that of Wave 2",
            },
            #
            #   w34
            #
            "w34_a": {
                #   🌈 🟢 浪4虽无最短运行时间限制，但浪4的运行时间 不能长于 浪3运行时间的 2 倍
                "waves": ["wave3", "wave4"],
                "function": lambda wave3, wave4: wave4.duration <= wave3.duration * 2,
                "message": "The duration of Wave 4 is more than 2 times that of Wave 3",
            },
            #
            #   w35
            #
            "w35_a": {
                #   🌈 🟢 浪5的价格变动（最高最低价格差绝对值） 不能大于 浪3的价格变动（最高最低价格差绝对值）的 6 倍
                #   The maximum movement of Wave 5 is six times Wave 3 in both price and time.
                "waves": ["wave3", "wave5"],
                "function": lambda wave3, wave5: wave5.length <= wave3.length * 6,
                "message": "The price movement of Wave 5 is more than six times that of Wave 3",
            },
            "w35_b": {
                #   🌈 🟢 浪5的运行时间 不能大于 浪3的运行时间的 6 倍
                #   The maximum movement of Wave 5 is six times Wave 3 in both price and time.
                "waves": ["wave3", "wave5"],
                "function": lambda wave3, wave5: wave5.duration <= wave3.duration * 6,
                "message": "The duration of Wave 5 is more than six times that of Wave 3",
            },
            # "w35_3": {
            #     #   浪5最高价必须大于浪3最高价
            #     "waves": ["wave3", "wave5"],
            #     "function": lambda wave3, wave5: wave5.high > wave3.high,
            #     "message": "End of Wave5 is lower than End of Wave3",
            # },
            #
            #   w45
            #
            "w45_a": {
                #   🌈 🟢 浪5的价格波动（最高最低差绝对值） 必须大于 浪4的价格波动（最高最低差绝对值） x 70%
                #   Wave 5 must move by price more than 70% of Wave 4.
                #   (This is not gross movement. Only consider the end points of both Waves.)这句英文文档可能是错误的
                "waves": ["wave4", "wave5"],
                # "function": lambda wave4, wave5: wave5.length > wave4.length * 0.70,
                "function": lambda wave4, wave5: wave5.gross_price_movement > wave4.gross_price_movement * 0.70,
                "message": "The price movement of Wave 5 is less than 70% that of Wave 4",
            },
        }

        return conditions
