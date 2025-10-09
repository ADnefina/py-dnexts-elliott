from entities.job_results import JobResults
from entities.commons.registry import mapper_registry


@mapper_registry.mapped_as_dataclass
class DbJobResultItem(JobResults):
    def __post_init__(self):
        pass  # 不做任何事
