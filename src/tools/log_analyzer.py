from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional


@dataclass
class LogAnalysisSummary:
    total_events: int = 0
    event_counts: dict[str, int] = field(default_factory=dict)
    result_counts: dict[str, int] = field(default_factory=dict)
    top_rule_failures: list[tuple[str, int]] = field(default_factory=list)
    top_child_failures: list[tuple[str, int]] = field(default_factory=list)
    top_errors: list[tuple[str, int]] = field(default_factory=list)
    reached_timeframes: dict[str, int] = field(default_factory=dict)
    reached_15m_events: int = 0


def load_events(path: str) -> list[dict[str, Any]]:
    events = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events


def filter_events(events: Iterable[dict[str, Any]], **filters: Any) -> list[dict[str, Any]]:
    active_filters = {key: value for key, value in filters.items() if value is not None}
    result = []
    for event in events:
        matched = True
        for key, expected in active_filters.items():
            actual = event.get(key)
            if isinstance(expected, (list, tuple, set)):
                if actual not in expected:
                    matched = False
                    break
            elif str(actual) != str(expected):
                matched = False
                break
        if matched:
            result.append(event)
    return result


def summarize_events(events: Iterable[dict[str, Any]]) -> LogAnalysisSummary:
    event_counter = Counter()
    result_counter = Counter()
    rule_counter = Counter()
    child_counter = Counter()
    error_counter = Counter()
    timeframe_counter = Counter()
    reached_15m_events = 0
    total = 0

    for event in events:
        total += 1
        event_name = event.get("event")
        if event_name:
            event_counter[str(event_name)] += 1

        result = event.get("result")
        if result:
            result_counter[str(result)] += 1

        timeframe = event.get("timeframe") or event.get("child_timeframe")
        if timeframe:
            timeframe_counter[str(timeframe)] += 1
            if str(timeframe) == "15m":
                reached_15m_events += 1

        if event_name == "RULE_FAIL":
            key = f"{event.get('rule_name')}:{event.get('rule_key')}"
            rule_counter[key] += 1

        if event_name == "CHILD_VERIFY_FAIL":
            key = f"{event.get('parent_structure')}->{event.get('child_label')}:{event.get('child_timeframe')}"
            child_counter[key] += 1

        error_summary = event.get("error_summary") or event.get("final_reason")
        if error_summary:
            error_counter[str(error_summary)] += 1

    return LogAnalysisSummary(
        total_events=total,
        event_counts=dict(event_counter),
        result_counts=dict(result_counter),
        top_rule_failures=rule_counter.most_common(20),
        top_child_failures=child_counter.most_common(20),
        top_errors=error_counter.most_common(20),
        reached_timeframes=dict(timeframe_counter),
        reached_15m_events=reached_15m_events,
    )


def render_markdown(summary: LogAnalysisSummary, *, title: str = "Analysis Log Summary") -> str:
    lines = [f"# {title}", "", f"- total_events: {summary.total_events}", f"- reached_15m_events: {summary.reached_15m_events}"]
    lines.extend(_render_section("Event Counts", summary.event_counts.items()))
    lines.extend(_render_section("Result Counts", summary.result_counts.items()))
    lines.extend(_render_section("Reached Timeframes", summary.reached_timeframes.items()))
    lines.extend(_render_section("Top Rule Failures", summary.top_rule_failures))
    lines.extend(_render_section("Top Child Failures", summary.top_child_failures))
    lines.extend(_render_section("Top Errors", summary.top_errors))
    return "\n".join(lines) + "\n"


def _render_section(title: str, items: Iterable[tuple[str, int]]) -> list[str]:
    lines = ["", f"## {title}"]
    rows = list(items)
    if not rows:
        lines.append("- none")
        return lines
    for key, count in rows:
        lines.append(f"- {key}: {count}")
    return lines
