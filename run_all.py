#!/usr/bin/env python3
"""Run every AoC 2026 day and time each part."""

from __future__ import annotations

import argparse
import importlib.util
import sys
import time
from pathlib import Path
from types import ModuleType

BASE_DIR = Path(__file__).parent.resolve()
DAY_PREFIX = "day"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run every available day and measure execution time for each part.",
    )
    parser.add_argument(
        "--days",
        nargs="+",
        metavar="DAY",
        help="Optional list of days to run (e.g. 1 2 day03). Defaults to all days.",
    )
    return parser.parse_args()


def load_day(day_dir: Path) -> ModuleType:
    module_path = day_dir / f"{day_dir.name}.py"
    spec = importlib.util.spec_from_file_location(day_dir.name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[day_dir.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    args = parse_args()
    days_root = BASE_DIR / "advent_of_code"
    day_dirs = sorted(p for p in days_root.iterdir() if p.is_dir() and p.name.startswith(DAY_PREFIX))
    if args.days:
        wanted = {d.lower().removeprefix(DAY_PREFIX).zfill(2) for d in args.days}
        day_dirs = [p for p in day_dirs if p.name.removeprefix(DAY_PREFIX) in wanted]

    for day_dir in day_dirs:
        module = load_day(day_dir)
        data_file = day_dir / "input.txt"
        if not data_file.exists():
            print(f"{day_dir.name}: skipped (no input.txt)")
            continue
        data = data_file.read_text().strip()
        for part_name in ("part1", "part2"):
            part = getattr(module, part_name, None)
            if part is None:
                continue
            start = time.perf_counter()
            try:
                result = part(data)
            except Exception as exc:  # noqa: BLE001
                result = f"ERROR: {exc}"
            elapsed = time.perf_counter() - start
            print(f"{day_dir.name} {part_name}: {result} ({elapsed:.3f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
