from enum import Enum


class EnumJobStatus(str, Enum):
    QUEUED = "QUEUED"  # 待处理
    PROCESSING = "PROCESSING"  # 处理中
    DONE = "DONE"  # 已完成
    FAILED = "FAILED"  # 失败
    CANCELLED = "CANCELLED"  # 外部撤销


def is_valid_enum_job_status(value: str) -> bool:
    try:
        EnumJobStatus(value)
        return True
    except ValueError:
        return False
