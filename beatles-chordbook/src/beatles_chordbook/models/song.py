"""Top-level Song model."""

from __future__ import annotations

from dataclasses import dataclass, field

from beatles_chordbook.models.chord_event import ChordEvent
from beatles_chordbook.models.harmonic import HarmonicAnalysis
from beatles_chordbook.models.key import Key
from beatles_chordbook.models.section import Section


@dataclass(frozen=True)
class SourceRef:
    """Provenance record for a dataset used to build a Song."""

    dataset: str
    file: str
    retrieved: str
    license: str = ""
    url: str = ""


@dataclass
class Song:
    title: str
    artist: str
    album: str | None
    writer: str | None
    duration: float
    key: Key
    secondary_keys: list[Key] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)
    chord_events: list[ChordEvent] = field(default_factory=list)
    sources: list[SourceRef] = field(default_factory=list)
    analysis: HarmonicAnalysis | None = None

    def chords_only(self) -> list[ChordEvent]:
        """Chord events that are not silence/no-chord markers."""
        return [e for e in self.chord_events if not e.chord.is_no_chord]
