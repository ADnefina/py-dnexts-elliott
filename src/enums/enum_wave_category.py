from enum import Enum
from typing import Optional


class EnumWaveCategory(str, Enum):
    MOTIVE = "MOTIVE"
    CORRECTIVE = "CORRECTIVE"


def is_valid_enum_wave_category(value: str) -> bool:
    try:
        EnumWaveCategory(value)
        return True
    except ValueError:
        return False


def to_enum_wave_category(value: str | EnumWaveCategory) -> Optional[EnumWaveCategory]:
    try:
        if isinstance(value, EnumWaveCategory):
            return value
        return EnumWaveCategory(value)
    except Exception:
        return None
