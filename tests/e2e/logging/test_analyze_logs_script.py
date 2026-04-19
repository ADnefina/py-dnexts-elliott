import json
import subprocess
import sys

import pytest


@pytest.mark.e2e
def test_analyze_logs_script_outputs_markdown_report(tmp_path):
    path = tmp_path / "events.jsonl"
    output = tmp_path / "report.md"
    events = [
        {
            "event": "RULE_FAIL",
            "pair": "BTC/USDT",
            "timeframe": "30m",
            "rule_name": "diagonal_base",
            "rule_key": "w23_a",
            "result": "FAIL",
        }
    ]
    path.write_text("\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8")

    subprocess.run(
        [
            sys.executable,
            "scripts/analyze_logs.py",
            "--file",
            str(path),
            "--pair",
            "BTC/USDT",
            "--output",
            str(output),
        ],
        check=True,
    )

    report = output.read_text(encoding="utf-8")
    assert "Analysis Log Summary" in report
    assert "RULE_FAIL" in report
    assert "diagonal_base:w23_a" in report
