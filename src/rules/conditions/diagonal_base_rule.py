from enums.enum_wave_type import EnumWaveExtendedType
from rules.wave_rule import WaveRule


#
#   楔形规则（基础）
#
class DiagonalBaseRule(WaveRule):

    #
    #   构造函数
    #
    def __init__(self):
        super().__init__(EnumWaveExtendedType.DIAGONAL_BASE.value)

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        # condition returns TRUE -> no exit
        #   w 开头的 key 表示英文文档里的规则
        #   p 开头的 key 表示非英文文档里要求的
        conditions = {
            "w12_a": {
                #   🌈💎 浪2的结构运行总量 必须小于 浪1
                "waves": ["wave1", "wave2"],
                "function": lambda wave1, wave2: wave2.gross_price_movement < wave1.gross_price_movement,
                "message": "The gross price movement of Wave 2 is longer than that of Wave 1",
            },
            # "p12_b": {
            #     "waves": ["wave1", "wave2"],
            #     "function": lambda wave1, wave2: wave2.low > wave1.low,
            #     "message": "End of Wave2 is lower than Start of Wave1.",
            # },
            # "p12_c": {
            #     "waves": ["wave1", "wave2"],
            #     "function": lambda wave1, wave2: wave2.length >= 0.2 * wave1.length,
            #     "message": "Wave2 is shorten than 20% of Wave1.",
            # },
            # "p12_d": {
            #     "waves": ["wave1", "wave2"],
            #     "function": lambda wave1, wave2: 9 * wave2.duration > wave1.duration,
            #     "message": "Wave2 is longer than 9x Wave1",
            # },
            # #   w1234
            # "p1234_a": {
            #     "waves": ["wave1", "wave2", "wave3", "wave4"],
            #     "function": lambda wave1, wave2, wave3, wave4: self.slope(wave2.idx_end, wave4.idx_end, wave2.low, wave4.low)
            #     > self.slope(wave1.idx_end, wave3.idx_end, wave1.high, wave3.high)
            #     and self.slope(wave1.idx_end, wave3.idx_end, wave1.high, wave3.high) > 0,
            #     "message": "Trend lines of Wave1-3 and Wave2-4 not forming Leading Diagonal.",
            # },
            #   w135
            "w135_a": {
                #   🌈💎 浪3的长度（length = high - low）不得同时短于浪1和浪5
                #   Wave 3 must not be shorter than both Waves 1 and 5.
                "waves": ["wave1", "wave3", "wave5"],
                "function": lambda wave1, wave3, wave5: not (wave3.length < wave1.length and wave3.length < wave5.length),
                "message": "Wave 3 is shorter than both Wave 1 and Wave 5",
            },
            "w135_b": {
                #   🌈💎 浪5的结构运行总量在与浪1和浪3比较时，绝不能是最长的一浪
                "waves": ["wave1", "wave3", "wave5"],
                "function": lambda wave1, wave3, wave5: wave5.gross_price_movement
                <= max(wave1.gross_price_movement, wave3.gross_price_movement),
                "message": "The gross price movement of Wave 5 is the longest when compared to Waves 1 and 3",
            },
            #   w13
            # "p13_a": {
            #     "waves": ["wave1", "wave3"],
            #     "function": lambda wave1, wave3: wave3.high > wave1.high,
            #     "message": "End of Wave3 is lower than End of Wave1",
            # },
            # "p13_b": {
            #     "waves": ["wave1", "wave3"],
            #     "function": lambda wave1, wave3: wave3.length >= wave1.length / 3.0,
            #     "message": "Wave3 is shorter than 1/3 of Wave1",
            # },
            # "p13_c": {
            #     "waves": ["wave1", "wave3"],
            #     "function": lambda wave1, wave3: 7 * wave3.duration > wave1.duration,
            #     "message": "Wave3 more than 7 times longer than Wave1.",
            # },
            #   w14
            "w14_a": {
                #   🌈💎 浪4可以进入浪1的区间，但绝对不能超越浪1的起点
                #   牛市中（上涨趋势）：浪1是整个上涨趋势中的第一段上升浪。因此，浪1的起点是这段上升趋势中的最低价格。
                #   熊市中（下跌趋势）：浪1是整个下跌趋势中的第一段下降浪。因此，浪1的起点是这段下跌趋势中的最高价格。
                "waves": ["wave1", "wave4"],
                "function_up": lambda wave1, wave4: (wave4.low > wave1.low),
                "function_down": lambda wave1, wave4: (wave4.high < wave1.high),
                "message": "Wave 4 is not allowed to go beyond the beginning of Wave 1",
            },
            # #   w15
            # "p15_a": {
            #     "waves": ["wave1", "wave5"],
            #     "function": lambda wave1, wave5: wave5.length < 2.0 * wave1.length,
            #     "message": "Wave5 is longer (value wise) than 2.0 x Wave1",
            # },
            # "p15_b": {
            #     "waves": ["wave1", "wave5"],
            #     "function": lambda wave1, wave5: wave5.length > 0.70 * wave1.length,
            #     "message": "Wave5 is shorter (value wise) than 0.70 x Wave1",
            # },
            #   w23
            "w23_a": {
                #   🌈💎 浪3的 结构运行总量 必须大于浪2
                "waves": ["wave2", "wave3"],
                "function": lambda wave2, wave3: wave3.gross_price_movement > wave2.gross_price_movement,
                "message": "The gross price movement of Wave 3 is shorter than that of Wave 2",
            },
            #   w234
            "w234_a": {
                #   🌈💎 重叠（overlap）：第4浪的底部必须进入第2浪的价格区间；
                #      或者接近重叠：即便没有实际重叠，二者之间的价格间距也必须小于等于第3浪长度的10%；
                "waves": ["wave2", "wave3", "wave4"],
                "function": lambda wave2, wave3, wave4: wave4.is_overlap(wave2.high, wave2.low)
                or wave4.gap(wave2.high, wave2.low) <= wave3.length * 0.1,
                "message": "Wave 4 did not overlap with Wave 2, or the distance between them was no less than 10% of the length of Wave 3",
            },
            #   w24
            "w24_a": {
                #   🌈💎 浪4的运行时间必须在浪2运行时间的10%到10倍之间。
                "waves": ["wave2", "wave4"],
                "function": lambda wave2, wave4: wave2.duration * 0.1 <= wave4.duration <= wave2.duration * 10,
                "message": "The duration of Wave 4 does not fall within 10% to 10 times the duration of Wave 2",
            },
            #   w345
            "w345_a": {
                #   🌈💎 浪5的最短运行时间不得少于浪4的10%，最长运行时间不得超过浪3的5倍
                "waves": ["wave3", "wave4", "wave5"],
                "function": lambda wave3, wave4, wave5: 0.1 * wave4.duration <= wave5.duration <= 5 * wave3.duration,
                "message": "The minimum duration of Wave 5 is less than 10% of Wave 4, or the maximum duration exceeds 5 times that of Wave 3",
            },
            #   w35
            "w35_a": {
                #   🌈💎 浪5的 结构运行总量 始终小于浪3
                "waves": ["wave3", "wave5"],
                "function": lambda wave3, wave5: wave5.gross_price_movement < wave3.gross_price_movement,
                "message": "The gross price movement of Wave 5 was not less than that of Wave 3",
            },
            # "p35_b": {
            #     "waves": ["wave3", "wave5"],
            #     "function": lambda wave3, wave5: wave3.high < wave5.high,
            #     "message": "End of Wave5 is lower than End of Wave3",
            # },
            # "p35_c": {
            #     "waves": ["wave3", "wave5"],
            #     "function": lambda wave3, wave5: wave5.length < wave3.length,
            #     "message": "Wave5 is not shorter (value wise) than Wave3",
            # },
            #   w45
            "w45_a": {
                #   🌈💎 浪5的 结构运行总量 必须至少达到浪4的80%
                #   Wave 5 must be at least 80% of Wave 4 by price.
                "waves": ["wave4", "wave5"],
                "function": lambda wave4, wave5: wave5.gross_price_movement >= wave4.gross_price_movement * 0.8,
                "message": "The gross price movement of Wave 5 did not reach 80% of Wave 4",
            },
        }

        return conditions

    def slope(self, x1: int, x2: int, y1: float, y2: float):
        """
        returns the slope between two data points

                ^
             y2 |                    P2
                |                  /
                |                /
                |              /
                |            /
             y1 |          P1
                |
                ---------------------------------------------------->
                           x1        x2

        :param x1:
        :param x2:
        :param y1:
        :param y2:
        :return:
        """
        delta_x = x2 - x1
        delta_y = y2 - y1

        return delta_y / delta_x
