from __future__ import annotations
from typing import Optional

from datetime import datetime, timezone
import pytz

import numpy as np
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from dnextsutils.enums import DNextsEnumTimeframe, is_valid_dnexts_enum_timeframe
import pandas as pd
import plotly.graph_objects as go
import os
import random
import string

from rules.rule_validator import RuleValidator
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil


class PlotUtil:

    @staticmethod
    def plot_ohlc_chart(elliott_wave: ElliottWave, timeframe: DNextsEnumTimeframe, title: str = "", draw_channels: bool = False):
        """
        Params:
            draw_channels   - 是否绘制通道线
        """
        if not is_valid_elliott_wave(elliott_wave):
            raise ValueError(f"{ DNextsSysUtil.current_class_name() }.{ DNextsSysUtil.current_method_name() } :: invalid elliott_wave")
        if not is_valid_dnexts_enum_timeframe(timeframe):
            raise ValueError(f"{ DNextsSysUtil.current_class_name() }.{ DNextsSysUtil.current_method_name() } :: invalid timeframe")

        #
        subwaves = elliott_wave.subwaves

        # === OHLC 原始数据 ===
        #   mono_wave.opens_arr 本身是 NumPy 数组，使用 np.concatenate() 一次合并所有数组
        #   ndarray = N-dimensional array = 多维数组对象
        opens = elliott_wave.get_full_opens()
        highs = elliott_wave.get_full_highs()
        lows = elliott_wave.get_full_lows()
        closes = elliott_wave.get_full_closes()
        timestamps = elliott_wave.get_full_timestamps()

        #   用 unit='ms' 转换为 DatetimeIndex 会自动保留秒精度
        #   timestamps = [1626502800000,       1626502860000, 1626502920000]
        #   返回值：
        #   DatetimeIndex(['2021-07-17 13:00:00', '2021-07-17 13:01:00', '2021-07-17 13:02:00'], dtype='datetime64[ns]', freq=None)
        _datetime_index = pd.to_datetime(timestamps, unit="ms")

        #   fig data
        fig_data = []

        #
        #   === K线图 ===
        #

        #   绘制 OHLC 图表（Open-high-low-close）
        #   x：时间轴（通常是交易日期）。
        #   open, high, low, close：每个时间点的开盘价、最高价、最低价、收盘价。
        #
        candlestick_data = go.Candlestick(
            x=timestamps,
            open=opens,
            high=highs,
            low=lows,
            close=closes,
            increasing=dict(line=dict(color="#2FBD85", width=1), fillcolor="#2FBD85"),
            decreasing=dict(line=dict(color="#F6475D", width=1), fillcolor="#F6475D"),
        )
        fig_data.append(candlestick_data)

        #
        #   === 波浪折线图结构 ===
        #
        validator = RuleValidator(elliott_wave=elliott_wave, job_payload=None)

        #
        #   绘制波浪折线图结构（折线 + 标签） 用于标记趋势段落或艾略特波浪
        #   x 和 y：分别是波浪的日期和价格。
        #   text：每个波段的标签（如 “A”, “B”, “1”, “2” 等）。
        #   mode='lines+markers+text'：表示同时显示线条、节点和文字
        #   textposition='middle right'：文字显示在右侧中间位置。
        #   textfont 和 line：设置字体样式和线条样式
        #
        monowaves = go.Scatter(
            x=validator.start_end_timestamps,  #   指定每个点在横轴的位置，一般是时间或索引
            y=validator.values,
            text=validator.labels,
            mode="lines+markers+text",
            textposition="middle right",
            textfont=dict(size=15, color="#2c3035"),
            # line=dict(color=("rgb(111, 126, 130)"), width=3),
            #   紫色 #9C28B0
            line=dict(color="rgba(156, 40, 176, 0.6)", width=4),
        )
        fig_data.append(monowaves)

        #
        # === 绘制上下通道 ===
        #
        if draw_channels and len(subwaves) >= 4:
            x_min, x_max = timestamps.min(), timestamps.max()

            # 下通道(牛熊皆可)：
            # 楔形：波浪1最低点 → 波浪3最低点
            # 三角：波浪A最低点 → 波浪C最低点
            low1_ts = subwaves[0].timestamps_arr[subwaves[0].low_idx]
            low1_price = subwaves[0].low
            low3_ts = subwaves[2].timestamps_arr[subwaves[2].low_idx]
            low3_price = subwaves[2].low

            slope_low = (low3_price - low1_price) / (low3_ts - low1_ts)
            y_min_low = low1_price + slope_low * (x_min - low1_ts)
            y_max_low = low1_price + slope_low * (x_max - low1_ts)

            lower_channel_data = go.Scatter(
                # x=[low1_ts, low3_ts],
                # y=[low1_price, low3_price],
                x=[x_min, x_max],
                y=[y_min_low, y_max_low],
                mode="lines",
                line=dict(color="blue", width=1, dash="dash"),
                name="Lower Channel",
            )
            fig_data.append(lower_channel_data)

            # 上通道(牛熊皆可)：
            # 楔形：波浪2最高点 → 波浪4最高点
            # 三角：波浪B最高点 → 波浪D最高点
            high2_ts = subwaves[1].timestamps_arr[subwaves[1].high_idx]
            high2_price = subwaves[1].high
            high4_ts = subwaves[3].timestamps_arr[subwaves[3].high_idx]
            high4_price = subwaves[3].high

            slope_high = (high4_price - high2_price) / (high4_ts - high2_ts)
            y_min_high = high2_price + slope_high * (x_min - high2_ts)
            y_max_high = high2_price + slope_high * (x_max - high2_ts)

            upper_channel_data = go.Scatter(
                # x=[high2_ts, high4_ts],
                # y=[high2_price, high4_price],
                x=[x_min, x_max],
                y=[y_min_high, y_max_high],
                mode="lines",
                line=dict(color="red", width=1, dash="dash"),
                name="Upper Channel",
            )
            fig_data.append(upper_channel_data)

        #
        #   === 组合图表 ===
        #
        #   设置图表布局 & 创建图形对象
        layout = dict(title=title)

        #   创建图形对象 fig，把 data（OHLC图） 和 monowaves（波浪结构）叠加在一起
        fig = go.Figure(data=fig_data, layout=layout)

        #   隐藏 x 轴上的范围滑块（美化）
        fig.update(layout_xaxis_rangeslider_visible=False)

        #   设置白底 + 灰网格
        xaxis_tickformat = PlotUtil.get_xaxis_tickformat(timeframe=timeframe)
        fig.update_layout(
            plot_bgcolor="white",  # 图表区域背景
            paper_bgcolor="white",  # 整个图表背景
            xaxis=dict(
                gridcolor="#EAECEF",  # x轴网格线为浅灰
                zerolinecolor="#EAECEF",  # “0 线”（零轴线）的颜色，适用于 X 轴或 Y 轴 穿过 0 值时，只有在轴的可视范围跨过 0 时才可见
                linecolor="#EAECEF",  # x轴轴线本身的颜色
                showline=True,
                showgrid=True,
                type="date",  # 确保以日期方式解析时间戳
                tickformat=xaxis_tickformat,
            ),
            yaxis=dict(
                gridcolor="#EAECEF",  # y轴网格线为浅灰
                zerolinecolor="#EAECEF",  # “0 线”（零轴线）的颜色，适用于 X 轴或 Y 轴 穿过 0 值时，只有在轴的可视范围跨过 0 时才可见
                linecolor="#EAECEF",  # y轴轴线本身的颜色
                showline=True,
                showgrid=True,
            ),
        )

        #   图表保存为图像文件
        PlotUtil.save_chart_as_image(fig)
        # fig.show()

    @staticmethod
    def get_xaxis_tickformat(timeframe: DNextsEnumTimeframe) -> Optional[str]:
        """
        根据 timeframe 获取 x 轴标签的格式

        xaxis.tickformat
        年 (Year)
        %Y → 四位数年份（如 2025）
        %y → 两位数年份（如 25）

        月 (Month)
        %B → 全月份（如 July）
        %b or %h → 缩写月份（如 Jul）
        %m → 两位数月份（01-12）

        日 (Day)
        %d → 两位数日（01-31）
        %e → 单位日（1-31，不补零）
        %a → 缩写星期（如 Mon）
        %A → 完整星期（如 Monday)

        时间 (Time)
        %H → 24小时制（00-23）
        %I → 12小时制（01-12）
        %M → 分钟（00-59）
        %S → 秒（00-59）
        %p → AM / PM
        """
        if timeframe in {
            DNextsEnumTimeframe.one_minutes,
            DNextsEnumTimeframe.five_minutes,
            DNextsEnumTimeframe.fifteen_minutes,
            DNextsEnumTimeframe.thirty_minutes,
        }:
            return "%H:%M"
        elif timeframe in {
            DNextsEnumTimeframe.one_hour,
            DNextsEnumTimeframe.four_hours,
        }:
            return "%d %H"
        elif timeframe in {DNextsEnumTimeframe.one_day, DNextsEnumTimeframe.one_week}:
            return "%b %e, %Y"  #   精确到天
        elif timeframe == DNextsEnumTimeframe.one_month:
            return "%b, %Y"
        elif timeframe == DNextsEnumTimeframe.one_year:
            return "%Y"

        #
        return None

    @staticmethod
    def format_single_candle_time(ts_ms: int, timeframe: DNextsEnumTimeframe, timezone_local: pytz.BaseTzInfo) -> str:
        """
        将单个毫秒时间戳格式化为指定时间粒度的字符串，适合用作蜡烛图 X 轴标签

        参数：
            ts_ms (int): 毫秒时间戳（自 Unix epoch 起）
            timeframe (DNextsEnumTimeframe): 时间窗口粒度（枚举类型）
            timezone_local (pytz.BaseTzInfo): 要转换为的本地时区

        返回：
            str: 格式化后的时间字符串
        """
        # 使用推荐方式创建 UTC datetime 对象（兼容 Python 3.12+）
        dt_utc = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc)
        dt_local = dt_utc.astimezone(timezone_local)

        # 根据 timeframe 格式化为合适的字符串
        if timeframe in {
            DNextsEnumTimeframe.one_minutes,
            DNextsEnumTimeframe.five_minutes,
            DNextsEnumTimeframe.fifteen_minutes,
            DNextsEnumTimeframe.thirty_minutes,
            DNextsEnumTimeframe.one_hour,
            DNextsEnumTimeframe.four_hours,
        }:
            return dt_local.strftime("%Y-%m-%d %H:%M")  # 精确到分钟
        elif timeframe == DNextsEnumTimeframe.one_day:
            return dt_local.strftime("%Y-%m-%d")  # 精确到日
        elif timeframe == DNextsEnumTimeframe.one_week:
            return dt_local.strftime("Wk %W, %Y")  # 第几周
        elif timeframe == DNextsEnumTimeframe.one_month:
            return dt_local.strftime("%Y-%m")  # 精确到月
        elif timeframe == DNextsEnumTimeframe.one_year:
            return dt_local.strftime("%Y")  # 精确到年
        else:
            return dt_local.isoformat()  # 默认格式（备选）

    @staticmethod
    def format_candle_time_array(timestamp_arr: np.ndarray, timeframe: DNextsEnumTimeframe, tz="UTC") -> np.ndarray:
        """
        批量格式化时间戳数组为指定时间粒度的字符串数组（适用于蜡烛图的 X 轴）

        参数：
            timestamp_arr (np.ndarray): 一维数组，单位为毫秒的 Unix 时间戳
            timeframe (DNextsEnumTimeframe): 时间窗口粒度
            tz (str): 本地时区名称（如 'UTC'、'Asia/Shanghai'）

        返回：
            np.ndarray: 字符串数组，表示格式化后的时间标签
        """
        # 获取目标时区对象
        timezone_local = pytz.timezone(tz)

        # 使用 NumPy 的 vectorize 将函数应用于整个数组
        vectorized_format = np.vectorize(lambda ts: PlotUtil.format_single_candle_time(ts, timeframe, timezone_local))
        return vectorized_format(timestamp_arr)

    @staticmethod
    def save_chart_as_image(fig, candle_count=None):
        if not os.path.exists("images"):
            os.mkdir("images")
        current_timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        filename = f"./images/{current_timestamp}_{PlotUtil.generate_random_string(6)}.png"

        #
        width = 1200
        height = 600
        if DNextsTypeUtil.is_number(candle_count):
            width = max(1920, candle_count * 10)
        fig.write_image(filename, width=width, height=height, scale=1)

    @staticmethod
    def generate_random_string(length) -> str:
        # Define the character set (lowercase, uppercase, digits, and punctuation)
        characters = string.digits
        # Generate a random string
        random_string = "".join(random.choice(characters) for _ in range(length))
        return random_string
