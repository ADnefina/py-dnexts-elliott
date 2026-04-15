from __future__ import annotations

from dataclasses import dataclass, replace
from types import SimpleNamespace


@dataclass
class RuleWave:
    high: float
    low: float
    gross_price_movement: float
    duration: float = 10.0
    gross_percentage_movement: float | None = None
    candle_end_high: float | None = None
    candle_end_low: float | None = None
    candle_end_close: float | None = None

    def __post_init__(self):
        if self.gross_percentage_movement is None:
            self.gross_percentage_movement = self.gross_price_movement
        self.candle_end = SimpleNamespace(
            high=self.high if self.candle_end_high is None else self.candle_end_high,
            low=self.low if self.candle_end_low is None else self.candle_end_low,
            close=(self.high + self.low) / 2 if self.candle_end_close is None else self.candle_end_close,
        )

    @property
    def length(self) -> float:
        return abs(self.high - self.low)

    @property
    def start_end_timestamps(self):
        return [0, int(self.duration)]

    def is_overlap(self, high: float, low: float) -> bool:
        return max(self.low, low) <= min(self.high, high)

    def is_overlap_w(self, target_wave: "RuleWave") -> bool:
        return self.is_overlap(target_wave.high, target_wave.low)

    def gap(self, high: float, low: float) -> float:
        if self.is_overlap(high, low):
            return 0.0
        if self.low > high:
            return self.low - high
        return low - self.high

    def is_price_in_range(self, price: float) -> bool:
        return self.low <= price <= self.high

    def is_valid_up_retracement(self, retrace_wave: "RuleWave", threshold: float) -> bool:
        return retrace_wave.gross_price_movement >= self.gross_price_movement * threshold

    def is_valid_down_retracement(self, retrace_wave: "RuleWave", threshold: float) -> bool:
        return retrace_wave.gross_price_movement >= self.gross_price_movement * threshold


def wave(**kwargs) -> RuleWave:
    defaults = {
        "high": 20.0,
        "low": 10.0,
        "gross_price_movement": 10.0,
        "duration": 10.0,
    }
    defaults.update(kwargs)
    return RuleWave(**defaults)


def changed(base: RuleWave, **kwargs) -> RuleWave:
    return replace(base, **kwargs)


def condition(rule, key: str, trend: str | None = None):
    item = rule.conditions[key]
    if trend == "up":
        return item.get("function_up") or item["function"]
    if trend == "down":
        return item.get("function_down") or item["function"]
    return item["function"]


def assert_condition_contract(rule, expected_keys: list[str]):
    assert list(rule.conditions.keys()) == expected_keys
    for key, item in rule.conditions.items():
        assert isinstance(key, str)
        assert isinstance(item.get("waves"), list)
        assert item.get("message") or item.get("message_up") or item.get("message_down")
        assert item.get("function") or item.get("function_up") or item.get("function_down")
