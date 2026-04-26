from __future__ import annotations
import copy

import numpy as np

from models.elliott_channel_points import ElliottChannelPoints
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from utils.geometry_util import GeometryUtil
from utils.normalization_util import NormalizationUtil
from dnextsutils.utils import DNextsSysUtil


#
#   楔形几何形状检查器
#
class DiagonalGeometryChecker:
    def __init__(self, elliott_wave: ElliottWave):
        """
        初始化楔形规则检查器

        :param subwaves: 一个包含 5 个波浪对象的列表，每个对象必须有 .high 和 .low 属性，且为数值类型
        """
        if not is_valid_elliott_wave(elliott_wave):
            raise TypeError(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: subwaves 必须是一个列表。")
        if elliott_wave.subwave_count != 5:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: subwaves 必须正好包含 5 个元素，对应浪1~浪5。"
            )

        #   深度拷贝一份数据，并且对 .timestamps_arr 做归一化处理
        self.elliott_wave = copy.deepcopy(elliott_wave)
        for wave in self.elliott_wave.subwaves:
            wave.timestamps_arr = NormalizationUtil.normalize_timestamps_with_prices(
                wave.timestamps_arr,
                wave.highs_arr,
            )

    #
    def _pattern_gross_movement(self) -> float:
        """
        计算整个 diagonal 形态的 gross movement。

        PDF 规则里的容差基准是整个形态的 gross movement，而不是
        各子浪 length 的平均值。
        """
        return float(sum(w.gross_price_movement for w in self.elliott_wave.subwaves))

    #
    def check_intersection_beyond_pattern(self, base_wave_count=4, std_threshold=0.5):
        """
        🧮 规则3 - 判断通道上下轨延长线交点的时间戳是否在浪5结束时间之后，且不超过4个浪的最大时间跨度。

        优化点：
        - 横坐标使用时间戳，符合行情实际时间序列
        - 计算最大浪时间跨度，做交点最大容忍限制

        动态调节 max_wave_count：
        - 根据波浪时间跨度的标准差调整 max_wave_count，
        - 波浪时间跨度分布越稳定（std越小），max_wave_count 越接近 base_wave_count；
        - 反之，std较大时，适当增大 max_wave_count 以放宽容忍度。

        :param base_wave_count: 基础的浪数倍数（默认4）
        :param std_threshold: 标准差阈值，用于调整比例（可根据需求调）
        :return: bool
        """
        # 使用统一的 diagonal 通道边界，避免 UPTREND / DOWNTREND 取点不一致。
        channel_points: ElliottChannelPoints = GeometryUtil.get_channel_points(elliott_wave=self.elliott_wave)
        if channel_points is None:
            return False

        k_up, b_up = GeometryUtil.get_line_params(
            p1=channel_points.upper_p1,
            p2=channel_points.upper_p2,
        )
        k_down, b_down = GeometryUtil.get_line_params(
            p1=channel_points.lower_p1,
            p2=channel_points.lower_p2,
        )

        if k_up is None or k_down is None:
            return False

        inter = GeometryUtil.get_line_intersection(k_up, b_up, k_down, b_down)
        if inter is None:
            return False

        x_intersect, _ = inter

        # 浪5结束时间戳
        wave5 = self.elliott_wave.subwaves[4]
        end_time_wave5 = wave5.timestamps_arr[-1]

        # ✅ 改进点：使用全体波浪时间跨度平均值作为限制单位
        durations = [w.timestamps_arr[-1] - w.timestamps_arr[0] for w in self.elliott_wave.subwaves]
        # median_duration = np.median(durations)
        std_duration = np.std(durations)

        # ✅ 动态计算倍数，std越大，倍数越大；越小，越接近base_wave_count
        # 这里用简单线性映射，也可以换成更复杂的函数
        if std_duration <= std_threshold:
            max_wave_count = base_wave_count
        else:
            # 例如 std是阈值的2倍，则扩大倍数1.5倍（示例，按需调整）
            factor = 1 + (std_duration - std_threshold) / std_threshold * 0.5
            max_wave_count = base_wave_count * factor

        # ✅
        sorted_durations = sorted(durations)
        if len(sorted_durations) > 2:
            # ⭐️ 防止极值抖动的影响：去掉最小值和最大值
            trimmed = sorted_durations[1:-1]
            robust_avg_duration = sum(trimmed) / len(trimmed)
        else:
            # 如果是两个元素，即：偶数个元素，取他们两个的平均值
            robust_avg_duration = np.median(sorted_durations)

        # 计算容忍时间界限
        max_future_time_limit = end_time_wave5 + max_wave_count * robust_avg_duration

        # 判断交点时间是否晚于浪5结束，且不超过浪5结束 + 4个浪最大跨度
        result = bool((x_intersect > end_time_wave5) and (x_intersect <= max_future_time_limit))
        return result

    #
    def check_channel_lines_converge(self):
        """
        📏 规则2：
        - 判断通道上下轨斜率同号且非水平
        - 判断是否相交

        优化点：
        - 使用时间戳作为横坐标，更准确判断斜率方向和相交情况
        """
        # 使用统一的上下轨边界计算斜率与交点
        channel_points: ElliottChannelPoints = GeometryUtil.get_channel_points(elliott_wave=self.elliott_wave)
        if channel_points is None:
            return False

        k_up, b_up = GeometryUtil.get_line_params(
            p1=channel_points.upper_p1,
            p2=channel_points.upper_p2,
        )
        k_down, b_down = GeometryUtil.get_line_params(
            p1=channel_points.lower_p1,
            p2=channel_points.lower_p2,
        )

        if k_up is None or k_down is None:
            return False

        # 斜率不能为0，排除水平线
        if abs(k_up) < 1e-10 or abs(k_down) < 1e-10:
            return False

        # # 斜率符号必须相同
        # if (k_up > 0 and k_down < 0) or (k_up < 0 and k_down > 0):
        #     return False
        # ✅ 判断斜率同号（收敛方向一致）
        if k_up * k_down < 0:
            return False

        #
        inter = GeometryUtil.get_line_intersection(k_up, b_up, k_down, b_down)
        if inter is None:
            return False

        return True

    #
    #   五浪中每一浪的最高点/低点都要落在通道线上，如果不落在线上，最多不超过 10% 的结构运行总量
    #
    def check_diagonals_within_channel(self, tolerance_ratio=0.1):
        """
        🔒 规则1：
        所有浪的高低点必须落在上下轨线组成的通道内，或距离通道边界不超过10% gross movement

        优化点：
        - 使用时间戳精确横坐标判断点位是否在通道内
        - 容差严格基于整个 diagonal 形态的 gross movement
        """
        channel_points: ElliottChannelPoints = GeometryUtil.get_channel_points(elliott_wave=self.elliott_wave)
        if channel_points is None:
            return False

        #
        upper_k, upper_b = GeometryUtil.get_line_params(p1=channel_points.upper_p1, p2=channel_points.upper_p2)
        lower_k, lower_b = GeometryUtil.get_line_params(p1=channel_points.lower_p1, p2=channel_points.lower_p2)
        if upper_k is None or lower_k is None:
            return False

        # PDF:
        # Diagonals must move within the two channel lines or be within
        # 10% of gross movement.
        gross_movement = self._pattern_gross_movement()
        tolerance = tolerance_ratio * gross_movement

        #
        for wave in self.elliott_wave.subwaves:
            # 遍历该浪所有蜡烛点
            # 获取索引 idx_start 到 idx_end 的所有元素（注意：切片的结束索引是 *不包含* 的）
            wave_timestamps_arr = wave.timestamps_arr[wave.idx_start : wave.idx_end + 1]
            wave_highs_arr = wave.highs_arr[wave.idx_start : wave.idx_end + 1]
            wave_lows_arr = wave.lows_arr[wave.idx_start : wave.idx_end + 1]
            for ts, high, low in zip(wave_timestamps_arr, wave_highs_arr, wave_lows_arr):
                upper_y_at_xts = upper_k * ts + upper_b
                lower_y_at_xts = lower_k * ts + lower_b

                dist_high_upper = high - upper_y_at_xts  # 价格高于上轨多少
                dist_low_lower = lower_y_at_xts - low  # 价格低于下轨多少

                if dist_high_upper > tolerance or dist_low_lower > tolerance:
                    # 超过容忍范围，判定不符合规则
                    return False

        return True

    def check_diagonals_within_channel_v2(self, tolerance_ratio=0.1):
        """
        【规则1改进版】检查所有浪是否在楔形通道内，允许一定的上下边界浮动容差。

        改进点：
        - 容差不再使用固定值（如平均波长），而是动态计算每个时间点对应通道上下轨之间的垂直高度。
        - 在此基础上允许向上、向下浮动 `tolerance_ratio` 比例（默认10%）。
        - 该方法更加几何合理，适应斜率收敛或扩张通道结构。

        :param tolerance_ratio: 容差比例，表示允许价格点超出通道边界的最大相对比例
        :return: bool，若所有波动都在允许的容差范围内返回 True，否则 False
        """
        # 取出关键参考浪，用于构建上下轨通道（通常是：上轨用浪1和3的高点，下轨用浪2和4的低点）
        channel_points: ElliottChannelPoints = GeometryUtil.get_channel_points(elliott_wave=self.elliott_wave)
        if channel_points is None:
            return False

        # 计算上轨和下轨的直线参数（斜率k、截距b）
        upper_k, upper_b = GeometryUtil.get_line_params(p1=channel_points.upper_p1, p2=channel_points.upper_p2)
        lower_k, lower_b = GeometryUtil.get_line_params(p1=channel_points.lower_p1, p2=channel_points.lower_p2)
        if upper_k is None or lower_k is None:
            # 若上下轨中有垂直线（理论上不该出现），直接判定不符合楔形
            return False

        # 遍历所有浪
        for wave in self.elliott_wave.subwaves:
            # 遍历该浪的每个蜡烛点（包含时间戳、高点、低点）
            # 获取索引 idx_start 到 idx_end 的所有元素（注意：切片的结束索引是 *不包含* 的）
            wave_timestamps_arr = wave.timestamps_arr[wave.idx_start : wave.idx_end + 1]
            wave_highs_arr = wave.highs_arr[wave.idx_start : wave.idx_end + 1]
            wave_lows_arr = wave.lows_arr[wave.idx_start : wave.idx_end + 1]
            for ts, high, low in zip(wave_timestamps_arr, wave_highs_arr, wave_lows_arr):
                # 对应时间点计算上轨和下轨的y值（即该时间点的通道边界）
                upper_y = upper_k * ts + upper_b
                lower_y = lower_k * ts + lower_b

                # 通道当前垂直高度（即该时间点上下轨的价格差）
                channel_height = upper_y - lower_y

                # 容差区间：在该点的通道上下边界基础上允许浮动 10%
                tolerance = tolerance_ratio * channel_height

                # 检查当前蜡烛的高点是否超过上轨 + 容差
                if high > upper_y + tolerance:
                    return False

                # 检查当前蜡烛的低点是否低于下轨 - 容差
                if low < lower_y - tolerance:
                    return False

        # 所有点都在允许容差范围内，符合规则
        return True

    #
    def check_all_rules(self) -> bool:
        """
        统一调用全部规则函数，全部满足才返回 True
        """

        results = {
            # 浪移动是否在通道内或允许误差内
            "check_diagonals_within_channel": self.check_diagonals_within_channel(),
            "check_diagonals_within_channel_v2": self.check_diagonals_within_channel_v2(),
            # 通道线是否收敛且斜率同向且非水平
            "check_channel_lines_converge": self.check_channel_lines_converge(),
            # 通道交点是否在浪5之后且不超过4个浪长度
            "check_intersection_beyond_pattern": self.check_intersection_beyond_pattern(),
        }
        results["result"] = bool(all(results.values()))  # 所有值是否都为 True

        #
        return results
