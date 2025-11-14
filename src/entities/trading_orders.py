from datetime import datetime
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from sqlalchemy import BigInteger, DateTime, SmallInteger, String, Text, UniqueConstraint, func
from entities.commons.registry import mapper_registry
from sqlalchemy import Enum as SAEnum
from enums.tradings.enum_order_side import EnumOrderSide


@mapper_registry.mapped_as_dataclass
class TradingOrders:
    """
    交易所的订单记录
    """

    __tablename__ = "trading_orders"
    __table_args__ = (
        UniqueConstraint(
            "trading_id",
            "subwave_no",
            "order_role",
            name="trading_orders_uidx_tid_subwave_role",
        ),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    trading_id: Mapped[int] = mapped_column(BigInteger)

    #   在第几个子浪下单
    subwave_no: Mapped[int] = mapped_column(SmallInteger)

    #   开仓的 order id
    #   币安交易所是 int，为了普适数据库用 str 类型
    order_side: Mapped[EnumOrderSide] = mapped_column(SAEnum(EnumOrderSide), nullable=False)
    #   main, take_profit, stop_loss
    order_role: Mapped[str] = mapped_column(String(64), nullable=False)
    order_id: Mapped[str] = mapped_column(String(64), nullable=False)
    order_info: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)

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
