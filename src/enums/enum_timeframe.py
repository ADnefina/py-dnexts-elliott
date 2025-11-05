from enum import Enum
from typing import Optional


#
#   定义 Timeframe 枚举值
#
class EnumTimeframe(str, Enum):
    ONE_MINUTES = "1M"
    FIVE_MINUTES = "5M"
    FIFTEEN_MINUTES = "15M"
    THIRTY_MINUTES = "30M"
    ONE_HOUR = "1H"
    FOUR_HOURS = "4H"
    ONE_DAY = "1D"
    ONE_WEEK = "1W"
    ONE_MONTH = "1N"
    ONE_YEAR = "1Y"


#
#   转为数组（保持定义顺序）
#   [ "1M", "5M", "15M", "30M", "1H", "4H", "1D", "1W", "1N", "1Y"]
#
TIMEFRAME_VALUES = [item.value for item in EnumTimeframe]

#
#   测试使用的 timeframe 数组
#
TIMEFRAME_TEST_VALUES = [EnumTimeframe.ONE_WEEK, EnumTimeframe.ONE_DAY, EnumTimeframe.FOUR_HOURS, EnumTimeframe.ONE_HOUR]

#
#   timedelta map
#
TIMEFRAME_SECOND_MAP = {
    EnumTimeframe.ONE_MINUTES: 60,
    EnumTimeframe.FIVE_MINUTES: 5 * 60,
    EnumTimeframe.FIFTEEN_MINUTES: 15 * 60,
    EnumTimeframe.THIRTY_MINUTES: 30 * 60,
    EnumTimeframe.ONE_HOUR: 60 * 60,
    EnumTimeframe.FOUR_HOURS: 4 * 60 * 60,
    EnumTimeframe.ONE_DAY: 24 * 60 * 60,
    EnumTimeframe.ONE_WEEK: 7 * 24 * 60 * 60,
    EnumTimeframe.ONE_MONTH: 30 * 24 * 60 * 60,
    EnumTimeframe.ONE_YEAR: 365 * 24 * 60 * 60,
}

#
#   window size map
#
DEFAULT_TIMEFRAME_WINDOW_SIZE_MAP = {
    EnumTimeframe.ONE_MINUTES: (300, 600),  #   1分钟：数小时 ～ 半天，高频波浪，波动剧烈，需较复杂规则支持判断
    EnumTimeframe.FIVE_MINUTES: (300, 600),  #   5分钟：数小时 ～ 半天，高频波浪，波动剧烈，需较复杂规则支持判断
    EnumTimeframe.FIFTEEN_MINUTES: (200, 300),  #   15分钟：1 ～ 2天，适合日内交易者识别较小级别波浪
    EnumTimeframe.THIRTY_MINUTES: (150, 250),  #   30分钟：2 ～ 4天，高频波浪结构的主要特征判断
    EnumTimeframe.ONE_HOUR: (100, 180),  #   1小时：4天 ～ 7天，短线交易判断主要推动浪走势
    EnumTimeframe.FOUR_HOURS: (80, 140),  #   4小时：2周 ～ 3周，中短线操作常用，适合 swing 交易策略
    EnumTimeframe.ONE_DAY: (50, 90),  #    1天：约2 ～ 4个月，常用于交易级别的五浪分析
    EnumTimeframe.ONE_WEEK: (18, 46),  #    1周：约半年 ～ 10个月，中长期推动浪，识别趋势启动和终结
    EnumTimeframe.ONE_MONTH: (12, 24),  #   1月：约 1 ～ 2 年，超长期波浪结构，适合宏观判断牛熊周期
}


#
def is_valid_enum_timeframe(value: str) -> bool:
    try:
        EnumTimeframe(value)
        return True
    except ValueError:
        return False


def to_enum_timeframe(value: str | EnumTimeframe) -> Optional[EnumTimeframe]:
    try:
        if isinstance(value, EnumTimeframe):
            return value
        return EnumTimeframe(value)
    except Exception:
        return None


def get_enum_timeframe_value(value: str | EnumTimeframe) -> Optional[str]:
    if isinstance(value, EnumTimeframe):
        return value.value
    elif isinstance(value, str):
        return value
    return None
