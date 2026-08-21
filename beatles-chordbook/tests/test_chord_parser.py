from __future__ import annotations

import pytest

from beatles_chordbook.models.chord import ChordQuality
from beatles_chordbook.normalization.chord_parser import parse_chord


@pytest.mark.parametrize(
    ("symbol", "root", "quality", "bass"),
    [
        ("C", "C", ChordQuality.MAJOR, None),
        ("Cm", "C", ChordQuality.MINOR, None),
        ("C7", "C", ChordQuality.DOMINANT_SEVENTH, None),
        ("Cmaj7", "C", ChordQuality.MAJOR_SEVENTH, None),
        ("Cm7", "C", ChordQuality.MINOR_SEVENTH, None),
        ("C6", "C", ChordQuality.SIXTH, None),
        ("C9", "C", ChordQuality.NINTH, None),
        ("Cdim", "C", ChordQuality.DIMINISHED, None),
        ("C°", "C", ChordQuality.DIMINISHED, None),  # C°
        ("Caug", "C", ChordQuality.AUGMENTED, None),
        ("C+", "C", ChordQuality.AUGMENTED, None),
        ("Csus4", "C", ChordQuality.SUS4, None),
        ("C/E", "C", ChordQuality.MAJOR, "E"),
        ("C/G", "C", ChordQuality.MAJOR, "G"),
        ("F#m7b5", "F#", ChordQuality.HALF_DIMINISHED, None),
        ("Bb", "Bb", ChordQuality.MAJOR, None),
        ("A7/C#", "A", ChordQuality.DOMINANT_SEVENTH, "C#"),
    ],
)
def test_pop_notation(symbol: str, root: str, quality: ChordQuality, bass: str | None) -> None:
    chord = parse_chord(symbol)
    assert chord.root == root
    assert chord.quality == quality
    assert chord.bass == bass
    assert chord.original_symbol == symbol


@pytest.mark.parametrize(
    ("symbol", "root", "quality", "bass"),
    [
        ("F", "F", ChordQuality.MAJOR, None),
        ("Eb", "Eb", ChordQuality.MAJOR, None),
        ("G/5", "G", ChordQuality.MAJOR, "D"),
        ("E:min/5", "E", ChordQuality.MINOR, "B"),
        ("C:7", "C", ChordQuality.DOMINANT_SEVENTH, None),
        ("A:min", "A", ChordQuality.MINOR, None),
        ("Ab:aug", "Ab", ChordQuality.AUGMENTED, None),
        ("D:7", "D", ChordQuality.DOMINANT_SEVENTH, None),
        ("A/7", "A", ChordQuality.MAJOR, "G#"),
        ("A/b7", "A", ChordQuality.MAJOR, "G"),
        ("A/6", "A", ChordQuality.MAJOR, "F#"),
        ("A/b6", "A", ChordQuality.MAJOR, "F"),
        ("A/5", "A", ChordQuality.MAJOR, "E"),
        ("C/3", "C", ChordQuality.MAJOR, "E"),
        ("C#:min/5", "C#", ChordQuality.MINOR, "G#"),
        ("F#:min", "F#", ChordQuality.MINOR, None),
    ],
)
def test_harte_notation(symbol: str, root: str, quality: ChordQuality, bass: str | None) -> None:
    chord = parse_chord(symbol)
    assert chord.root == root
    assert chord.quality == quality
    assert chord.bass == bass


def test_harte_sus_with_extension() -> None:
    chord = parse_chord("G:sus4(2)/2")
    assert chord.root == "G"
    assert chord.quality == ChordQuality.SUS4
    assert chord.extensions == ("2",)
    assert chord.bass == "A"


def test_no_chord() -> None:
    chord = parse_chord("N")
    assert chord.is_no_chord
    assert chord.root is None


def test_unknown_symbol_is_preserved_not_dropped() -> None:
    chord = parse_chord("Cwhatever")
    assert chord.root == "C"
    assert chord.original_symbol == "Cwhatever"
    # Unknown quality text must not be silently discarded.
    assert "whatever" in chord.extensions[0] or chord.quality is ChordQuality.OTHER


def test_display_symbol_roundtrip_basic() -> None:
    assert parse_chord("Cm7").display_symbol() == "Cm7"
    assert parse_chord("C/E").display_symbol() == "C/E"
    assert parse_chord("F#m7b5").display_symbol() == "F#m7b5"
