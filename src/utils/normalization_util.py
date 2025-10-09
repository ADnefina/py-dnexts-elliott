from typing import Optional
import numpy as np


class NormalizationUtil:

    @staticmethod
    def normalize_timestamps_with_prices(
        timestamps: np.ndarray,
        prices: np.ndarray,
        to_int: bool = False,
    ) -> Optional[np.ndarray]:
        """
        将毫秒级时间戳归一化到与价格相近的数量级，并拟合直线。

        参数:
            timestamps: numpy array or list, 毫秒级时间戳
            prices: numpy array or list, 对应价格
            to_int: bool = False, 是否将返回结果转位 int

        返回:
            timestamps_scaled: 归一化后的时间戳
        """
        if not isinstance(timestamps, np.ndarray):
            return None
        if not isinstance(prices, np.ndarray):
            return None
        if len(timestamps) == 0 or len(timestamps) != len(prices):
            return None

        #
        timestamps = np.array(timestamps, dtype=np.float64)
        prices = np.array(prices, dtype=np.float64)

        # 基本校验
        if timestamps.ndim != 1 or prices.ndim != 1:
            return None
        if len(timestamps) == 0 or len(timestamps) != len(prices):
            return None

        # 计算沿数组顺序的累积时间距离（非负、单调递增）
        step_dists = np.abs(np.diff(timestamps))
        cumulative = np.concatenate(([0.0], np.cumsum(step_dists)))  # 长度与输入相同
        time_span = cumulative[-1]
        if time_span == 0:
            # 所有时间戳相同，无法缩放成有序序列
            return None

        price_min = prices.min()
        price_max = prices.max()
        price_span = price_max - price_min

        # 将累积距离映射到 price 区间 [price_min, price_max]
        timestamps_scaled = price_min + (cumulative / time_span) * price_span

        # 四舍五入到最近整数
        if to_int:
            timestamps_scaled = np.rint(timestamps_scaled).astype(np.int64)

        #
        return timestamps_scaled
