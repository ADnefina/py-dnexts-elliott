from __future__ import annotations
from datetime import datetime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship


from sqlalchemy import BigInteger, DateTime, JSON, String, UniqueConstraint
from sqlalchemy import func
from sqlalchemy import ForeignKey


from entities.commons.registry import mapper_registry


@mapper_registry.mapped_as_dataclass
class JobResults:
    __tablename__ = "job_results"
    __table_args__ = (UniqueConstraint("parent_id", "payload_hash", name="uidx_job_results_parent_payload_hash"),)

    job_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("jobs.id"),  # 🔑 指向 jobs.id
        primary_key=True,
    )

    parent_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    payload_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)  # optional: SHA256 of payload for dedupe

    # JSON payload
    result: Mapped[dict] = mapped_column(JSON, nullable=True, default=None)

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

    # FK relationship (declarative without creating actual FK constraint here for simplicity)
    # job = relationship("Jobs", back_populates="result")


#
# FK relationship (declarative without creating actual FK constraint here for simplicity)
#
# 这里 job 对应 Jobs 里的 result
JobResults.job = relationship("Jobs", back_populates="result")
