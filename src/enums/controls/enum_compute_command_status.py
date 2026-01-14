# enums/enum_compute_command_status.py
from enum import Enum
from typing import Optional


class EnumComputeCommandStatus(str, Enum):
    PENDING = "pending"
    CONSUMED = "consumed"


def is_valid_enum_compute_command_status(value: str) -> bool:
    try:
        EnumComputeCommandStatus(value)
        return True
    except ValueError:
        return False


def to_enum_compute_command_status(value: str | EnumComputeCommandStatus) -> Optional[EnumComputeCommandStatus]:
    try:
        if isinstance(value, EnumComputeCommandStatus):
            return value
        return EnumComputeCommandStatus(value)
    except Exception:
        return None
