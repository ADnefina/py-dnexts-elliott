import json
import os
import sys

import pytest
import ray

SRC_DIR = os.path.join(os.getcwd(), "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)


@ray.remote
def _write_analysis_event(path: str, index: int):
    src_dir = os.path.join(os.getcwd(), "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from utils.analysis_event_logger import AnalysisEventLogger

    AnalysisEventLogger.configure_for_tests(enabled=True, path=path, run_id="ray-test-run")
    AnalysisEventLogger.emit(
        "RAY_EVENT",
        {
            "pair": "BTC/USDT",
            "timeframe": "30m",
            "index": index,
        },
    )
    return index


@pytest.mark.integration
def test_analysis_event_logger_supports_ray_multiprocess_writes(tmp_path):
    path = str(tmp_path / "ray-events.jsonl")

    try:
        indexes = ray.get([_write_analysis_event.remote(path, index) for index in range(25)])
    finally:
        ray.shutdown()
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]

    assert sorted(indexes) == list(range(25))
    assert len(rows) == 25
    assert sorted(row["index"] for row in rows) == list(range(25))
    assert {row["event"] for row in rows} == {"RAY_EVENT"}
    assert {row["run_id"] for row in rows} == {"ray-test-run"}
