from datetime import datetime
from typing import List

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)

from entities.commons.json_encoded_object import JSONEncodedObject
from entities.commons.registry import mapper_registry
from dnextsutils.enums import DNextsEnumCheckType
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveType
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
            "job_cache_key",
            name="analysis_jobs_uidx_job_cache_key",
        ),
        Index(
            "ix_analysis_jobs_list_lookup",
            "pair",
            "exchange",
            "timeframe",
            "parent_job_id",
            "timestamp_start",
            "id",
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

    #   job cache key
    #   实现 job 级别缓存
    job_cache_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # timestamp
    timestamp_start: Mapped[int] = mapped_column(BigInteger)
    timestamp_end: Mapped[int] = mapped_column(BigInteger)

    timestamp_start_str: Mapped[str] = mapped_column(String(32), nullable=True, default=None)  #   timestamp_start UTC 字符串
    timestamp_end_str: Mapped[str] = mapped_column(String(32), nullable=True, default=None)  #   timestamp_end UTC 字符串

    #   检测目标
    target_wave_type: Mapped[DNextsEnumWaveType | None] = mapped_column(
        SAEnum(DNextsEnumWaveType, name="enumwavetype"),
        nullable=True,
        default=None,
    )

    #   父 analysis_jobs.id
    parent_job_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=True, default=None)
    #   父 analysis_candidates.id
    parent_candidate_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=True, default=None)

    # 市场趋势：牛市（向上）、熊市（向下）
    market_trend: Mapped[DNextsEnumMarketTrend | None] = mapped_column(
        SAEnum(DNextsEnumMarketTrend, name="enummarkettrend"),
        nullable=True,
        default=None,
    )

    #
    payload: Mapped[JobPayload | None] = mapped_column(JSONEncodedObject(JobPayload), nullable=True, default=None)

    #   已经完整达到目标深度的最终结果
    result: Mapped[DetectResult | None] = mapped_column(
        JSONEncodedObject(DetectResult, decoder=DetectResult.from_storage_dict),
        nullable=True,
        default=None,
    )

    wave_type: Mapped[DNextsEnumWaveType | None] = mapped_column(
        SAEnum(DNextsEnumWaveType, name="enumwavetype"),
        nullable=True,
        default=None,
    )
    wave_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,  # Python 层默认
        server_default=text("0"),  # 数据库层默认
    )

    #   当前timeframe通过了哪些检测项，例如：[DNextsEnumCheckType.rules,DNextsEnumCheckType.geometries]
    current_passed: Mapped[List[DNextsEnumCheckType] | None] = mapped_column(
        JSONEncodedObject(List[DNextsEnumCheckType]),
        nullable=True,
        default=None,
    )

    # 当前 timeframe 本层通过所有检测的波浪，不表达下钻是否成功
    # 无论下钻成功还是失败，只要当前 timeframe 本层检测通过，就写 current_result
    current_result: Mapped[DetectResult | None] = mapped_column(
        JSONEncodedObject(DetectResult, decoder=DetectResult.from_storage_dict),
        nullable=True,
        default=None,
    )

    current_wave_type: Mapped[DNextsEnumWaveType | None] = mapped_column(
        SAEnum(DNextsEnumWaveType, name="enumwavetype"),
        nullable=True,
        default=None,
    )
    current_wave_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,  # Python 层默认
        server_default=text("0"),  # 数据库层默认
    )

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
