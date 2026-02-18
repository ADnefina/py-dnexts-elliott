# enums/enum_compute_command_type.py
from enum import Enum
from typing import Optional


class EnumComputeCommandType(str, Enum):
    start_compute = "start_compute"
    stop_compute = "stop_compute"
    reload_config = "reload_config"
    custom = "custom"


def is_valid_enum_compute_command_type(value: str) -> bool:
    try:
        EnumComputeCommandType(value)
        return True
    except ValueError:
        return False


def to_enum_compute_command_type(value: str | EnumComputeCommandType) -> Optional[EnumComputeCommandType]:
    try:
        if isinstance(value, EnumComputeCommandType):
            return value
        return EnumComputeCommandType(value)
    except Exception:
        return None
