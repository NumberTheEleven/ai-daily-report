#!/usr/bin/env python3
"""Standalone narration.json quality checker.

Usage:
    python validate_narration.py                      # Check latest
    python validate_narration.py --date 2026-05-23    # Check specific date
    python validate_narration.py --date 2026-05-23 --json  # Machine-readable output
"""

import argparse
import json
import os
import sys
from pathlib import Path

from generate_narration import validate_narration

PROJECT_DIR = Path(os.path.dirname(os.path.abspath(__file__)))


def find_latest(data_dir: Path) -> str | None:
    """Find the latest narration.json date."""
    dates = []
    for f in data_dir.glob("*-narration.json"):
        date_str = f.stem.replace("-narration", "")
        if len(date_str) == 10 and date_str[4] == "-":
            dates.append(date_str)
    return max(dates) if dates else None


def check_file(narration_path: Path) -> dict:
    """Read and validate a narration.json file. Returns result dict."""
    if not narration_path.exists():
        return {"errors": [f"File not found: {narration_path}"], "warnings": []}

    try:
        with open(narration_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return {"errors": [f"Invalid JSON: {e}"], "warnings": []}
    except IOError as e:
        return {"errors": [f"Cannot read file: {e}"], "warnings": []}

    return validate_narration(data)


def print_human(result: dict, date_str: str, filepath: Path):
    """Print human-readable validation report."""
    errors = result["errors"]
    warnings = result["warnings"]

    print(f"质检报告: {date_str}")
    print(f"  文件: {filepath}")
    print(f"  错误: {len(errors)} 条")
    print(f"  提醒: {len(warnings)} 条")
    print()

    if errors:
        print("--- 错误（必须修复）---")
        for e in errors:
            print(f"  [ERROR] {e}")
        print()

    if warnings:
        print("--- 提醒（建议改进）---")
        for w in warnings:
            print(f"  [WARN]  {w}")
        print()

    if not errors and not warnings:
        print("  全部通过！")


def main():
    parser = argparse.ArgumentParser(description="Check narration.json quality")
    parser.add_argument("--date", default=None, help="Target date YYYY-MM-DD (default: latest)")
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/)")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    data_dir = Path(args.data_dir) if args.data_dir else PROJECT_DIR / "data"
    date_str = args.date or find_latest(data_dir)

    if not date_str:
        print("ERROR: No narration files found in data/", file=sys.stderr)
        sys.exit(1)

    narration_path = data_dir / f"{date_str}-narration.json"
    result = check_file(narration_path)

    if args.json:
        output = {"date": date_str, "file": str(narration_path), **result}
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        print_human(result, date_str, narration_path)

    # Exit non-zero if there are errors
    if result["errors"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
