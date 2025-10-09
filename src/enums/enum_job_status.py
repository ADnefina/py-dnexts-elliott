from enum import Enum


class EnumJobStatus(str, Enum):
    queued = "queued"  # 待处理
    processing = "processing"  # 处理中
    done = "done"  # 已完成
    failed = "failed"  # 失败
    cancelled = "cancelled"  # 外部撤销


def is_valid_enum_job_status(value: str) -> bool:
    try:
        EnumJobStatus(value)
        return True
    except ValueError:
        return False
