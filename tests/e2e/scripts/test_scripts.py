import json
import subprocess
import sys

import pytest


@pytest.mark.e2e
def test_generate_wave_rule_condition_messages_script_writes_payload(tmp_path):
    output = tmp_path / "wave_rule_condition_messages.json"

    subprocess.run(
        [
            sys.executable,
            "scripts/generate_wave_rule_condition_messages.py",
            "--output",
            str(output),
        ],
        check=True,
    )

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert "IMPULSE" in payload
    assert "DIAGONAL_LEADING" in payload
    assert payload["IMPULSE"]
    assert all("message" in item and "message_chs" in item for item in payload["IMPULSE"].values())


@pytest.mark.e2e
def test_sync_elliott_to_control_script_dry_run_does_not_write(tmp_path):
    target_root = tmp_path / "py-dnexts-control"
    (target_root / "src").mkdir(parents=True)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/sync_elliott_to_control.py",
            "--target-root",
            str(target_root),
            "--dry-run",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    assert "Would sync 25 files" in result.stdout
    assert "DRY-RUN src/models/job_payload.py" in result.stdout
    assert not (target_root / "src" / "models" / "job_payload.py").exists()


@pytest.mark.e2e
def test_sync_elliott_to_control_script_copies_only_python_sources(tmp_path):
    target_root = tmp_path / "py-dnexts-control"
    (target_root / "src").mkdir(parents=True)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/sync_elliott_to_control.py",
            "--target-root",
            str(target_root),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    assert "Synced 25 files" in result.stdout
    assert (target_root / "src" / "models" / "job_payload.py").exists()
    assert (target_root / "src" / "waves" / "analyzers" / "wave_analyzer.py").exists()
    assert (target_root / "src" / "waves" / "builders" / "wave_builder.py").exists()
    assert not (target_root / "src" / "waves" / "__pycache__").exists()
    assert not list(target_root.rglob("*.pyc"))
