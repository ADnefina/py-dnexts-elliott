from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func

from entities.commons.json_encoded_object import JSONEncodedObject
from entities.commons.registry import mapper_registry
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_wave_type import EnumWaveType
from sqlalchemy import Enum as SAEnum

from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload


@mapper_registry.mapped_as_dataclass
class AnalysisCandidates:
    """
    记录分析任务的所有级别的候选波浪

    总体架构
    analysis_jobs
        └── analysis_candidates  (递归结构，可无限子浪)
                └── analysis_details  (统一检查记录，type 决定检查类型)
    """

    __tablename__ = "analysis_candidates"
    __table_args__ = ()
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )
    ana_job_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("analysis_jobs.id"), nullable=False, index=True)
    parent_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("analysis_candidates.id"), nullable=False, index=True)

    #
    payload: Mapped[JobPayload] = mapped_column(JSONEncodedObject(JobPayload), nullable=False)

    #   参数
    skip: Mapped[int] = mapped_column(BigInteger)
    wave_option: Mapped[str] = mapped_column(String(64))  #   例如："1,1,1,1,1"

    #       pair
    pair: Mapped[str] = mapped_column(String(16))
    exchange: Mapped[str] = mapped_column(String(16))

    #   锁定的 timeframe
    timeframe: Mapped[str] = mapped_column(String(16))

    # timestamp
    timestamp_start: Mapped[int] = mapped_column(BigInteger)
    timestamp_end: Mapped[int] = mapped_column(BigInteger)

    # 市场趋势：牛市（向上）、熊市（向下）
    market_trend: Mapped[EnumMarketTrend | None] = mapped_column(SAEnum(EnumMarketTrend), nullable=True, default=None)

    #   分析结果
    wave_type: Mapped[EnumWaveType | None] = mapped_column(SAEnum(EnumWaveType), nullable=True, default=None)
    elliott_wave: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)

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
