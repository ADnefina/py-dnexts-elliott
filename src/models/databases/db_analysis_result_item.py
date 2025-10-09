from entities.analysis_results import AnalysisResults
from entities.commons.registry import mapper_registry


@mapper_registry.mapped_as_dataclass
class DbAnalysisResultItem(AnalysisResults):
    def __post_init__(self):
        pass  # 不做任何事
