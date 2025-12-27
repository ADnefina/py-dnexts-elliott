from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func, text

from entities.commons.json_encoded_object import JSONEncodedObject
from entities.commons.registry import mapper_registry
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_wave_type import EnumWaveType
from sqlalchemy import Enum as SAEnum

from models.detect_result import DetectResult
from models.job_payload import JobPayload


@mapper_registry.mapped_as_dataclass
class AnalysisJobs:
    """
    记录每一次分析任务

    总体架构
    analysis_jobs
        └── analysis_candidates  (递归结构，可无限子浪)
    """

    __tablename__ = "analysis_jobs"
    __table_args__ = (
        UniqueConstraint(
            "pair",
            "exchange",
            "timeframe",
            "timestamp_start",
            "timestamp_end",
            "target_wave_type",
            name="analysis_jobs_uidx_symbol_exchange_timeframe_ts_target",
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
    timestamp_start_str: Mapped[str] = mapped_column(String(32), nullable=True, default=None)  #   timestamp_start UTC 字符串
    timestamp_end_str: Mapped[str] = mapped_column(String(32), nullable=True, default=None)  #   timestamp_end UTC 字符串

    #   检测目标
    target_wave_type: Mapped[EnumWaveType | None] = mapped_column(SAEnum(EnumWaveType), nullable=True, default=None)

    #   父 analysis_jobs.id
    parent_job_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=True, default=None)
    #   父 analysis_candidates.id
    parent_candidate_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=True, default=None)

    # 市场趋势：牛市（向上）、熊市（向下）
    market_trend: Mapped[EnumMarketTrend | None] = mapped_column(SAEnum(EnumMarketTrend), nullable=True, default=None)
    wave_type: Mapped[EnumWaveType | None] = mapped_column(SAEnum(EnumWaveType), nullable=True, default=None)
    wave_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,  # Python 层默认
        server_default=text("0"),  # 数据库层默认
    )

    #
    payload: Mapped[JobPayload | None] = mapped_column(JSONEncodedObject(JobPayload), nullable=True, default=None)
    result: Mapped[DetectResult | None] = mapped_column(JSONEncodedObject(DetectResult), nullable=True, default=None)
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
