from __future__ import annotations
from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger, DateTime, String, Text, UniqueConstraint
from sqlalchemy import func


from entities.commons.json_encoded_object import JSONEncodedObject
from entities.commons.registry import mapper_registry
from models.detect_result import DetectResult


@mapper_registry.mapped_as_dataclass
class AnalysisResults:

    __tablename__ = "analysis_results"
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
            name="uidx_symbol_exchange_timeframes_skip_ts_stname",
        ),
    )

    def __post_init__(self):
        if self.result is None:
            self.result = DetectResult(field1="", field2=0)

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)

    #       symbol
    symbol: Mapped[str] = mapped_column(String(16))
    exchange: Mapped[str] = mapped_column(String(16))

    #       1d, 4h, 1h, 30m, 15m, 5m, 1m
    timeframe: Mapped[str] = mapped_column(String(16))
    timeframe_stop: Mapped[str] = mapped_column(String(16))

    #
    skip: Mapped[int] = mapped_column(BigInteger)

    #       timestamp
    timestamp_start: Mapped[int] = mapped_column(BigInteger)
    timestamp_end: Mapped[int] = mapped_column(BigInteger)

    #   ImpulseStructure, DiagonalLeadingStructure, DiagonalEndingStructure
    structure_name: Mapped[str] = mapped_column(String(64))

    # JSON payload
    # result: Mapped[dict] = mapped_column(JSON, nullable=True, default=None)
    result: Mapped[DetectResult | None] = mapped_column(JSONEncodedObject(DetectResult), nullable=True, default=None)
    error: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)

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
