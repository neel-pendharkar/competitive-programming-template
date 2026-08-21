"""Pitch-class arithmetic and note-name spelling helpers.

This is plain music theory (pitch-class math, letter-distance spelling),
not content copied from any source — it underlies both the chord parser
(spelling Harte scale-degree bass notes as letter names) and the
roman-numeral engine (spelling scale degrees relative to a key).
"""

from __future__ import annotations

LETTERS = ["C", "D", "E", "F", "G", "A", "B"]
NATURAL_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# Degree token (as used in Harte chord shorthand) -> semitone offset from root.
DEGREE_SEMITONES: dict[str, int] = {
    "1": 0,
    "b2": 1,
    "2": 2,
    "#2": 3,
    "b3": 3,
    "3": 4,
    "4": 5,
    "#4": 6,
    "b5": 6,
    "5": 7,
    "#5": 8,
    "b6": 8,
    "6": 9,
    "bb7": 9,
    "b7": 10,
    "7": 11,
    "b9": 1,
    "9": 2,
    "#9": 3,
    "11": 5,
    "#11": 6,
    "b13": 8,
    "13": 9,
}

# Diatonic letter-step distance implied by each *natural* degree number (1-7).
DEGREE_LETTER_STEPS: dict[int, int] = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6}

_NOTE_NAME_RE_CACHE: dict[str, tuple[str, int]] = {}


def parse_note_name(name: str) -> tuple[str, int]:
    """Split a note name like 'F#', 'Bb', 'C' into (letter, accidental_semitones)."""
    if name in _NOTE_NAME_RE_CACHE:
        return _NOTE_NAME_RE_CACHE[name]
    letter = name[0].upper()
    accidental = 0
    for ch in name[1:]:
        if ch in ("#", "♯"):
            accidental += 1
        elif ch in ("b", "♭"):
            accidental -= 1
    result = (letter, accidental)
    _NOTE_NAME_RE_CACHE[name] = result
    return result


def pitch_class(name: str) -> int:
    """Absolute pitch class (0-11) of a note name, e.g. 'F#' -> 6."""
    letter, accidental = parse_note_name(name)
    return (NATURAL_PC[letter] + accidental) % 12


def format_note_name(letter: str, accidental: int) -> str:
    if accidental == 0:
        return letter
    symbol = "#" if accidental > 0 else "b"
    return letter + symbol * abs(accidental)


def spell_degree_from_root(root: str, degree_token: str) -> str:
    """Spell the note reached from ``root`` by a Harte scale-degree token
    (e.g. '5', 'b7', '3') as a letter note name, using letter-distance
    spelling so the result reads as a proper scale degree rather than an
    arbitrary enharmonic pitch class.
    """
    root_letter, root_accidental = parse_note_name(root)
    root_pc = pitch_class(root)

    # Degree number drives how many diatonic letters we step (a "7" is always
    # a 7th *above* the root by letter name, regardless of accidentals).
    digits = "".join(ch for ch in degree_token if ch.isdigit())
    degree_number = int(digits) if digits else 1
    # Fold compound degrees (9, 11, 13) down to their simple-interval letter step.
    simple_degree = ((degree_number - 1) % 7) + 1
    letter_steps = DEGREE_LETTER_STEPS[simple_degree]

    root_letter_index = LETTERS.index(root_letter)
    target_letter = LETTERS[(root_letter_index + letter_steps) % 7]
    target_natural_pc = NATURAL_PC[target_letter]

    semitone_offset = DEGREE_SEMITONES.get(degree_token)
    if semitone_offset is None:
        # Unknown degree token: fall back to treating it as already a note name.
        return degree_token
    expected_pc = (root_pc + semitone_offset) % 12

    # Choose the smallest-magnitude accidental (in [-2, 2]) that reaches
    # expected_pc from the target letter's natural pitch class.
    accidental = expected_pc - target_natural_pc
    accidental = min((accidental, accidental - 12, accidental + 12), key=abs)
    return format_note_name(target_letter, accidental)


def transpose_letter(root: str, semitones: int, prefer_flats: bool | None = None) -> str:
    """Transpose a note name by a number of semitones, spelling the result
    with reasonable enharmonic preference."""
    root_letter, root_accidental = parse_note_name(root)
    root_pc = pitch_class(root)
    target_pc = (root_pc + semitones) % 12
    if prefer_flats is None:
        prefer_flats = root_accidental < 0
    sharp_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    flat_names = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
    return flat_names[target_pc] if prefer_flats else sharp_names[target_pc]
