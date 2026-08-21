"""Song section (structural segmentation)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    """A structural section of a song (e.g. verse, bridge, outro)."""

    name: str
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start
