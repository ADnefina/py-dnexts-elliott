from enum import Enum
from typing import Optional

#   失败/截断的第五浪 标记错误文字
WAVE_RESULT_TRUNCATED_FIFTH_LABEL = "truncated fifth wave"


class EnumWaveResult(str, Enum):
    # 完整成功
    # 当前 wave 自身验证通过，并且递归下钻也达到了目标终止周期。
    FULL_SUCCESSFUL = "FULL_SUCCESSFUL"

    # truncated fifth wave
    # 截断第五浪
    # 这是当前已有的特殊 Elliott 语义，保留。
    TRUNCATED_SUCCESSFUL = "TRUNCATED_SUCCESSFUL"

    # 下钻前沿部分成功
    # 当前 wave 自身成立，或者某个下层 wave 已经成立，
    # 但是继续下钻时没有达到目标深度。
    FRONTIER_SUCCESSFUL = "FRONTIER_SUCCESSFUL"

    # 普通失败。
    # 没有形成有价值的下钻前沿。
    # 例如 1h 自身 rules 就失败了。
    FAILED = "FAILED"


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
