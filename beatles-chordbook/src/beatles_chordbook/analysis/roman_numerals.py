"""Roman-numeral analysis of a single chord relative to a key.

The approach is deliberately transparent and rule-based rather than a
black box: a chord's *numeral name* (I, bVI, V/ii, ...) is derived from
the semitone distance of its root from the tonic; its *case and
qualifiers* (upper/lower case, deg symbol, +, 7) come from the chord's
actual quality, not from what the key "should" contain. Whether the
result is presented as certain or as a hedged guess is controlled by the
confidence value returned alongside it (see module docstring in
``harmony_detectors.py`` for how that is used).
"""

from __future__ import annotations

from dataclasses import dataclass

from beatles_chordbook.models.chord import Chord, ChordQuality
from beatles_chordbook.models.chord_event import ChordFunction
from beatles_chordbook.models.key import Key, Mode
from beatles_chordbook.normalization.pitch import pitch_class

# Semitone offset from tonic -> conventional roman-numeral degree name (case-neutral).
_DEGREE_NAMES: dict[int, str] = {
    0: "I",
    1: "bII",
    2: "II",
    3: "bIII",
    4: "III",
    5: "IV",
    6: "#IV",
    7: "V",
    8: "bVI",
    9: "VI",
    10: "bVII",
    11: "VII",
}

# Diatonic quality expectations, keyed by semitone-from-tonic, for each mode.
# A chord whose (semitone, quality) pair appears here is treated as plainly
# diatonic (confidence 1.0, no harmonic device flagged).
_MAJOR_DIATONIC: dict[int, tuple[ChordQuality, ...]] = {
    0: (ChordQuality.MAJOR, ChordQuality.MAJOR_SEVENTH, ChordQuality.SIXTH, ChordQuality.SUS2, ChordQuality.SUS4),
    2: (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH, ChordQuality.MINOR_SIXTH),
    4: (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH),
    5: (ChordQuality.MAJOR, ChordQuality.MAJOR_SEVENTH, ChordQuality.SIXTH, ChordQuality.SUS2, ChordQuality.SUS4),
    7: (ChordQuality.MAJOR, ChordQuality.DOMINANT_SEVENTH, ChordQuality.NINTH, ChordQuality.SUS4, ChordQuality.SUS2),
    9: (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH),
    11: (ChordQuality.DIMINISHED, ChordQuality.HALF_DIMINISHED, ChordQuality.DIMINISHED_SEVENTH),
}
_MINOR_DIATONIC: dict[int, tuple[ChordQuality, ...]] = {
    0: (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH, ChordQuality.MINOR_SIXTH),
    2: (ChordQuality.DIMINISHED, ChordQuality.HALF_DIMINISHED),
    3: (ChordQuality.MAJOR, ChordQuality.MAJOR_SEVENTH),
    5: (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH),
    7: (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH, ChordQuality.MAJOR, ChordQuality.DOMINANT_SEVENTH),
    8: (ChordQuality.MAJOR, ChordQuality.MAJOR_SEVENTH),
    10: (ChordQuality.MAJOR, ChordQuality.MAJOR_SEVENTH),
}

# Secondary-dominant targets: scale degrees (semitone-from-tonic) that a
# dominant-functioning chord is commonly tonicizing, and the numeral used
# to name that target.
_SECONDARY_DOMINANT_TARGETS_MAJOR: dict[int, str] = {2: "ii", 4: "iii", 5: "IV", 9: "vi", 7: "V"}


def _case_numeral(base: str, quality: ChordQuality) -> str:
    if quality.is_minor_family:
        numeral = base.lower()
    else:
        numeral = base
    if quality in (ChordQuality.DIMINISHED, ChordQuality.DIMINISHED_SEVENTH):
        numeral += "°"
    elif quality is ChordQuality.HALF_DIMINISHED:
        numeral += "ø"
    elif quality is ChordQuality.AUGMENTED:
        numeral = base + "+"
    if quality in (ChordQuality.DOMINANT_SEVENTH, ChordQuality.MINOR_SEVENTH, ChordQuality.MAJOR_SEVENTH):
        numeral += "7"
    elif quality in (ChordQuality.NINTH, ChordQuality.MAJOR_NINTH, ChordQuality.MINOR_NINTH):
        numeral += "9"
    elif quality in (ChordQuality.SIXTH, ChordQuality.MINOR_SIXTH):
        numeral += "6"
    elif quality is ChordQuality.SUS4:
        numeral += "sus4"
    elif quality is ChordQuality.SUS2:
        numeral += "sus2"
    return numeral


@dataclass(frozen=True)
class RomanNumeralResult:
    numeral: str
    confidence: float
    function: ChordFunction
    is_diatonic: bool
    semitone_from_tonic: int
    note: str = ""


def _function_for_degree(semitone: int, mode: Mode) -> ChordFunction:
    if mode is Mode.MAJOR:
        if semitone == 0:
            return ChordFunction.TONIC
        if semitone in (9, 4):
            return ChordFunction.TONIC_SUBSTITUTE
        if semitone in (2, 5):
            return ChordFunction.PREDOMINANT
        if semitone in (7, 11):
            return ChordFunction.DOMINANT
        return ChordFunction.CHROMATIC
    if semitone in (0, 3):
        return ChordFunction.TONIC if semitone == 0 else ChordFunction.TONIC_SUBSTITUTE
    if semitone in (2, 5):
        return ChordFunction.PREDOMINANT
    if semitone in (7, 10):
        return ChordFunction.DOMINANT
    return ChordFunction.CHROMATIC


def analyze_chord(chord: Chord, key: Key) -> RomanNumeralResult:
    """Roman-numeral-analyze a single chord against a single key context."""
    if chord.is_no_chord or chord.root is None:
        return RomanNumeralResult("", 1.0, ChordFunction.OTHER, True, 0, "no chord (silence)")

    tonic_pc = pitch_class(key.tonic)
    root_pc = pitch_class(chord.root)
    semitone = (root_pc - tonic_pc) % 12
    base = _DEGREE_NAMES[semitone]

    diatonic_table = _MAJOR_DIATONIC if key.mode is Mode.MAJOR else _MINOR_DIATONIC
    expected_qualities = diatonic_table.get(semitone, ())
    is_diatonic = chord.quality in expected_qualities

    numeral = _case_numeral(base, chord.quality)
    function = _function_for_degree(semitone, key.mode)

    if is_diatonic:
        return RomanNumeralResult(numeral, 1.0, function, True, semitone, "diatonic")

    # Non-diatonic: this is where secondary dominants / borrowed / chromatic
    # chords are distinguished, with confidence reflecting how well the
    # interpretation fits (real classification happens in harmony_detectors,
    # which has neighboring-chord context; here we give a first-pass label).
    if chord.quality.is_dominant_functioning and key.mode is Mode.MAJOR:
        target_semitone = (semitone - 7) % 12
        target_name = _SECONDARY_DOMINANT_TARGETS_MAJOR.get(target_semitone)
        if target_name and target_semitone != 0:
            return RomanNumeralResult(
                f"V/{target_name}", 0.6, ChordFunction.DOMINANT, False, semitone, "secondary dominant candidate"
            )

    if key.mode is Mode.MAJOR and semitone in (1, 3, 5, 8, 10) and chord.quality.is_minor_family or (
        key.mode is Mode.MAJOR and semitone in (3, 8, 10) and not chord.quality.is_minor_family
    ):
        return RomanNumeralResult(numeral, 0.75, function, False, semitone, "possible modal mixture / borrowed chord")

    return RomanNumeralResult(numeral, 0.55, ChordFunction.CHROMATIC, False, semitone, "chromatic chord")
