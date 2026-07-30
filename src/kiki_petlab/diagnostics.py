"""Structured diagnostics shared by the CLI, tests, and release gate."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable


@dataclass(frozen=True)
class Diagnostic:
    code: str
    message: str
    severity: str = "error"
    location: str | None = None
    repair: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        return asdict(self)


def has_failures(items: Iterable[Diagnostic], *, strict: bool = False) -> bool:
    failing = {"error"}
    if strict:
        failing.add("warning")
    return any(item.severity in failing for item in items)
