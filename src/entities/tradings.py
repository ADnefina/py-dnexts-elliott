from __future__ import annotations
from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy import Enum as SAEnum


from sqlalchemy import BigInteger, DateTime, String, Text, UniqueConstraint
from sqlalchemy import func


from entities.commons.json_encoded_object import JSONEncodedObject
from entities.commons.registry import mapper_registry
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType
from enums.tradings.enum_trading_status import EnumTradingStatus
from models.detect_result import DetectResult
from models.elliott_wave import ElliottWave


@mapper_registry.mapped_as_dataclass
class Tradings:
    __tablename__ = "tradings"

    __table_args__ = (
        UniqueConstraint(
            "symbol",
            "exchange",
            "timeframe",
            "timeframe_stop",
            "skip",
            "timestamp_start",
            "timestamp_end",
            "structure_name",
            name="tradings_uidx_symbol_exchange_timeframes_skip_ts_stname",
        ),
    )

    def __post_init__(self):
        if self.main_wave is None:
            self.main_wave = DetectResult(field1="", field2=0)

    id: Mapped[int] = mapped_column(primary_key=True)

    #       symbol
    symbol: Mapped[str] = mapped_column(String(16))
    exchange: Mapped[str] = mapped_column(String(16))

    #       1D, 4H, 1H, 30M, 15M, 5M, 1M
    timeframe: Mapped[str] = mapped_column(String(16))
    timeframe_stop: Mapped[str] = mapped_column(String(16))

    #
    skip: Mapped[int] = mapped_column(BigInteger)

    # timestamp
    timestamp_start: Mapped[int] = mapped_column(BigInteger)
    timestamp_end: Mapped[int] = mapped_column(BigInteger)

    # ImpulseStructure, DiagonalLeadingStructure, DiagonalEndingStructure
    structure_name: Mapped[str] = mapped_column(String(64))

    # 市场趋势：牛市（向上）、熊市（向下）
    market_trend: Mapped[EnumMarketTrend | None] = mapped_column(SAEnum(EnumMarketTrend), nullable=True, default=None)

    # 波浪大类：驱动浪、调整浪
    wave_category: Mapped[EnumWaveCategory | None] = mapped_column(SAEnum(EnumWaveCategory), nullable=True, default=None)

    # 波浪类型：推动浪、引导楔形 ……
    wave_type: Mapped[EnumWaveType | None] = mapped_column(SAEnum(EnumWaveType), nullable=True, default=None)

    # JSON payload
    # 只记录一个波浪
    main_wave: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)

    # 状态
    status: Mapped[EnumTradingStatus | None] = mapped_column(SAEnum(EnumTradingStatus), nullable=True, default=None)

    # 预测的五个子浪
    predicted_subwave1: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)
    predicted_subwave2: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)
    predicted_subwave3: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)
    predicted_subwave4: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)
    predicted_subwave5: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)

    #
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
