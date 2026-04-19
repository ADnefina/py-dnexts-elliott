from dataclasses import dataclass
from typing import Dict, Iterator, Tuple


@dataclass
class ComputeWindow:
    """
    某个 wave_type + timeframe + skip + min_candles 对应的计算窗口。

    min:
        构成该类型波浪的最小蜡烛数量。
        例如 IMPULSE + min_candles=3 => 5 * 3 = 15。

    fast:
        快速扫描窗口，计算成本最低，优先尝试。

    normal:
        正常扫描窗口。配置 max_level=normal 时，尝试 fast -> normal。

    deep:
        深度扫描窗口。配置 max_level=deep 时，尝试 fast -> normal -> deep。
    """

    min: int  # 最小构成窗口（蜡烛数量）
    fast: int  # 快速扫描最大窗口（蜡烛数量）
    normal: int  # 正常扫描最大窗口（蜡烛数量）
    deep: int  # 深度扫描最大窗口（蜡烛数量）

    def __post_init__(self):
        """
        保证窗口单调递增。

        允许 fast == normal 或 normal == deep，
        但不允许 fast < min、normal < fast、deep < normal。
        """
        if self.min <= 0:
            raise ValueError(f"ComputeWindow.invalid min={self.min}")

        if self.fast < self.min:
            raise ValueError(f"ComputeWindow.invalid fast={self.fast}, min={self.min}")

        if self.normal < self.fast:
            raise ValueError(f"ComputeWindow.invalid normal={self.normal}, fast={self.fast}")

        if self.deep < self.normal:
            raise ValueError(f"ComputeWindow.invalid deep={self.deep}, normal={self.normal}")

    def as_dict(self) -> Dict[str, int]:
        """
        方便日志输出或调试。
        """
        return {
            "min": self.min,
            "fast": self.fast,
            "normal": self.normal,
            "deep": self.deep,
        }

    def iter_until(self, max_level: str) -> Iterator[Tuple[str, int]]:
        """
        根据配置的最大尝试级别，生成渐进式扫描窗口。

        fast   => 只试 fast
        normal => fast -> normal
        deep   => fast -> normal -> deep

        max_level=fast:
            yield ("fast", self.fast)

        max_level=normal:
            yield ("fast", self.fast)
            yield ("normal", self.normal)

        max_level=deep:
            yield ("fast", self.fast)
            yield ("normal", self.normal)
            yield ("deep", self.deep)

        这正好对应你的策略：
            先用较小窗口尝试；
            失败后逐级扩大窗口；
            直到 max_level 为止。
        """
        max_level = self.normalize_level(max_level)

        yield "fast", self.fast

        if max_level in ("normal", "deep"):
            yield "normal", self.normal

        if max_level == "deep":
            yield "deep", self.deep

    def max_for_level(self, level: str) -> int:
        """
        获取某个级别对应的最大扫描窗口。
        """
        level = self.normalize_level(level)

        if level == "fast":
            return self.fast

        if level == "normal":
            return self.normal

        if level == "deep":
            return self.deep

        raise ValueError(f"ComputeWindow.invalid level={level}")

    @staticmethod
    def normalize_level(level: str) -> str:
        """
        统一配置值，避免大小写或空字符串导致的问题。
        """
        if not isinstance(level, str) or not level.strip():
            return "normal"

        level = level.strip().lower()

        if level not in ("fast", "normal", "deep"):
            raise ValueError(f"ComputeWindow.invalid level={level}, expected fast/normal/deep")

        return level
