from __future__ import annotations
from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship


from sqlalchemy import BigInteger, Integer, Text, DateTime, Enum, JSON, String, UniqueConstraint
from sqlalchemy import Index, func

from entities.commons.registry import mapper_registry
from enums.enum_job_status import EnumJobStatus


@mapper_registry.mapped_as_dataclass
class Jobs:
    __tablename__ = "jobs"
    __table_args__ = (
        Index("idx_jobs_ready", "status", "run_at", "priority", "id"),
        # optional unique for dedupe: on payload_hash + parent_id or payload_hash + root_id
        UniqueConstraint("parent_id", "payload_hash", name="uidx_jobs_parent_payload_hash"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        init=False,  # 不放到 dataclass __init__ 参数里，配合 @mapper_registry.mapped_as_dataclass
    )

    parent_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)  # JSON payload
    payload_hash: Mapped[str | None] = mapped_column(
        String(128), nullable=True, default=None
    )  # optional: SHA256 of payload for dedupe
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), default=None)

    status: Mapped[EnumJobStatus] = mapped_column(
        Enum(EnumJobStatus, native_enum=False),
        nullable=False,
        default=EnumJobStatus.queued,
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    locked_by: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True, default=None)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=func.now(),
        init=False,  # 不放到 dataclass __init__ 参数里，配合 @mapper_registry.mapped_as_dataclass
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        default=func.now(),
        init=False,  # 不放到 dataclass __init__ 参数里，配合 @mapper_registry.mapped_as_dataclass
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        init=False,  # 不放到 dataclass __init__ 参数里，配合 @mapper_registry.mapped_as_dataclass
    )
    error: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)

    # optional: link to results table
    # result = relationship("JobResults", uselist=False, back_populates="job", cascade="all, delete-orphan")


#
#   定义外键
#   这里 .result 对应 JobResults 里的 .job
#
Jobs.result = relationship("JobResults", uselist=False, back_populates="job", cascade="all, delete-orphan")
