from typing import Optional, Tuple

from models.elliott_channel_points import ElliottChannelPoints
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from dnextsutils.enums import DNextsEnumMarketTrend


class GeometryUtil:

    @staticmethod
    def get_channel_points(elliott_wave: ElliottWave) -> Optional[ElliottChannelPoints]:

        if not is_valid_elliott_wave(elliott_wave):
            return None

        # 取出关键参考浪，用于构建 diagonal 的 1-3 / 2-4 通道边界；
        # UPTREND 与 DOWNTREND 的上下轨取点方向不同。
        wave1 = elliott_wave.subwaves[0]
        wave2 = elliott_wave.subwaves[1]
        wave3 = elliott_wave.subwaves[2]
        wave4 = elliott_wave.subwaves[3]

        if DNextsEnumMarketTrend.UPTREND == elliott_wave.market_trend:
            #   上升楔形，牛市
            #   上轨：Wave1 高点 -> Wave3 高点
            #   下轨：Wave2 低点 -> Wave4 低点
            return ElliottChannelPoints(
                upper_p1=(wave1.high_time, wave1.high),
                upper_p2=(wave3.high_time, wave3.high),
                lower_p1=(wave2.low_time, wave2.low),
                lower_p2=(wave4.low_time, wave4.low),
            )
        elif DNextsEnumMarketTrend.DOWNTREND == elliott_wave.market_trend:
            #   下降楔形，熊市
            #   上轨：Wave2 高点 -> Wave4 高点
            #   下轨：Wave1 低点 -> Wave3 低点
            return ElliottChannelPoints(
                upper_p1=(wave2.high_time, wave2.high),
                upper_p2=(wave4.high_time, wave4.high),
                lower_p1=(wave1.low_time, wave1.low),
                lower_p2=(wave3.low_time, wave3.low),
            )

        return None

    #
    #   通过两个点构成的直线，获取直线的：斜率、截距
    #
    @staticmethod
    def get_line_params(p1: Tuple[float, float], p2: Tuple[float, float]) -> Tuple[Optional[float], float]:
        """
        计算两点确定的直线参数 y = kx + b
        :param p1: (x1, y1)，这里 x 是时间戳，y是价格
        :param p2: (x2, y2)
        :return: k, b 或垂直线的 (None, x_intercept)

        在直线计算公式 y = kx + b 中，
        k 代表斜率（slope）：斜率决定了直线的倾斜程度。
            当 k>0 时，直线从左到右上升，倾斜角为锐角。k 的值越大，直线越陡峭。
            当 k<0 时，直线从左到右下降，倾斜角为钝角。k 的绝对值越大，直线下降得越快。
            当 k=0 时，直线是水平的，与 x 轴平行。
            当直线垂直于 x 轴时，k 不存在（无定义）。
        b 代表截距（y-intercept）：截距是直线与 y 轴相交时，y 轴上的值。
            它表示当 x=0 时，y 的值。
            换句话说，直线通过点 (0,b)。
        """
        (x1, y1), (x2, y2) = p1, p2
        try:
            x1 = float(x1)
            x2 = float(x2)
            y1 = float(y1)
            y2 = float(y2)
        except ValueError:
            raise TypeError(f"GeometryUtil.line_params :: invalid p1,p2 : p1={p1}, p2={p2}")

        if x2 == x1:
            # 时间戳相同不应出现，但做防护，垂直线特殊处理
            return None, x1

        #   斜率
        k = (y2 - y1) / (x2 - x1)
        #   截距
        #   y1 = k * x1 + b
        b = y1 - k * x1
        #
        return k, b

    #
    #   根据两点构成的直线，返回直线上 x 坐标的 y 值
    #
    def get_y_by_2points(p1: Tuple[float, float], p2: Tuple[float, float], x: float) -> Optional[float]:

        #   k 斜率；b 截距
        k, b = GeometryUtil.get_line_params(p1, p2)
        if k is None:
            #   斜率无法计算
            return None
        #
        return k * x + b

    #
    #   计算两条非平行直线的交点坐标
    #
    @staticmethod
    def get_line_intersection(k1: float, b1: float, k2: float, b2: float) -> Optional[Tuple[float, float]]:
        """ """
        if k1 == k2:
            return None
        x = (b2 - b1) / (k1 - k2)
        y = k1 * x + b1
        return x, y
