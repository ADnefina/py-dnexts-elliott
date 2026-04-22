#!/usr/bin/env python
import argparse
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET_ROOT = PROJECT_ROOT.parent / "py-dnexts-control"

MODEL_FILES = (
    "src/models/job_payload.py",
    "src/models/elliott_wave.py",
    "src/models/elliott_channel_points.py",
    "src/models/detect_result.py",
    "src/models/derivable_dataclass.py",
    "src/models/candle.py",
)

SYNC_DIRS = (
    "src/options",
    "src/waves",
)

SKIP_DIR_NAMES = {"__pycache__"}
ALLOWED_SUFFIXES = {".py"}


def should_sync(path: Path) -> bool:
    if any(part in SKIP_DIR_NAMES for part in path.parts):
        return False
    return path.suffix in ALLOWED_SUFFIXES


def iter_source_files() -> list[Path]:
    files = [PROJECT_ROOT / path for path in MODEL_FILES]

    for rel_dir in SYNC_DIRS:
        src_dir = PROJECT_ROOT / rel_dir
        files.extend(path for path in src_dir.rglob("*") if path.is_file() and should_sync(path))

    return sorted(files)


def sync_file(src: Path, target_root: Path, *, dry_run: bool) -> None:
    rel_path = src.relative_to(PROJECT_ROOT)
    dst = target_root / rel_path

    if not src.exists():
        raise FileNotFoundError(f"Source file does not exist: {src}")

    print(f"{'DRY-RUN ' if dry_run else ''}{rel_path}")
    if dry_run:
        return

    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync selected Elliott source files to py-dnexts-control."
    )
    parser.add_argument(
        "--target-root",
        default=str(DEFAULT_TARGET_ROOT),
        help="Target project root. Defaults to ../py-dnexts-control.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print files that would be copied without writing anything.",
    )
    args = parser.parse_args()

    target_root = Path(args.target_root).expanduser().resolve()
    if not target_root.exists():
        raise FileNotFoundError(f"Target root does not exist: {target_root}")
    if not (target_root / "src").is_dir():
        raise NotADirectoryError(f"Target root does not look like a project: {target_root}")

    copied = 0
    for src in iter_source_files():
        sync_file(src, target_root, dry_run=args.dry_run)
        copied += 1

    action = "Would sync" if args.dry_run else "Synced"
    print(f"{action} {copied} files to {target_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
