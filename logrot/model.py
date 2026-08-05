"""Data model for the nginx log rotator."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class RotationPolicy:
    max_bytes: int = 10 * 1024 * 1024
    keep: int = 7
    suffix: str = ".gz"

    def __post_init__(self) -> None:
        if self.max_bytes <= 0:
            raise ValueError("max_bytes must be positive")
        if self.keep < 0:
            raise ValueError("keep must be zero or greater")


@dataclass(frozen=True)
class LogFile:
    path: Path
    size: int

    @classmethod
    def inspect(cls, path: Path) -> "LogFile":
        return cls(path=path, size=path.stat().st_size)

    @property
    def name(self) -> str:
        return self.path.name

    def rotated_name(self, stamp: str, suffix: str) -> str:
        return f"{self.name}.{stamp}{suffix}"


@dataclass
class RotationPlan:
    policy: RotationPolicy
    targets: list[LogFile] = field(default_factory=list)
    skipped: list[LogFile] = field(default_factory=list)

    def add(self, item: LogFile) -> None:
        if item.size >= self.policy.max_bytes:
            self.targets.append(item)
        else:
            self.skipped.append(item)

    @property
    def should_rotate(self) -> bool:
        return bool(self.targets)
