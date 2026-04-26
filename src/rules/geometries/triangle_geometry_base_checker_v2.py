from __future__ import annotations
import copy
import math
from typing import Dict, Tuple, List


from models.candle import Candle
from models.elliott_wave import ElliottWave
from dnextsutils.enums import DNextsEnumMarketTrend, is_valid_dnexts_enum_market_trend
from dnextsutils.enums import is_valid_dnexts_enum_timeframe
from dnextsutils.enums import DNextsEnumWaveType, is_valid_dnexts_enum_wave_type
from utils.geometry_util import GeometryUtil
from utils.normalization_util import NormalizationUtil
from dnextsutils.utils import DNextsSysUtil


#
#   三角形几何规则验证
#
class TriangleGeometryBaseCheckerV2:

    def __init__(
        self,
        elliott_wave: ElliottWave,
    ):
        """
        初始化：接受一个包含5个 MonoWave（A、B、C、D、E）的列表。

        参数:
            monowaves: List[MonoWave] 长度必须为 5，按顺序对应 A, B, C, D, E 波。
        """
        if not isinstance(elliott_wave.subwaves, list) or 5 != len(elliott_wave.subwaves):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: 必须提供五个 MonoWave 代表 A, B, C, D, E 波浪"
            )
        if not is_valid_dnexts_enum_timeframe(elliott_wave.timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid timeframe={elliott_wave.timeframe}"
            )
        if not is_valid_dnexts_enum_market_trend(elliott_wave.market_trend):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid market_trend={elliott_wave.market_trend}"
            )
        if not is_valid_dnexts_enum_wave_type(elliott_wave.wave_type):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid wave_type={elliott_wave.wave_type}"
            )

        #
        self.wave_labels = ["A", "B", "C", "D", "E"]
        self.elliott_wave = copy.deepcopy(elliott_wave)

        #
        #   waves: MonoWave
        #   candles: 每个波段包含的K线数据，例如 {'A': [Candle, ...], 'B': [...], ...}
        #   highs: 每个波段的最高价及其在该波段内的索引，例如 {'A': (high, index)}
        #   lows: 每个波段的最低价及其在该波段内的索引，例如 {'A': (low, index)}
        #
        self.waves: Dict[str, List[Candle]] = {}
        self.candles: Dict[str, List[Candle]] = {}
        self.highs: Dict[str, Tuple[float, int]] = {}  #   Dict[ key, Tuple[price,index]]
        self.lows: Dict[str, Tuple[float, int]] = {}

        #
        self.__extract_wave_data()

    def __extract_wave_data(self):
        """
        从每个 MonoWave 中提取出 highs/lows 和每根K线组成的 Candle 列表
        """
        for idx, mw in enumerate(self.elliott_wave.subwaves):
            #   根据价格把毫秒级的 timestamp 归一化处理
            normalized_timestamps_arr = NormalizationUtil.normalize_timestamps_with_prices(
                timestamps=mw.timestamps_arr, prices=mw.highs_arr
            )
            self.elliott_wave.subwaves[idx].timestamps_arr = normalized_timestamps_arr

        for label, mw in zip(self.wave_labels, self.elliott_wave.subwaves):
            candles = []
            opens_arr = mw.opens_arr[mw.idx_start : mw.idx_end + 1]
            highs_arr = mw.highs_arr[mw.idx_start : mw.idx_end + 1]
            lows_arr = mw.lows_arr[mw.idx_start : mw.idx_end + 1]
            closes_arr = mw.closes_arr[mw.idx_start : mw.idx_end + 1]
            timestamps_arr = mw.timestamps_arr[mw.idx_start : mw.idx_end + 1]

            #   构建全新的 candles（包含归一化处理后的 timestamps）
            for _open, _high, _low, _close, _ts in zip(opens_arr, highs_arr, lows_arr, closes_arr, timestamps_arr):
                candles.append(Candle(open=_open, high=_high, low=_low, close=_close, timestamp=int(_ts)))

            self.waves[label] = mw
            self.candles[label] = candles
            self.highs[label] = (float(mw.high), mw.high_idx - mw.idx_start)
            self.lows[label] = (float(mw.low), mw.low_idx - mw.idx_start)

    @staticmethod
    def __get_price_range(high: float, low: float) -> float:
        """返回某波段的价格幅度"""
        return abs(high - low)

    def __get_timestamp(self, wave: str, idx: int) -> int:
        """
        辅助函数：获取指定波段指定索引的时间戳
        """
        return self.candles[wave][idx].timestamp

    #
    #   获取 A、C，B、D 四个点的坐标
    #
    def __get_ac_bd_points(self) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
        if DNextsEnumMarketTrend.UPTREND == self.elliott_wave.market_trend:
            #   牛市/上涨趋势：
            #   AC 线在上面 🆙
            point_a = (self.__get_timestamp(wave="A", idx=self.highs["A"][1]), self.highs["A"][0])  #   (x,y)
            point_c = (self.__get_timestamp(wave="C", idx=self.highs["C"][1]), self.highs["C"][0])  #   (x,y)

            #   BD 线在下面 🔻
            point_b = (self.__get_timestamp(wave="B", idx=self.lows["B"][1]), self.lows["B"][0])
            point_d = (self.__get_timestamp(wave="D", idx=self.lows["D"][1]), self.lows["D"][0])
        else:
            #   熊市/下跌趋势：
            #   AC 线在下面 🔻
            point_a = (self.__get_timestamp(wave="A", idx=self.lows["A"][1]), self.lows["A"][0])
            point_c = (self.__get_timestamp(wave="C", idx=self.lows["C"][1]), self.lows["C"][0])

            #   BD 线在上面 🆙
            point_b = (self.__get_timestamp(wave="B", idx=self.highs["B"][1]), self.highs["B"][0])
            point_d = (self.__get_timestamp(wave="D", idx=self.highs["D"][1]), self.highs["D"][0])

        #
        return (point_a, point_c, point_b, point_d)

    #
    #   The channel lines must either converge or diverge. They cannot be parallel.
    #   💎 通道线必须呈现收敛或发散状态，不能保持平行
    #
    def is_valid_channel(self) -> bool:
        """
        规则1：💎 通道线（A-C 与 B-D）必须呈现收敛或发散状态，不能保持平行


        函数逻辑：
        ----------
        - 通道线 A-C 和 B-D 在三角形（或通道）结构中必须 **不是平行的**；
        - 若这两条线平行，则无法定义“收敛”或“发散”，此类结构无几何意义；
        - 因此，需计算两条线的角度差（用反正切 arctangent 获得斜率角）；
        - 若角度差大于某个最小阈值（此处为 0.5°），则认为两线 **有效分离**；

        返回值：
        ----------
        bool
            若角度差大于 0.5°，返回 True，表示有效通道；
            否则返回 False，认为无效（几乎平行）。

        注意事项：
        ----------
        - self.timeframe 解决了由于 timestamp 太大造成的斜率精度过低问题；
        - atan 比较角度而非直接比较斜率，避免了斜率单位尺度不一致的影响。

        返回：
            True 表示合法，False 表示两通道平行
        """
        #   获取四个点的坐标
        point_a, point_c, point_b, point_d = self.__get_ac_bd_points()

        # 计算斜率
        if point_c[0] == point_a[0] or point_d[0] == point_b[0]:
            return True  # 有垂直线认为不是平行

        # 计算 AC、BD 线段的斜率，归一化 X 轴（时间戳）以避免极小斜率影响判断精度
        slope_ac, _b = GeometryUtil.get_line_params(point_a, point_c)
        slope_bd, _b = GeometryUtil.get_line_params(point_b, point_d)

        # 将斜率转为角度（单位为弧度），再计算两线角度的差值
        angle_diff = abs(math.atan(slope_ac) - math.atan(slope_bd))

        # 判断两线是否足够不平行（角度差超过 0.5°）
        min_angle_rad = math.radians(0.5)
        return angle_diff > min_angle_rad

    def is_all_waves_bcd_within_channel_tolerance(self) -> bool:
        return bool(all(self.is_waves_bcd_within_channel_tolerance().values()))

    def is_waves_bcd_within_channel_tolerance(self) -> Dict[str, bool]:
        """
        规则2：检查 B、C、D 浪是否在 AC 和 BD 通道线内偏移不超过 10%
        💎 浪B、浪C 和 浪D 的价格波动不得超过以 浪C长度为基准的 A-C 线和 B-D 线通道外侧 10%的范围

        返回：
            每个波段是否合法，例如 {'B': True, 'C': True, 'D': False}
        """
        #
        result = {"B": True, "C": True, "D": True}

        # PDF:
        # Wave B, C and D must not move more than 10% beyond the
        # A-C & B-D channel lines, based on the length of Wave C.
        c_range = self.__get_price_range(high=self.highs["C"][0], low=self.lows["C"][0])
        c_tolerance = 0.1 * c_range

        #   获取四个点的坐标
        point_a, point_c, point_b, point_d = self.__get_ac_bd_points()

        #   计算 浪B、浪C、浪D 是否在 AC、BD 轨道内
        for wave_key in ["B", "C", "D"]:
            for candle in self.candles[wave_key]:
                ts_x = candle.timestamp
                high = candle.high
                low = candle.low

                if DNextsEnumMarketTrend.UPTREND == self.elliott_wave.market_trend:
                    #   牛市/上涨趋势：

                    #   AC 线在上面 🆙
                    y_upper = GeometryUtil.get_y_by_2points(point_a, point_c, ts_x)
                    #   BD 线在下面 🔻
                    y_lower = GeometryUtil.get_y_by_2points(point_b, point_d, ts_x)

                else:
                    #   熊市/下跌趋势：

                    #   BD 线在上面 🆙
                    y_upper = GeometryUtil.get_y_by_2points(point_b, point_d, ts_x)
                    #   AC 线在下面 🔻
                    y_lower = GeometryUtil.get_y_by_2points(point_a, point_c, ts_x)

                #   固定使用 Wave C 的价格振幅作为容差基准，
                #   不能随着当前 ts_x 的通道高度动态变化。
                max_allowed_price = y_upper + c_tolerance
                min_allowed_price = y_lower - c_tolerance

                #   计算是否越界
                if high > max_allowed_price:
                    result[wave_key] = False
                    break
                if low < min_allowed_price:
                    result[wave_key] = False
                    break
        #
        return result

    def is_wave_e_within_bd_channel_tolerance(self) -> bool:
        """
        规则3：
        💎 浪E 不得突破 B-D 轨道线，若突破，幅度不得超过 浪D 长度的 10%

        返回：
            True 表示合法，False 表示突破过多
        """
        #   获取四个点的坐标
        point_a, point_c, point_b, point_d = self.__get_ac_bd_points()

        #   浪D 的振幅
        #   self.highs["D"][0]  最高价格
        #   self.lows["D"][0]   最低价格
        d_range = self.__get_price_range(high=self.highs["D"][0], low=self.lows["D"][0])
        d_tolerance = 0.1 * d_range

        for candle in self.candles["E"]:
            ts_x = candle.timestamp
            low = candle.low
            high = candle.high

            #   计算直线上 x 坐标（ts）对应的 y 值
            y_by_ts_x = GeometryUtil.get_y_by_2points(point_b, point_d, ts_x)
            if DNextsEnumMarketTrend.UPTREND == self.elliott_wave.market_trend:
                #   牛市：此时 BD 线在下面 🔻
                min_allowed_price = y_by_ts_x - d_tolerance
                if low < min_allowed_price:
                    return False
            else:
                #   熊市：此时 BD 线在上面 🆙
                max_allowed_price = y_by_ts_x + d_tolerance
                if high > max_allowed_price:
                    return False

        #
        return True

    #
    #   仅适用于扩张三角形
    #
    def et_is_wave_a_within_ac_channel_tolerance(self) -> bool:
        """
        验证规则（优化版）：
        🍎 在扩张三角形（ET）中，浪 A 的价格波动必须保持在 A-C 轨道线附近运行；
        若偏离（向上或向下）超过允许值，则判为不合格。允许偏差为浪 B 价格高度的 10%。
        类似于 is_wave_e_within_bd_channel_tolerance 的实现风格：逐 candle 计算与 A-C 直线的差距。
        """
        #   获取四个点的坐标
        point_a, point_c, point_b, point_d = self.__get_ac_bd_points()

        # 无效通道：时间点或价格完全重合
        #   Xa == Xc or Ya == Yc
        if point_a[0] == point_c[0] or point_a[1] == point_c[1]:
            return False

        # 允许偏差基于 B 波的高度（high - low）的 10%
        b_range = self.__get_price_range(self.highs["B"][0], self.lows["B"][0])
        b_tolerance = b_range * 0.1

        # 遍历 A 波的每根 candle，检查 high / low 相对于直线的偏离
        for candle in self.candles["A"]:
            ts_x = candle.timestamp
            low = candle.low
            high = candle.high

            #   计算直线上 x 坐标（ts）对应的 y 值
            y_by_ts_x = GeometryUtil.get_y_by_2points(point_a, point_c, ts_x)
            if DNextsEnumMarketTrend.UPTREND == self.elliott_wave.market_trend:
                #   牛市：此时 AC 线在上面
                max_allowed_price = y_by_ts_x + b_tolerance
                if high > max_allowed_price:
                    return False
            else:
                #   熊市：此时 AC 线在下面
                min_allowed_price = y_by_ts_x - b_tolerance
                if low < min_allowed_price:
                    return False
        #
        return True

    def is_valid_ct_et_intersections(self) -> bool:
        """
        验证规则：通道线的交点必须在 CT 结束之后，且在 ET 开始之前

        参数:
        - ct_end_timestamp: int  收敛三角形结束的时间戳
        - et_start_timestamp: int  扩张三角形开始的时间戳

        返回:
        - bool: 交点是否满足规则
        """
        if self.elliott_wave.wave_type not in [DNextsEnumWaveType.TRIANGLE_CONTRACTING, DNextsEnumWaveType.TRIANGLE_EXPANDING]:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid self.elliott_wave.wave_type={self.elliott_wave.wave_type}"
            )

        #   获取四个点的坐标
        point_a, point_c, point_b, point_d = self.__get_ac_bd_points()
        a_x, a_y = point_a
        b_x, b_y = point_b
        c_x, c_y = point_c
        d_x, d_y = point_d

        #
        #   三角形的起点、终点
        #
        wave_start_x: int = self.candles["A"][0].timestamp  #   已经归一化处理
        wave_end_x: int = self.candles["E"][-1].timestamp  #   已经归一化处理

        #
        #   斜率表示直线相对于 x 轴 的倾斜程度：
        #   𝑘 > 0：直线向右上升（正斜率）
        #   𝑘 < 0：直线向右下降（负斜率）
        #   𝑘 = 0：水平线，无升降
        #
        #   斜率等于直线与 x 轴夹角 𝜃 的 正切值：
        #   𝑘 =tan𝜃
        #

        #   计算 A-C 直线参数 y = ac_slope * x + intercept1
        #   ac_slope    AC 值线的
        if c_x == a_x:
            # 避免除0错误
            return False
        #   计算 AC 的斜率
        slope_ac = (c_y - a_y) / (c_x - a_x)
        #   计算 AC 线在 Y 轴上的截距
        intercept_ac = a_y - slope_ac * a_x

        # 计算 B-D 直线参数 y = bd_slope * x + intercept2
        if d_x == b_x:
            return False
        #   计算 BD 的斜率
        slope_bd = (d_y - b_y) / (d_x - b_x)
        #   计算 BD 线在 Y 轴上的截距
        intercept_bd = b_y - slope_bd * b_x

        # 两线平行则无交点，而 PDF 要求交点必须出现在正确位置。
        if abs(slope_ac - slope_bd) < 1e-6:
            return False

        #
        #   两条直线
        #   Line 1: y = slope1 * x + intercept1
        #   Line 2: y = slope2 * x + intercept2
        #
        #   两直线相交的点，一定满足：
        #   x1 = x2, y1 = y2
        #   y1 = slope1 * x + intercept1
        #   y2 = slope2 * x + intercept2
        #   即 x1 = x2 = x 时：
        #   slope1 * x + intercept1 = slope2 * x + intercept2
        #
        #   移项：
        #   (slope1 − slope2 ) * x = intercept2 − intercept1
        #
        #   解得交点横坐标：
        #   x_intersect = ( intercept2 − intercept1 ) / ( slope1 − slope2 )
        #
        # 计算交点横坐标（时间戳）
        x_intersect = (intercept_bd - intercept_ac) / (slope_ac - slope_bd)

        #
        is_correct = False
        if DNextsEnumWaveType.TRIANGLE_CONTRACTING == self.elliott_wave.wave_type:
            #   CT 收敛三角形
            #   AC、BD 线的交点应该在 浪E 的右边
            is_correct = bool(x_intersect > wave_end_x)
        elif DNextsEnumWaveType.TRIANGLE_EXPANDING == self.elliott_wave.wave_type:
            #   ET 扩张三角形
            #   AC、BD 线的交点应该在 浪A 的左边
            is_correct = bool(x_intersect < wave_start_x)

        #
        return is_correct

    def is_channel_intersection_within_future_limit(self, max_future: int = 6) -> bool:
        """
        The maximum number of pattern lengths into the future that the channel lines intersect is 6.
        通道线在未来的交点 相对 模型的 ET起点/CT终点 的距离，不能超过模型本身长度的 6 倍

        模型长度 pattern lengths 即：
        T = t(E_end) - t(A_start) 整个浪的运行时间

        对于收敛三角形（相交于未来）：
        ( 交点x - 浪E结束点x ) / T <= 6
        对于扩张三角形（相交于过去）：
        ( 浪A开始点x - 交点x ) / T <= 6

        防止通道线延伸后相交点过于遥远（比如几乎不收敛），那样的结构在图形上看起来像两条近似平行线之间的轻微摆动，
        失去了“三角形”应有的压缩/整合意味。用 “最多 6 个 pattern length” 作为阈值是经验性的：
        它允许通道线可以较缓慢地汇聚，但不至于太松散以致形态变得模糊不清。

        参数：
            max_future: 最多允许向未来延伸的时间长度（单位为Wave E长度）

        返回：
            True 表示合法，False 表示交点太远
        """
        if self.elliott_wave.wave_type not in [DNextsEnumWaveType.TRIANGLE_CONTRACTING, DNextsEnumWaveType.TRIANGLE_EXPANDING]:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid self.elliott_wave.wave_type={self.elliott_wave.wave_type}"
            )

        #   获取四个点的坐标
        point_a, point_c, point_b, point_d = self.__get_ac_bd_points()
        a_x, a_y = point_a
        b_x, b_y = point_b
        c_x, c_y = point_c
        d_x, d_y = point_d

        # 计算斜率和截距
        if c_x == a_x or d_x == b_x:
            return True  # 垂直线不检查交点

        #   计算 AC 的斜率
        slope_ac = (c_y - a_y) / (c_x - a_x)
        #   计算 AC 线在 Y 轴上的截距
        intercept_ac = a_y - slope_ac * a_x

        #   计算 BD 的斜率
        slope_bd = (d_y - b_y) / (d_x - b_x)
        #   计算 BD 线在 Y 轴上的截距
        intercept_bd = b_y - slope_bd * b_x

        if abs(slope_ac - slope_bd) < 1e-6:
            return False

        #   计算交点横 x 坐标（时间戳）
        #   算法详见：is_valid_ct_et_intersections()
        x_intersect = (intercept_bd - intercept_ac) / (slope_ac - slope_bd)

        #
        #   三角形的起点、终点
        #
        wave_start_x: int = self.candles["A"][0].timestamp
        wave_end_x: int = self.candles["E"][-1].timestamp
        #   三角形模型的长度
        pattern_length = wave_end_x - wave_start_x

        #
        is_correct = False
        if DNextsEnumWaveType.TRIANGLE_CONTRACTING == self.elliott_wave.wave_type:
            #   CT 收敛三角形 相交于未来
            #   浪E的右边
            extension_length = abs(x_intersect - wave_end_x)
        elif DNextsEnumWaveType.TRIANGLE_EXPANDING == self.elliott_wave.wave_type:
            #   ET 扩张三角形 相交于过去
            #   浪A的左边
            extension_length = abs(wave_start_x - x_intersect)

        #
        is_correct = bool(extension_length / pattern_length <= max_future)

        #
        return is_correct

    def validate(self) -> Dict[str, bool]:
        """
        执行所有规则校验，返回各规则是否通过

        返回：
            包含每条规则结果的字典
            result key 表示所有都为成功
        """
        results = {
            "is_valid_channel": self.is_valid_channel(),
            "is_all_waves_bcd_within_channel_tolerance": self.is_all_waves_bcd_within_channel_tolerance(),
            "is_wave_e_within_bd_channel_tolerance": self.is_wave_e_within_bd_channel_tolerance(),
            "et_is_wave_a_within_ac_channel_tolerance": self.et_is_wave_a_within_ac_channel_tolerance(),
            "is_valid_ct_et_intersections": self.is_valid_ct_et_intersections(),
            "is_channel_intersection_within_future_limit": self.is_channel_intersection_within_future_limit(),
        }

        required_keys = [
            "is_valid_channel",
            "is_all_waves_bcd_within_channel_tolerance",
            "is_wave_e_within_bd_channel_tolerance",
            "is_valid_ct_et_intersections",
            "is_channel_intersection_within_future_limit",
        ]

        if DNextsEnumWaveType.TRIANGLE_EXPANDING == self.elliott_wave.wave_type:
            required_keys.append("et_is_wave_a_within_ac_channel_tolerance")

        #
        results["result"] = bool(all(results[key] for key in required_keys))
        return results
