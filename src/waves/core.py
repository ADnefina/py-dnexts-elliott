from typing import Tuple, Union
from numba import njit, prange
import numpy as np


#
#   AD博士核心算法：
#   正常情况下，浪1，浪3 的最低价格是第一根蜡烛的low，最高价格是最后一个蜡烛的high
#
#   牛市中：
#       如果 1w 级别的 浪1 失败（浪1失败的意思是：浪1的第5个子浪的最后一个蜡烛的high不是浪1-5子浪的最高价格）
#       1w 级别的 浪1-5子浪 失败，就能大概率判断 1w 级别的大趋势是空；此时，1w 级别的上涨趋势彻底扭转为熊市
#


#
#   失败的第五浪（Truncated Fifth Wave）
#
#   ✅ 驱动浪失败的定义：
#   在一个完整的五浪推动结构中（1-2-3-4-5），正常情况下，第5浪会超过第3浪的终点（即创新高或创新低）。
#   但在某些情况下，第5浪没有超过第3浪的终点，甚至在第3浪终点之下就结束了，这种现象就是“驱动浪失败”。
#
#   📉 举例说明（上升趋势）：
#   第1浪上涨
#   第2浪回调
#   第3浪强劲上涨，突破第1浪高点
#   第4浪回调但不低于第1浪高点
#   第5浪尝试上涨，但没能突破第3浪高点就回落 → 这是一个失败的驱动浪
#
#   🧠 驱动浪失败的意义：
#   市场动能枯竭的信号：第5浪无法创新高，表明买盘力量已经显著减弱。
#   趋势反转的前兆：失败浪之后往往伴随的是一个快速、深度的修正浪（ABC），有时是趋势彻底的反转。
#   情绪上的不对称：虽然市场尝试继续推高（或压低），但参与者信心不足，形成短命的第5浪。
#
#   📌 驱动浪失败的典型特征：
#   发生在牛市或熊市的后期；
#   第3浪异常强劲，第5浪却异常疲弱；
#   第5浪结束在第3浪终点之内；
#   紧随其后的A浪（或C浪）回调幅度较大、速度较快。
#
#   📊 图形对比：
#   正常推动浪              失败推动浪（驱动浪失败）
#   ------------------------------------------------------------
#   第5浪 > 第3浪高点       第5浪 ≤ 第3浪高点
#   动能强 → 高点延伸       动能弱 → 高点无力突破
#   趋势可能持续	        趋势即将反转或快速调整
#


#
#   探测“持续上涨，直到不再上涨”的局部高点
#   一旦出现不再创新高的情况，立即返回当前的最高点与其索引
#
#   @param lows_arr: 包含所有低点的数组
#   @param highs_arr: 包含所有高点的数组
#   @param [idx_start]: 起始索引
#   @returns (peak, peak_idx): 局部高点的数值与索引
#
# @njit(cache=True, fastmath=True)
@njit
def find_peak(lows_arr: np.ndarray, highs_arr: np.ndarray, idx_start: int = 0, tolerance: float = 0.001) -> Tuple[float, int]:
    """
    寻找从起点开始的持续上涨波段中第一个“不再创新高”的局部高点。
    在牛市中：
    1，单一上涨波浪的第一根蜡烛的 low 是该浪最低价格，其他所有蜡烛的 low 都不能低于第一根蜡烛的 low；
    2，单一上涨波浪的最后一根蜡烛的 high 是该浪的最高价格。

    参数：
        lows_arr (np.ndarray): 低点数组
        highs_arr (np.ndarray): 高点数组
        idx_start (int): 开始索引
        min_candles (int): 至少上涨多少根蜡烛才认为有效；0 表示不限制
        tolerance (float): 容忍价格不变的范围（如 0.001 = 0.1%）

    返回：
        (float, int): 局部高点及其索引；无效返回 (0.0, -1)
    """
    # if not isinstance(lows_arr, np.ndarray):
    #     return 0.0, -1
    # if not isinstance(highs_arr, np.ndarray):
    #     return 0.0, -1

    highs_len = len(highs_arr)
    if idx_start < 0 or idx_start >= highs_len or 0 == highs_len:
        return 0.0, -1

    #
    # high = highs_arr[idx_start]
    #   因为在查找 idx_start 的时候用的是 lows_arr，找到该波浪的起步索引值
    high = lows_arr[idx_start]
    high_idx = idx_start

    for idx in range(idx_start + 1, highs_len):
        act_high = highs_arr[idx]

        if act_high >= high * (1 - tolerance):
            #   必须保证 act_low 不能低于 low_at_start
            #   局部创新高或者持平
            high = act_high
            high_idx = idx
        else:
            #   🧠 不再创新高；趋势被破坏，跳出循环
            break

    if high_idx > idx_start:
        return high, high_idx
    else:
        return 0.0, -1


#
#   在一组“高点”数据中，从给定索引开始，寻找突破前一个高点（prev_high）之后的“下一个高点”及其索引。
#   具体逻辑：
#   跳过还没有突破 prev_high 的数据点；
#   一旦找到突破点，开始追踪后续更高的高点；
#   一旦遇到“高点开始回落”的迹象，就返回当前的高点和其索引；
#   如果直到结尾也没有找到符合条件的点，返回 (None, None)。
#
@njit
def find_next_higher_peak(
    lows_arr: np.ndarray,
    highs_arr: np.ndarray,
    idx_start: int = 0,
    prev_high: float = 0,
    retrace_threshold: float = 0.618,
    tolerance: float = 0.001,
) -> Tuple[float, int]:
    """
    从指定起点 `idx_start` 开始，在 high 值序列中寻找突破前一个高点 (`prev_high`) 后，
    首个“趋势回落”前的最高点及其索引。

    逻辑说明：
    1. 跳过所有未突破 prev_high 的数据；
    2. 一旦出现突破，开始追踪更高的高点；
    3. 一旦后续某个 high 值未能创新高，认为趋势回落，返回之前记录的最高点；
    4. 如果遍历结束都未发现回落，则返回 None 状态（这里用 0.0, -1 表示，兼容 Numba）。

    参数：
        highs_arr (np.ndarray): 高点数组（如 K 线图中的 high 值）；
        idx_start (int): 起始索引；
        prev_high (float): 上一个波段的高点，用于判断是否突破。
        retrace_threshold (float): 若回调比例超过此数则放弃（如 0.618）
        tolerance (float): 持平容忍度

    返回：
        Tuple[float, int]: 找到的下一个高点及其索引；如果没找到，返回 (0.0, -1)
    """
    # if not isinstance(lows_arr, np.ndarray):
    #     return 0.0, -1
    # if not isinstance(highs_arr, np.ndarray):
    #     return 0.0, -1

    highs_len = len(highs_arr)
    if idx_start < 0 or idx_start >= highs_len or 0 == highs_len:
        return 0.0, -1

    high = 0.0  # 当前追踪到的最高 high 值（在突破之后更新）
    high_idx = -1  # 记录对应的索引，初始设为 -1 表示“未找到”
    prev_high_reached = False  # 是否已经突破 prev_high 的标志
    low_since_breakout = np.inf  #   float("inf")，float("inf") 改成 np.inf 优化运行速度

    for idx in range(idx_start + 1, highs_len):
        act_high = highs_arr[idx]
        act_low = lows_arr[idx]

        if not prev_high_reached:
            #   阶段1:
            #   如果尚未突破 prev_high，跳过较小的高点
            #   >= 表示价格即使相同也认为是突破
            if act_high > prev_high * (1 - tolerance):
                #   记录突破的价格
                high = act_high
                high_idx = idx

                # 出现突破：标志设为 True，记录第一个突破的高点
                prev_high_reached = True
                low_since_breakout = act_low
        else:
            #   阶段2:
            #   更新最低点

            if act_low < low_since_breakout:
                low_since_breakout = act_low

            #
            # ⭐️ 在未完成的波浪中使用斐波那契回调比例判断是否过度回调不合理，待深度思考后再说
            #
            # 回调比例判断（斐波那契标准）
            # retrace_ratio = (high - low_since_breakout) / (high - prev_high) if high > prev_high else 0
            # if retrace_ratio > retrace_threshold:
            #     return 0.0, -1  # 超过回撤限制，趋势破坏

            #   如果当前高点仍然在创新高，则更新记录
            if act_high > high * (1 - tolerance):
                high = act_high
                high_idx = idx
            else:
                #   如果当前高点未能创新高，认为趋势开始回落
                break

    # 遍历结束，若已找到突破点，则返回最高点
    if high_idx != -1:
        return high, high_idx

    # 没有找到突破点，返回默认无效标志
    return 0.0, -1


#
#   从给定索引开始，沿着时间序列向后查找“连续下降的最低点”，一旦遇到不再下降的点就停止，返回当前的最低值和它的索引
#
@njit
def find_valley(lows_arr: np.array, highs_arr: np.array, idx_start, tolerance: float = 0.001) -> Tuple[float, int]:
    """
    从给定索引开始，沿着时间序列向后查找“连续下降的最低点”。
    查找过程使用 lows_arr（低点数组）来判断是否在下降。
    一旦发现当前点不低于之前的最低点，则视为下降趋势终止。
    返回在下降趋势中观察到的最低值及其索引。

    寻找从起点开始持续下跌波段中第一个“不再创新低”的局部低点。

    参数：
        lows_arr (np.ndarray): 低点数组
        idx_start (int): 开始索引
        min_candles (int): 最小下跌蜡烛数量
        tolerance (float): 容忍价格持平

    返回：
        (float, int): 局部最低点及其索引；失败返回 (0.0, -1)
    """
    # if not isinstance(lows_arr, np.ndarray):
    #     return 0.0, -1
    # if not isinstance(highs_arr, np.ndarray):
    #     return 0.0, -1

    lows_len = len(lows_arr)
    if idx_start < 0 or idx_start >= lows_len or 0 == lows_len:
        return 0.0, -1

    # low = lows_arr[idx_start]
    #   因为在查找 idx_start 的时候用的是 highs_arr，找到该波浪的起步索引值
    low = highs_arr[idx_start]
    low_idx = idx_start

    for idx in range(idx_start + 1, lows_len):
        act_low = lows_arr[idx]

        if act_low < low * (1 + tolerance):
            #   如果当前 lows_arr 的值比我们当前记录的 low 更低，就更新。
            low = act_low  # min(low, act_low)
            low_idx = idx
        else:
            #   ⛔ 价格不再创新低，趋势结束
            #   一旦当前的值不再比 low 更低，就认为趋势可能结束，提前返回当前最低值和对应索引。
            break

    #
    if low_idx > idx_start:
        return low, low_idx
    else:
        return 0.0, -1


#
#   在价格向下突破前低之后，识别下一个更低的结构性低点。
#   在价格向下跌破一个既定低点（prev_low）之后，识别下一个更低的有效低点，并返回该低点及其位置。
#   用来判断：下跌趋势是否延续，并且新低点在哪儿形成。
#
@njit
def find_next_lower_valley(
    lows_arr: np.array,
    highs_arr: np.array,
    idx_start: int,
    prev_low: float,
    retrace_threshold: float = 0.5,
    tolerance: float = 0.001,
) -> Tuple[float, int]:
    """
    在价格跌破或等于 prev_low 后，寻找下一个更低的结构性低点，并返回该低点及其索引位置。

    参数:
        lows_arr (np.ndarray): 低点序列数组
        highs_arr (np.ndarray): 高点序列数组（本函数暂未使用，预留接口）
        idx_start (int): 搜索起始索引位置，从此位置之后开始判断
        prev_low (float): 已被跌破或等于的前一个低点，用于触发新结构低点寻找
        retrace_threshold (float): 回升比例上限（高点反弹超过此比率则中断）
        tolerance (float): 价格持平容忍

    返回:
        Tuple[float, int]:
            - 找到结构性低点时，返回 (低点值, 低点索引)
            - 未找到结构性低点时，返回 (0.0, -1) 作为无效标识
    """
    # if not isinstance(lows_arr, np.ndarray):
    #     return 0.0, -1
    # if not isinstance(highs_arr, np.ndarray):
    #     return 0.0, -1

    lows_len = len(lows_arr)
    if idx_start < 0 or idx_start >= lows_len or 0 == lows_len:
        return 0.0, -1

    # low = highs_arr[idx_start]
    # 初始化为当前起点 low 值，后续用来比较是否进一步创新低
    low = 0.0
    low_idx = -1  # 标记未找到
    prev_low_reached = False  # 状态标志：是否已经跌破 prev_low
    high_since_breakdown = -np.inf  # float("-inf")

    # 从 idx_start 后一个位置开始遍历 lows_arr，寻找新结构低点

    for idx in range(idx_start + 1, lows_len):
        act_low = lows_arr[idx]
        act_high = highs_arr[idx]

        if not prev_low_reached:
            # 阶段 1：
            # 等待首次跌破或等于 prev_low
            # 当当前低点小于或等于 prev_low，标记为首次跌破，开始进入寻找更低低点阶段
            # <= 的意思是认可同样的价格也算创新低
            if act_low < prev_low * (1 + tolerance):
                prev_low_reached = True
                low = act_low  # 记录首次跌破时的低点值
                low_idx = idx  # 记录首次跌破时的低点索引
        else:
            #   阶段 2：
            #   已经跌破 prev_low，继续寻找更低的低点或确认结构形成

            if act_high > high_since_breakdown:
                high_since_breakdown = act_high

            # ⭐️ 算法不太合理
            # retrace_ratio = (high_since_breakdown - low) / (prev_low - low) if prev_low > low else 0
            # if retrace_ratio > retrace_threshold:
            #     return 0.0, -1

            if act_low < low * (1 + tolerance):
                # 发现新的更低点或持平低点，更新 low 和 low_idx
                low = act_low  # min(low, act_low)
                low_idx = idx
            else:
                # 当前低点高于已记录的低点，视为结构性低点形成，提前返回
                break

    #   如果遍历结束仍未找到或确认低点结构，返回空
    if low_idx != -1:
        return low, low_idx

    #
    return 0.0, -1


############################################################
#   并行计算
############################################################


#   并行计算
@njit(parallel=True, cache=True, fastmath=True)
def batch_find_peaks(lows_arr: np.ndarray, highs_arr: np.ndarray, starts: np.ndarray, tolerance: float = 0.001) -> np.ndarray:
    """
    返回 shape (len(starts), 2) 的数组，每行 (peak_value, peak_idx)
    """
    m = len(starts)
    out = np.empty((m, 2), dtype=np.float64)
    for i in prange(m):
        s = starts[i]
        pv, pi = find_peak(lows_arr=lows_arr, highs_arr=highs_arr, idx_start=s, tolerance=tolerance)
        out[i, 0] = pv
        out[i, 1] = float(pi)
    return out


#   并行计算
@njit(parallel=True, cache=True, fastmath=True)
def batch_find_next_higher_peaks(
    lows_arr: np.ndarray,
    highs_arr: np.ndarray,
    starts: np.ndarray,
    prev_highs: np.ndarray,
    retrace_threshold: float = 0.618,
    tolerance: float = 0.001,
) -> np.ndarray:
    """
    对每一对 (start, prev_high) 返回下一个高点 (value, idx)
    """
    m = len(starts)
    out = np.empty((m, 2), dtype=np.float64)
    for i in prange(m):
        s = starts[i]
        ph = prev_highs[i]
        pv, pi = find_next_higher_peak(lows_arr, highs_arr, s, ph, retrace_threshold, tolerance)
        out[i, 0] = pv
        out[i, 1] = float(pi)
    return out


#   并行计算
@njit(parallel=True, cache=True, fastmath=True)
def batch_find_valleys(lows_arr: np.ndarray, highs_arr: np.ndarray, starts: np.ndarray, tolerance: float = 0.001) -> np.ndarray:
    m = len(starts)
    out = np.empty((m, 2), dtype=np.float64)
    for i in prange(m):
        s = starts[i]
        v, vi = find_valley(lows_arr, highs_arr, s, tolerance)
        out[i, 0] = v
        out[i, 1] = float(vi)
    return out


#   并行计算
@njit(parallel=True, cache=True, fastmath=True)
def batch_find_next_lower_valleys(
    lows_arr: np.ndarray,
    highs_arr: np.ndarray,
    starts: np.ndarray,
    prev_lows: np.ndarray,
    retrace_threshold: float = 0.5,
    tolerance: float = 0.001,
) -> np.ndarray:
    m = len(starts)
    out = np.empty((m, 2), dtype=np.float64)
    for i in prange(m):
        start = starts[i]
        pl = prev_lows[i]
        v, vi = find_next_lower_valley(lows_arr, highs_arr, start, pl, retrace_threshold, tolerance)
        out[i, 0] = v
        out[i, 1] = float(vi)
    return out


############################################################
#   并行计算 辅助函数
############################################################


def prepare_batch_data(arr: np.ndarray, dtype: Union[np.float64, np.int64] = np.float64) -> np.ndarray:
    """
    np.ascontiguousarray
    1，保证内存连续性（contiguous）
    2，确保数据类型一致
    3，避免不必要的数据复制
    """
    return np.ascontiguousarray(arr, dtype=dtype)
