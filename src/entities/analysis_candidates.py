from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func

from entities.commons.json_encoded_object import JSONEncodedObject
from entities.commons.registry import mapper_registry
from enums.enum_check_type import EnumCheckType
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
    __table_args__ = (
        UniqueConstraint(
            "ana_job_id",
            "wave_option",
            name="analysis_candidates_uidx_ana_job_wave_option",
        ),
    )
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )
    ana_job_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("analysis_jobs.id", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    #   参数
    wave_option: Mapped[str] = mapped_column(String(64))  #   例如："1,1,1,1,1"

    elliott_wave: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)
    error_type: Mapped[EnumCheckType | None] = mapped_column(SAEnum(EnumCheckType), nullable=True, default=None)
    error_desc: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)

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
