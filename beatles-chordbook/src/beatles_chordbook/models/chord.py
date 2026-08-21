"""Structural representation of a chord."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ChordQuality(str, Enum):
    """Chord qualities supported by the parser/analysis engine."""

    MAJOR = "maj"
    MINOR = "min"
    DOMINANT_SEVENTH = "7"
    MAJOR_SEVENTH = "maj7"
    MINOR_SEVENTH = "min7"
    SIXTH = "6"
    MINOR_SIXTH = "min6"
    NINTH = "9"
    MAJOR_NINTH = "maj9"
    MINOR_NINTH = "min9"
    DIMINISHED = "dim"
    DIMINISHED_SEVENTH = "dim7"
    HALF_DIMINISHED = "hdim7"
    AUGMENTED = "aug"
    SUS2 = "sus2"
    SUS4 = "sus4"
    FIVE = "5"
    NO_CHORD = "N"
    OTHER = "other"

    @property
    def is_triad_only(self) -> bool:
        return self in (
            ChordQuality.MAJOR,
            ChordQuality.MINOR,
            ChordQuality.DIMINISHED,
            ChordQuality.AUGMENTED,
            ChordQuality.SUS2,
            ChordQuality.SUS4,
            ChordQuality.FIVE,
        )

    @property
    def is_minor_family(self) -> bool:
        return self in (
            ChordQuality.MINOR,
            ChordQuality.MINOR_SEVENTH,
            ChordQuality.MINOR_SIXTH,
            ChordQuality.MINOR_NINTH,
            ChordQuality.DIMINISHED,
            ChordQuality.DIMINISHED_SEVENTH,
            ChordQuality.HALF_DIMINISHED,
        )

    @property
    def is_dominant_functioning(self) -> bool:
        """Qualities that can plausibly function as a dominant (V-type) chord."""
        return self in (ChordQuality.DOMINANT_SEVENTH, ChordQuality.NINTH, ChordQuality.MAJOR)


# Semitone offsets, relative to the chord root, of the notes implied by each quality.
# Used for roman-numeral spelling and for detecting shared/common tones between chords.
QUALITY_INTERVALS: dict[ChordQuality, tuple[int, ...]] = {
    ChordQuality.MAJOR: (0, 4, 7),
    ChordQuality.MINOR: (0, 3, 7),
    ChordQuality.DOMINANT_SEVENTH: (0, 4, 7, 10),
    ChordQuality.MAJOR_SEVENTH: (0, 4, 7, 11),
    ChordQuality.MINOR_SEVENTH: (0, 3, 7, 10),
    ChordQuality.SIXTH: (0, 4, 7, 9),
    ChordQuality.MINOR_SIXTH: (0, 3, 7, 9),
    ChordQuality.NINTH: (0, 4, 7, 10, 14),
    ChordQuality.MAJOR_NINTH: (0, 4, 7, 11, 14),
    ChordQuality.MINOR_NINTH: (0, 3, 7, 10, 14),
    ChordQuality.DIMINISHED: (0, 3, 6),
    ChordQuality.DIMINISHED_SEVENTH: (0, 3, 6, 9),
    ChordQuality.HALF_DIMINISHED: (0, 3, 6, 10),
    ChordQuality.AUGMENTED: (0, 4, 8),
    ChordQuality.SUS2: (0, 2, 7),
    ChordQuality.SUS4: (0, 5, 7),
    ChordQuality.FIVE: (0, 7),
}


@dataclass(frozen=True)
class Chord:
    """A structural chord: root, quality, optional bass, optional extensions.

    The original chord symbol as it appeared in the source is always
    preserved in ``original_symbol`` so provenance is never lost.
    """

    root: str | None  # e.g. "C", "F#", "Bb"; None for a no-chord (silence) event
    quality: ChordQuality
    bass: str | None = None  # note name in the bass, e.g. "E" for C/E; None if root position
    extensions: tuple[str, ...] = field(default_factory=tuple)  # e.g. ("9",), ("b7",)
    original_symbol: str = ""

    @property
    def is_slash_chord(self) -> bool:
        return self.bass is not None and self.bass != self.root

    @property
    def is_no_chord(self) -> bool:
        return self.quality is ChordQuality.NO_CHORD or self.root is None

    def display_symbol(self) -> str:
        """A clean pop-notation symbol for display purposes (not the raw source text)."""
        if self.is_no_chord:
            return "N.C."
        quality_suffix = {
            ChordQuality.MAJOR: "",
            ChordQuality.MINOR: "m",
            ChordQuality.DOMINANT_SEVENTH: "7",
            ChordQuality.MAJOR_SEVENTH: "maj7",
            ChordQuality.MINOR_SEVENTH: "m7",
            ChordQuality.SIXTH: "6",
            ChordQuality.MINOR_SIXTH: "m6",
            ChordQuality.NINTH: "9",
            ChordQuality.MAJOR_NINTH: "maj9",
            ChordQuality.MINOR_NINTH: "m9",
            ChordQuality.DIMINISHED: "dim",
            ChordQuality.DIMINISHED_SEVENTH: "dim7",
            ChordQuality.HALF_DIMINISHED: "m7b5",
            ChordQuality.AUGMENTED: "aug",
            ChordQuality.SUS2: "sus2",
            ChordQuality.SUS4: "sus4",
            ChordQuality.FIVE: "5",
            ChordQuality.OTHER: "",
        }[self.quality]
        ext = "".join(f"({e})" for e in self.extensions)
        base = f"{self.root}{quality_suffix}{ext}"
        if self.is_slash_chord:
            base += f"/{self.bass}"
        return base

    def pitch_classes(self, root_pc_lookup: dict[str, int]) -> tuple[int, ...]:
        """Absolute pitch classes (0-11) implied by this chord's quality, given a
        lookup table from note-name to pitch class."""
        if self.is_no_chord or self.root is None:
            return ()
        root_pc = root_pc_lookup[self.root]
        intervals = QUALITY_INTERVALS.get(self.quality, (0,))
        return tuple(sorted({(root_pc + i) % 12 for i in intervals}))
