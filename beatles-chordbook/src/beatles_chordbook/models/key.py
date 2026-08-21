"""Musical key representation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Mode(str, Enum):
    MAJOR = "major"
    MINOR = "minor"


@dataclass(frozen=True)
class Key:
    """A musical key/tonal center, with provenance for where it came from."""

    tonic: str  # e.g. "C", "A"
    mode: Mode
    source: str = ""  # e.g. "isophonics key_mode annotation"
    confidence: float = 1.0
    start: float | None = None  # seconds; None means "whole song" / not time-scoped
    end: float | None = None
    label: str = ""  # e.g. "bridge modulation"

    def __str__(self) -> str:
        return f"{self.tonic} {self.mode.value}"
