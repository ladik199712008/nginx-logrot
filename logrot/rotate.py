"""Size-based rotation and gzip compression for nginx access logs."""

from __future__ import annotations

import gzip
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .model import LogFile, RotationPlan, RotationPolicy

DEFAULT_PATTERN = "*.log"


def timestamp(now: datetime | None = None) -> str:
    moment = now or datetime.now(timezone.utc)
    return moment.strftime("%Y%m%dT%H%M%SZ")


def discover(directory: Path, pattern: str = DEFAULT_PATTERN) -> list[LogFile]:
    if not directory.is_dir():
        raise NotADirectoryError(f"{directory} is not a directory")
    return [LogFile.inspect(path) for path in sorted(directory.glob(pattern)) if path.is_file()]


def plan_rotation(files: Iterable[LogFile], policy: RotationPolicy) -> RotationPlan:
    plan = RotationPlan(policy=policy)
    for item in files:
        plan.add(item)
    return plan


def compress(source: Path, suffix: str = ".gz") -> Path:
    target = source.with_name(source.name + suffix)
    with source.open("rb") as raw, gzip.open(target, "wb") as packed:
        shutil.copyfileobj(raw, packed)
    return target


def rotate_file(item: LogFile, policy: RotationPolicy, stamp: str) -> Path:
    archive = item.path.with_name(item.rotated_name(stamp, policy.suffix))
    with item.path.open("rb") as raw, gzip.open(archive, "wb") as packed:
        shutil.copyfileobj(raw, packed)
    item.path.write_bytes(b"")
    return archive


def prune(directory: Path, keep: int, pattern: str = "*.log.*.gz") -> list[Path]:
    if keep < 0:
        raise ValueError("keep must be zero or greater")
    archives = sorted(path for path in directory.glob(pattern) if path.is_file())
    stale = archives[: max(0, len(archives) - keep)]
    for path in stale:
        path.unlink()
    return stale


def run(
    directory: Path,
    policy: RotationPolicy,
    dry_run: bool = False,
    pattern: str = DEFAULT_PATTERN,
    stamp: str | None = None,
) -> dict:
    files = discover(directory, pattern)
    plan = plan_rotation(files, policy)
    mark = stamp or timestamp()
    rotated: list[str] = []
    for item in plan.targets:
        if dry_run:
            rotated.append(item.name)
        else:
            rotated.append(rotate_file(item, policy, mark).name)
    archive_glob = f"{pattern}.*{policy.suffix}"
    removed = [] if dry_run else [path.name for path in prune(directory, policy.keep, archive_glob)]
    return {
        "scanned": len(files),
        "rotated": rotated,
        "skipped": [item.name for item in plan.skipped],
        "pruned": removed,
        "dry_run": dry_run,
    }
