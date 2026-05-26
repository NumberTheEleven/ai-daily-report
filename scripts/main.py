#!/usr/bin/env python3
"""Daily AI Report — Run all collectors and save results to JSON.

Usage:
    python main.py [--date YYYY-MM-DD] [--out FILE] [--pretty]

Output is written to data/<date>-collector-results.json by default,
and also printed to stdout for piping into the report generator.
"""

import argparse
import json
import logging
import os
import sys
from datetime import date
from pathlib import Path

from collectors.github_trending import GitHubTrendingCollector
from collectors.model_updates import ModelUpdatesCollector
from collectors.ai_tools import AIToolsCollector
from collectors.leaderboard import LeaderboardCollector
from collectors.thought_leaders import ThoughtLeadersCollector
from logger import StepLogger

logging.getLogger().setLevel(logging.WARNING)

COLLECTORS = [
    ("github_trending", GitHubTrendingCollector),
    ("model_updates", ModelUpdatesCollector),
    ("ai_tools", AIToolsCollector),
    ("thought_leaders", ThoughtLeadersCollector),
    ("leaderboard", LeaderboardCollector),
]


def run_all(target_date: date, log: StepLogger) -> dict:
    results = {}
    total_items = 0
    total_errors = 0

    for name, cls in COLLECTORS:
        log.step_start(name)
        collector = cls()
        try:
            result = collector.run(target_date=target_date)
            results[name] = result.to_dict()
            n = len(result.items)
            e = len(result.errors)
            total_items += n
            total_errors += e
            log.step_ok(f"{n} items" + (f", {e} errors" if e else ""))
        except Exception as exc:
            total_errors += 1
            log.step_error(exc, {"collector": name, "date": target_date.isoformat()})
            results[name] = {"items": [], "errors": [str(exc)]}

    results["_meta"] = {
        "date": target_date.isoformat(),
        "total_items": total_items,
        "total_errors": total_errors,
        "collectors_run": len(COLLECTORS),
    }
    return results


def main():
    parser = argparse.ArgumentParser(description="Run all AI daily report collectors")
    parser.add_argument("--date", type=str, default=None,
                        help="Target date YYYY-MM-DD (default: today)")
    parser.add_argument("--out", type=str, default=None,
                        help="Output JSON file path")
    parser.add_argument("--pretty", action="store_true",
                        help="Pretty-print JSON")
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress per-collector output")
    args = parser.parse_args()

    target_date = date.fromisoformat(args.date) if args.date else date.today()
    date_str = target_date.isoformat()

    # Custom step logger for this run
    log_path = Path(f"logs/{date_str}-pipeline.log")
    log = StepLogger(log_path)

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

    if not args.quiet:
        print(f"=== AI Daily Report Collectors — {date_str} ===")

    log.step_start("collect", f"date={date_str}")
    results = run_all(target_date, log)

    meta = results["_meta"]
    log.step_ok(f"total={meta['total_items']} items, errors={meta['total_errors']}")

    # Save to file
    out_path = args.out or f"data/{date_str}-collector-results.json"
    log.step_start("save", f"path={out_path}")
    try:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        indent = 2 if args.pretty else None
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=indent)
        file_size = os.path.getsize(out_path)
        log.step_ok(f"{file_size} bytes written")
    except Exception as exc:
        log.step_error(exc, {"path": out_path})
        log.close()
        sys.exit(1)

    log.close()

    if not args.quiet:
        print(f"  Log: {log.path()}")

    # Collector-level errors (network timeouts etc.) are non-fatal;
    # they're recorded in the JSON and log for the report generator to handle.
    # Only exit non-zero if no items were collected at all.
    if meta["total_items"] == 0:
        print("ERROR: No items collected", file=sys.stderr)
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
