#!/usr/bin/env python
import argparse
import os
import sys


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from tools.log_analyzer import filter_events, load_events, render_markdown, summarize_events


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze structured Elliott scan JSONL logs.")
    parser.add_argument("--file", required=True, help="Path to analysis-events JSONL file.")
    parser.add_argument("--output", help="Optional markdown output path.")
    parser.add_argument("--event")
    parser.add_argument("--pair")
    parser.add_argument("--exchange")
    parser.add_argument("--timeframe")
    parser.add_argument("--timeframe-stop", dest="timeframe_stop")
    parser.add_argument("--wave-type", dest="wave_type")
    parser.add_argument("--structure")
    parser.add_argument("--child-label", dest="child_label")
    parser.add_argument("--rule-name", dest="rule_name")
    parser.add_argument("--rule-key", dest="rule_key")
    parser.add_argument("--result")
    parser.add_argument("--job-id", dest="job_id")
    parser.add_argument("--parent-job-id", dest="parent_job_id")
    parser.add_argument("--parent-candidate-id", dest="parent_candidate_id")
    parser.add_argument("--candidate-id", dest="candidate_id")
    args = parser.parse_args()

    events = load_events(args.file)
    events = filter_events(
        events,
        event=args.event,
        pair=args.pair,
        exchange=args.exchange,
        timeframe=args.timeframe,
        timeframe_stop=args.timeframe_stop,
        wave_type=args.wave_type,
        structure=args.structure,
        child_label=args.child_label,
        rule_name=args.rule_name,
        rule_key=args.rule_key,
        result=args.result,
        job_id=args.job_id,
        parent_job_id=args.parent_job_id,
        parent_candidate_id=args.parent_candidate_id,
        candidate_id=args.candidate_id,
    )
    report = render_markdown(summarize_events(events))

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
