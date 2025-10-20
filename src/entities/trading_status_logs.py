from datetime import datetime
from typing import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger, DateTime, func
from entities.commons.registry import mapper_registry
from enums.tradings.enum_trading_status import EnumTradingStatus
from sqlalchemy import Enum as SAEnum


@mapper_registry.mapped_as_dataclass
class TradingStatusLogs:
    """
    记录每次状态变迁，便于审计和追踪
    """

    __tablename__ = "trading_status_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    status: Mapped[EnumTradingStatus | None] = mapped_column(SAEnum(EnumTradingStatus), nullable=True, default=None)
    error: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)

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
