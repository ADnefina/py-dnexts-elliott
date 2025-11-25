from enum import Enum
from typing import List, Optional, Union


#
#   wave types
#
class EnumWaveType(str, Enum):

    #   推动浪
    IMPULSE = "IMPULSE"

    #   引导楔形（LD）、终结楔形（ED）
    DIAGONAL_LEADING = "DIAGONAL_LEADING"
    DIAGONAL_ENDING = "DIAGONAL_ENDING"

    #   收敛三角形、扩张三角形
    TRIANGLE_CONTRACTING = "TRIANGLE_CONTRACTING"
    TRIANGLE_EXPANDING = "TRIANGLE_EXPANDING"

    #   平台型
    FLAT = "FLAT"

    #   锯齿形、双锯齿形、三锯齿形
    ZIGZAG = "ZIGZAG"
    ZIGZAG_DOUBLE = "ZIGZAG_DOUBLE"
    ZIGZAG_TRIPLE = "ZIGZAG_TRIPLE"

    #   双重横向结构（Double Sideways，简称 D3）
    #   三重横向结构（Triple Sideways，简称 T3）
    SIDEWAYS_DOUBLE = "SIDEWAYS_DOUBLE"
    SIDEWAYS_TRIPLE = "SIDEWAYS_TRIPLE"


class EnumWaveExtendedType(str, Enum):
    # 继承旧的所有成员
    locals().update(EnumWaveType.__members__)

    # 添加新的
    DIAGONAL_BASE = "diagonal_base"
    TRIANGLE_BASE = "triangle_base"


#
#   the count dict of subwave
#
wave_type_subwave_count = {
    #
    #   category
    #   驱动浪
    #
    #   推动浪
    #   idx_start：💚牛市取最低点；熊市取最高点
    EnumWaveType.IMPULSE: 5,  #   1-2-3-4-5
    #
    #   引导楔形（LD）、终结楔形（ED）
    #   idx_start：💚牛市取最低点；熊市取最高点
    EnumWaveType.DIAGONAL_LEADING: 5,  #   1-2-3-4-5
    EnumWaveType.DIAGONAL_ENDING: 5,  #   1-2-3-4-5
    #
    #
    ##################################################
    #
    #   category
    #   调整浪
    #
    #   收敛三角形
    #   idx_start：❤️牛市取最高点；熊市取最低点
    EnumWaveType.TRIANGLE_CONTRACTING: 5,  #   A-B-C-D-E
    #
    #   扩张三角形
    #   idx_start：🟦牛市从0索引向前搜索不再创新高的点；熊市从0索引向前搜索不再创新低的点
    EnumWaveType.TRIANGLE_EXPANDING: 5,  #   A-B-C-D-E
    #
    #   平台型
    #   idx_start：🟦牛市从0索引向前搜索不再创新高的点；熊市从0索引向前搜索不再创新低的点
    #   普通平台（Regular Flat）：
    #   - A浪、B浪、C浪形态：3-3-5
    #   - B浪反弹至接近或等于A浪起点（即100%）
    #   - C浪结束点略低于A浪终点
    #   - 比较平衡，价格波动较小
    #   扩张平台（Expanded Flat）/ 运行平台（Running Flat）
    #   - A浪：三浪下跌
    #   - B浪反弹超过A浪起点（>100%，通常可达105%~125%）
    #   - C浪向下突破A浪终点，往往形成强烈假跌破（Expanded）或未破A浪低点（Running）
    EnumWaveType.FLAT: 3,  #   A-B-C
    #
    #   锯齿形
    #   idx_start：❤️牛市取最高点；熊市取最低点
    #   - 在向下锯齿形中，B浪通常回调A浪的 38.2% 到 61.8%，偶尔可以到达 78.6%。如果 B浪 明显超过 A浪 的起点，不是锯齿形
    #   - 在向下锯齿形中，C浪不可能高于B浪
    EnumWaveType.ZIGZAG: 3,  #   A-B-C
    #
    #   双锯齿形
    #   idx_start：❤️牛市取最高点；熊市取最低点
    #   牛市的意思是双锯齿是调整浪，即下降趋势的双锯齿，最高价格通常出现在 W 浪里，准确来说，是在 W 浪的起点
    #   熊市正好相反
    EnumWaveType.ZIGZAG_DOUBLE: 3,  #   w-x-y
    #
    #   三锯齿形
    #   idx_start：❤️牛市取最高点；熊市取最低点
    EnumWaveType.ZIGZAG_TRIPLE: 5,  #    w-x-y-xx-z
    #
    #   双重横向结构（Double Sideways，简称 D3）
    #   三重横向结构（Triple Sideways，简称 T3）
    #   idx_start：🟦牛市从0索引向前搜索不再创新高的点；熊市从0索引向前搜索不再创新低的点
    #   通常情况下 W浪 是平台或锯齿，X浪回调不深，整个形态的最高价格出现在 W浪 中
    #   但是如果 X浪 非常强，甚至反弹高于 W浪 起点，整个形态的最高价格出现在 X浪 中
    #   同样道理，Y浪、XX浪、Z浪同样可能存在创新高的情况
    EnumWaveType.SIDEWAYS_DOUBLE: 3,  #   w-x-y
    EnumWaveType.SIDEWAYS_TRIPLE: 5,  #    w-x-y-xx-z
}


def get_wave_types_with_wave_count(wave_count: int):
    """
    返回所有 value == target 的 key（EnumWaveType）
    target 只能是 3 或 5
    """
    if wave_count not in (3, 5):
        raise ValueError("get_wave_types_with_wave_count :: target must be either 3 or 5")

    return [k for k, v in wave_type_subwave_count.items() if v == wave_count]


def is_valid_enum_wave_type(value: Union[EnumWaveType, str]) -> bool:  #
    try:
        EnumWaveType(value)
        return True
    except ValueError:
        return False


def is_motive_structure(value: Union[EnumWaveType, str]) -> bool:
    value = to_enum_wave_type(value)
    return is_valid_enum_wave_type(value) and value in [
        EnumWaveType.IMPULSE,
        EnumWaveType.DIAGONAL_LEADING,
        EnumWaveType.DIAGONAL_ENDING,
    ]


def is_corrective_structure(value: Union[EnumWaveType, str]) -> bool:
    value = to_enum_wave_type(value)
    return is_valid_enum_wave_type(value) and value in [
        EnumWaveType.FLAT,
        EnumWaveType.ZIGZAG,
        EnumWaveType.ZIGZAG_DOUBLE,
        EnumWaveType.ZIGZAG_TRIPLE,
        EnumWaveType.TRIANGLE_CONTRACTING,
        EnumWaveType.TRIANGLE_EXPANDING,
        EnumWaveType.SIDEWAYS_DOUBLE,
        EnumWaveType.SIDEWAYS_TRIPLE,
    ]


def get_subwave_size_by_wave_type(wave_type: EnumWaveType) -> Optional[int]:
    """
    获取波浪的子浪个数
    """
    if not is_valid_enum_wave_type(wave_type):
        return None
    #
    return wave_type_subwave_count.get(wave_type, None)


def to_enum_wave_type(value: str | EnumWaveType) -> Optional[EnumWaveType]:
    try:
        if isinstance(value, EnumWaveType):
            return value
        return EnumWaveType(value)
    except Exception:
        return None


def get_all_wave_types() -> List[str]:
    """
    返回所有 EnumWaveType 的值
    """
    return [wave_type.value for wave_type in EnumWaveType]
