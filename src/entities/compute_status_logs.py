# entities/compute_status.py
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import (
    BigInteger,
    DateTime,
    func,
)
from sqlalchemy import Enum as SAEnum

from entities.commons.registry import mapper_registry
from enums.controls.enum_compute_status import EnumComputeStatus


@mapper_registry.mapped_as_dataclass
class ComputeStatusLog:
    """
    计算状态变更日志（只增不改）
    """

    __tablename__ = "compute_status_logs"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        init=False,
    )

    compute_status_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        index=True,
    )

    from_status: Mapped[EnumComputeStatus | None] = mapped_column(
        SAEnum(EnumComputeStatus),
        nullable=True,
    )

    to_status: Mapped[EnumComputeStatus] = mapped_column(
        SAEnum(EnumComputeStatus),
        nullable=False,
    )

    #
    # 可选：状态变更原因 / 来源
    #
    reason: Mapped[str | None] = mapped_column(
        nullable=True,
        default=None,
    )

    #
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=func.now(),
        init=False,  # 🥚 不放到 dataclass __init__ 参数里，配合 @mapper_registry.mapped_as_dataclass
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        default=func.now(),
        init=False,  # 🥚 不放到 dataclass __init__ 参数里，配合 @mapper_registry.mapped_as_dataclass
    )
