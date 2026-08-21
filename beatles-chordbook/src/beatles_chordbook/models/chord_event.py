"""A single timed chord occurrence within a song."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from beatles_chordbook.models.chord import Chord


class ChordFunction(str, Enum):
    TONIC = "tonic"
    TONIC_SUBSTITUTE = "tonic_substitute"
    PREDOMINANT = "predominant"
    DOMINANT = "dominant"
    CHROMATIC = "chromatic"
    OTHER = "other"


@dataclass
class ChordEvent:
    """One chord occurrence in the song timeline."""

    index: int
    start: float
    end: float
    chord: Chord
    section: str | None = None
    roman_numeral: str | None = None
    roman_numeral_confidence: float = 1.0
    function: ChordFunction | None = None
    key_tonic: str | None = None  # tonic of the key active at this moment
    key_mode: str | None = None
    source_field: str = "annotations[namespace=chord].data"

    @property
    def duration(self) -> float:
        return self.end - self.start
