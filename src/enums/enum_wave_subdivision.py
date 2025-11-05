#
#   wave types
#
from enum import Enum
from typing import Optional, Union


class EnumWaveSubdivision(str, Enum):

    # 子浪由3浪组成（典型修正浪）
    THREE_WAVE = "THREE_WAVE"

    # 子浪由5浪组成（典型推动浪或三角形整体）
    FIVE_WAVE = "FIVE_WAVE"


def is_valid_enum_wave_subdivision(value: Union[EnumWaveSubdivision, str]) -> bool:  #
    try:
        EnumWaveSubdivision(value)
        return True
    except ValueError:
        return False


def to_enum_wave_subdivision(value: str | EnumWaveSubdivision) -> Optional[EnumWaveSubdivision]:
    try:
        if isinstance(value, EnumWaveSubdivision):
            return value
        return EnumWaveSubdivision(value)
    except Exception:
        return None
