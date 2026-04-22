from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger, DateTime, Float, String, Text, UniqueConstraint, func

from entities.commons.json_encoded_object import JSONEncodedObject
from entities.commons.registry import mapper_registry
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveType
from enums.tradings.enum_trading_status import EnumTradingStatus
from sqlalchemy import Enum as SAEnum

from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload


@mapper_registry.mapped_as_dataclass
class Tradings:
    """
    记录每次状态变迁，便于审计和追踪
    """

    __tablename__ = "tradings"
    __table_args__ = (
        UniqueConstraint(
            "pair",
            "exchange",
            "timeframe",
            "timestamp_start",
            "timestamp_end",
            name="trading_uidx_symbol_exchange_timeframe_ts",
        ),
    )
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    #       pair
    pair: Mapped[str] = mapped_column(String(16))
    exchange: Mapped[str] = mapped_column(String(16))

    #   锁定的 timeframe
    timeframe: Mapped[str] = mapped_column(String(16))

    # timestamp
    timestamp_start: Mapped[int] = mapped_column(BigInteger)
    timestamp_end: Mapped[int] = mapped_column(BigInteger)
    wave_option: Mapped[str] = mapped_column(String(64))  #   例如："1,1,1,1,1"

    # 市场趋势：牛市（向上）、熊市（向下）
    market_trend: Mapped[DNextsEnumMarketTrend | None] = mapped_column(
        SAEnum(DNextsEnumMarketTrend, name="enummarkettrend"),
        nullable=True,
        default=None,
    )
    wave_type: Mapped[DNextsEnumWaveType | None] = mapped_column(
        SAEnum(DNextsEnumWaveType, name="enumwavetype"),
        nullable=True,
        default=None,
    )
    last_subwave_extreme_price: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)

    #
    payload: Mapped[JobPayload | None] = mapped_column(JSONEncodedObject(JobPayload), nullable=True, default=None)
    elliott_wave: Mapped[ElliottWave | None] = mapped_column(
        JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict),
        nullable=True,
        default=None,
    )

    #
    predicted_subwave1: Mapped[ElliottWave | None] = mapped_column(
        JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict),
        nullable=True,
        default=None,
    )
    predicted_subwave2: Mapped[ElliottWave | None] = mapped_column(
        JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict),
        nullable=True,
        default=None,
    )
    predicted_subwave3: Mapped[ElliottWave | None] = mapped_column(
        JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict),
        nullable=True,
        default=None,
    )
    predicted_subwave4: Mapped[ElliottWave | None] = mapped_column(
        JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict),
        nullable=True,
        default=None,
    )
    predicted_subwave5: Mapped[ElliottWave | None] = mapped_column(
        JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict),
        nullable=True,
        default=None,
    )

    status: Mapped[EnumTradingStatus | None] = mapped_column(
        SAEnum(EnumTradingStatus),
        nullable=True,
        default=None,
    )
    error: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    exchange_main_order_id: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)
    exchange_take_profit_order_id: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)
    exchange_stop_loss_order_id: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)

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
