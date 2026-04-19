import json

from tools.log_analyzer import filter_events, load_events, render_markdown, summarize_events


def test_log_analyzer_filters_and_summarizes_events(tmp_path):
    path = tmp_path / "events.jsonl"
    events = [
        {
            "event": "RULE_FAIL",
            "pair": "BTC/USDT",
            "timeframe": "30m",
            "rule_name": "diagonal_base",
            "rule_key": "w23_a",
            "result": "FAIL",
        },
        {
            "event": "RULE_FAIL",
            "pair": "ETH/USDT",
            "timeframe": "30m",
            "rule_name": "IMPULSE",
            "rule_key": "w124_a",
            "result": "FAIL",
        },
        {
            "event": "CHILD_VERIFY_FAIL",
            "pair": "BTC/USDT",
            "parent_structure": "ImpulseStructure",
            "child_label": "Wave1",
            "child_timeframe": "30m",
            "final_reason": "Wave1 rejected",
        },
    ]
    path.write_text("\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8")

    loaded = load_events(str(path))
    btc_events = filter_events(loaded, pair="BTC/USDT")
    summary = summarize_events(btc_events)
    report = render_markdown(summary)

    assert len(btc_events) == 2
    assert summary.total_events == 2
    assert summary.event_counts == {"RULE_FAIL": 1, "CHILD_VERIFY_FAIL": 1}
    assert summary.top_rule_failures == [("diagonal_base:w23_a", 1)]
    assert summary.top_child_failures == [("ImpulseStructure->Wave1:30m", 1)]
    assert "diagonal_base:w23_a" in report
    assert "Wave1 rejected" in report
