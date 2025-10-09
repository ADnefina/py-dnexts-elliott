from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


from sqlalchemy import BigInteger
from entities.commons.registry import mapper_registry


@mapper_registry.mapped_as_dataclass
class JobStatusLogs:
    """
    记录每次状态变迁，便于审计和追踪
    """

    __tablename__ = "job_status_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
