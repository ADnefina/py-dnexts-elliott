from enum import Enum
from typing import Optional

#   失败/截断的第五浪 标记错误文字
WAVE_RESULT_TRUNCATED_FIFTH_LABEL = "truncated fifth wave"


class EnumWaveResult(str, Enum):
    SUCCESSFUL = "SUCCESSFUL"

    #   truncated fifth wave
    TRUNCATED = "TRUNCATED"


def is_valid_enum_wave_result(value: str) -> bool:
    try:
        EnumWaveResult(value)
        return True
    except ValueError:
        return False


def to_wave_result(value: str | EnumWaveResult) -> Optional[EnumWaveResult]:
    try:
        if isinstance(value, EnumWaveResult):
            return value
        return EnumWaveResult(value)
    except Exception:
        return None
