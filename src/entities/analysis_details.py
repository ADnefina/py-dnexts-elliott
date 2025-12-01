from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Text, UniqueConstraint, func

from entities.commons.registry import mapper_registry
from enums.databases.enum_analysis_detail_type import EnumAnalysisDetailType
from sqlalchemy import Enum as SAEnum


@mapper_registry.mapped_as_dataclass
class AnalysisDetails:
    """
    检查结果详细记录

    总体架构
    analysis_jobs
        └── analysis_candidates  (递归结构，可无限子浪)
                └── analysis_details  (统一检查记录，type 决定检查类型)
    """

    __tablename__ = "analysis_details"
    __table_args__ = (
        UniqueConstraint(
            "ana_job_id",
            "ana_candidate_id",
            "detail_type",
            name="analysis_details_uidx_ana_job_candidate_type",
        ),
    )
    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )
    ana_job_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("analysis_jobs.id"), nullable=False, index=True)
    ana_candidate_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("analysis_candidates.id"), nullable=False, index=True)

    #   结果类型
    detail_type: Mapped[EnumAnalysisDetailType] = mapped_column(SAEnum(EnumAnalysisDetailType), nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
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
