from entities.jobs import Jobs
from entities.commons.registry import mapper_registry


@mapper_registry.mapped_as_dataclass
class DbJobItem(Jobs):
    def __post_init__(self):
        pass  # 不做任何事

    # id: int
    # parent_id: int
    # priority: int
    # payload: JobPayload
    # payload_hash: str
    # status: EnumJobStatus

    # attempts: int = 0
    # run_at: datetime = None

    # locked_by: str = None
    # locked_at: datetime = None
    # lease_until: datetime = None
    # error: str = None

    # created_at: datetime = None
    # updated_at: datetime = None
    # finished_at: datetime = None
