# entities/compute_command.py
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import (
    BigInteger,
    DateTime,
    JSON,
    String,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy import Enum as SAEnum

from entities.commons.registry import mapper_registry
from enums.controls.enum_compute_command_type import EnumComputeCommandType
from enums.controls.enum_compute_command_status import EnumComputeCommandStatus


@mapper_registry.mapped_as_dataclass
class ComputeCommands:
    """
    系统计算命令表（事件流）
    """

    __tablename__ = "compute_commands"
    # __table_args__ = (
    #     UniqueConstraint(
    #         "pair",
    #         "exchange",
    #         "timeframe",
    #         "timestamp_start",
    #         "timestamp_end",
    #         name="trading_uidx_symbol_exchange_timeframe_ts",
    #     ),
    # )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    command_type: Mapped[EnumComputeCommandType] = mapped_column(
        SAEnum(EnumComputeCommandType),
        nullable=False,
    )

    payload: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    status: Mapped[EnumComputeCommandStatus] = mapped_column(
        SAEnum(EnumComputeCommandStatus),
        nullable=False,
        default=EnumComputeCommandStatus.PENDING,
    )

    consumed_at: Mapped[datetime | None] = mapped_column(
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


Index(
    "idx_compute_commands_pending",
    ComputeCommands.status,
    ComputeCommands.created_at,
)
