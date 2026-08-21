from __future__ import annotations

from beatles_chordbook.analysis.roman_numerals import analyze_chord
from beatles_chordbook.models.key import Key, Mode
from beatles_chordbook.normalization.chord_parser import parse_chord

C_MAJOR = Key(tonic="C", mode=Mode.MAJOR)


def test_diatonic_triads_in_c_major() -> None:
    expectations = {
        "C": "I",
        "Dm": "ii",
        "Em": "iii",
        "F": "IV",
        "G": "V",
        "Am": "vi",
    }
    for symbol, expected in expectations.items():
        result = analyze_chord(parse_chord(symbol), C_MAJOR)
        assert result.numeral == expected, symbol
        assert result.is_diatonic
        assert result.confidence == 1.0


def test_dominant_seventh_is_diatonic_v() -> None:
    result = analyze_chord(parse_chord("G7"), C_MAJOR)
    assert result.numeral == "V7"
    assert result.is_diatonic


def test_secondary_dominant_candidate_labeled_v_of_v() -> None:
    result = analyze_chord(parse_chord("D7"), C_MAJOR)
    assert result.numeral == "V/V"
    assert not result.is_diatonic
    assert result.confidence < 1.0


def test_borrowed_flat_six_major_chord() -> None:
    result = analyze_chord(parse_chord("Ab"), C_MAJOR)
    assert result.numeral == "bVI"
    assert not result.is_diatonic


def test_slash_chord_does_not_change_numeral_root() -> None:
    result = analyze_chord(parse_chord("C/E"), C_MAJOR)
    assert result.numeral == "I"


def test_no_chord_event() -> None:
    result = analyze_chord(parse_chord("N"), C_MAJOR)
    assert result.numeral == ""
    assert result.confidence == 1.0
