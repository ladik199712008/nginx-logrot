"""Command line entry point for the nginx log rotator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .model import RotationPolicy
from .rotate import run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="logrot", description="Rotate nginx access logs by size.")
    parser.add_argument("--dir", required=True, type=Path, help="directory holding the access logs")
    parser.add_argument("--max-bytes", type=int, default=10 * 1024 * 1024, help="rotate files at or above this size")
    parser.add_argument("--keep", type=int, default=7, help="number of gzip archives to retain")
    parser.add_argument("--dry-run", action="store_true", help="report the plan without touching files")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    return parser


def format_report(report: dict) -> str:
    lines = [
        f"scanned: {report['scanned']}",
        f"rotated: {len(report['rotated'])}",
        f"pruned: {len(report['pruned'])}",
    ]
    if report["dry_run"]:
        lines.append("mode: dry-run")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        policy = RotationPolicy(max_bytes=args.max_bytes, keep=args.keep)
        report = run(args.dir, policy, dry_run=args.dry_run)
    except (OSError, ValueError) as exc:
        print(f"logrot: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
