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
class ComputeStatus:
    """
    本地计算状态（单行表快照）
    """

    __tablename__ = "compute_status"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        init=False,  # ⭐ 关键
    )

    status: Mapped[EnumComputeStatus] = mapped_column(
        SAEnum(EnumComputeStatus),
        nullable=False,
        default=EnumComputeStatus.unknown,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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
