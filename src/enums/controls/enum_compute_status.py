# enums/enum_compute_status.py
from enum import Enum
from typing import Optional


class EnumComputeStatus(str, Enum):
    unknown = "unknown"
    idle = "idle"
    running = "running"


def is_valid_enum_compute_status(value: str) -> bool:
    try:
        EnumComputeStatus(value)
        return True
    except ValueError:
        return False


def to_enum_compute_status(value: str | EnumComputeStatus) -> Optional[EnumComputeStatus]:
    try:
        if isinstance(value, EnumComputeStatus):
            return value
        return EnumComputeStatus(value)
    except Exception:
        return None
