"""Chord symbol parser.

Handles two notations and normalizes both into the same structural
:class:`~beatles_chordbook.models.chord.Chord`:

1. **Harte shorthand** (used by the Isophonics/JAMS source data), e.g.
   ``C``, ``E:min/5``, ``G:sus4(2)/2``, ``Ab:aug``, ``D:7``, ``N``. The
   bass after ``/`` is a *scale degree* relative to the root (e.g. ``/5``
   means "the fifth of this chord is in the bass"), which is spelled out
   as an absolute note name via :mod:`beatles_chordbook.normalization.pitch`.
2. **Pop/lead-sheet notation**, e.g. ``C``, ``Cm``, ``C7``, ``Cmaj7``,
   ``Cm7``, ``C6``, ``C9``, ``Cdim``, ``C°``, ``Caug``, ``C+``, ``Csus4``,
   ``C/E``, ``F#m7b5``, ``Bb``, ``A7/C#``. Here the bass after ``/`` is
   already an absolute note name.

Nothing is thrown away: unrecognized trailing alterations are preserved
verbatim in ``Chord.extensions``, and the original text is always kept in
``Chord.original_symbol``.
"""

from __future__ import annotations

import re

from beatles_chordbook.models.chord import Chord, ChordQuality
from beatles_chordbook.normalization.pitch import parse_note_name, spell_degree_from_root

_ROOT_RE = re.compile(r"^[A-Ga-g](#|##|b|bb|♯|♭)?")

# Harte quality tokens -> ChordQuality. Longest/most specific keys are tried first
# by iterating in this (already priority-ordered) dict.
_HARTE_QUALITIES: dict[str, ChordQuality] = {
    "maj7": ChordQuality.MAJOR_SEVENTH,
    "maj9": ChordQuality.MAJOR_NINTH,
    "maj6": ChordQuality.SIXTH,
    "maj": ChordQuality.MAJOR,
    "min7": ChordQuality.MINOR_SEVENTH,
    "min9": ChordQuality.MINOR_NINTH,
    "min6": ChordQuality.MINOR_SIXTH,
    "minmaj7": ChordQuality.MINOR_SEVENTH,
    "min": ChordQuality.MINOR,
    "dim7": ChordQuality.DIMINISHED_SEVENTH,
    "dim": ChordQuality.DIMINISHED,
    "hdim7": ChordQuality.HALF_DIMINISHED,
    "hdim": ChordQuality.HALF_DIMINISHED,
    "aug": ChordQuality.AUGMENTED,
    "sus4": ChordQuality.SUS4,
    "sus2": ChordQuality.SUS2,
    "sus": ChordQuality.SUS4,
    "9": ChordQuality.NINTH,
    "7": ChordQuality.DOMINANT_SEVENTH,
    "6": ChordQuality.SIXTH,
    "5": ChordQuality.FIVE,
    "1": ChordQuality.FIVE,  # single-note/power "chord" -- treat as root+5 shorthand
}

# Pop-notation suffix -> ChordQuality, longest keys first (checked in order).
_POP_QUALITIES: list[tuple[str, ChordQuality]] = [
    ("maj7", ChordQuality.MAJOR_SEVENTH),
    ("Maj7", ChordQuality.MAJOR_SEVENTH),
    ("M7", ChordQuality.MAJOR_SEVENTH),
    ("Δ7", ChordQuality.MAJOR_SEVENTH),  # Δ7
    ("maj9", ChordQuality.MAJOR_NINTH),
    ("M9", ChordQuality.MAJOR_NINTH),
    ("m7b5", ChordQuality.HALF_DIMINISHED),
    ("m7-5", ChordQuality.HALF_DIMINISHED),
    ("min7b5", ChordQuality.HALF_DIMINISHED),
    ("ø7", ChordQuality.HALF_DIMINISHED),  # ø7
    ("ø", ChordQuality.HALF_DIMINISHED),  # ø
    ("m9", ChordQuality.MINOR_NINTH),
    ("min9", ChordQuality.MINOR_NINTH),
    ("m6", ChordQuality.MINOR_SIXTH),
    ("min6", ChordQuality.MINOR_SIXTH),
    ("m7", ChordQuality.MINOR_SEVENTH),
    ("min7", ChordQuality.MINOR_SEVENTH),
    ("-7", ChordQuality.MINOR_SEVENTH),
    ("dim7", ChordQuality.DIMINISHED_SEVENTH),
    ("°7", ChordQuality.DIMINISHED_SEVENTH),  # °7
    ("o7", ChordQuality.DIMINISHED_SEVENTH),
    ("dim", ChordQuality.DIMINISHED),
    ("°", ChordQuality.DIMINISHED),  # °
    ("aug", ChordQuality.AUGMENTED),
    ("+", ChordQuality.AUGMENTED),
    ("sus4", ChordQuality.SUS4),
    ("sus2", ChordQuality.SUS2),
    ("sus", ChordQuality.SUS4),
    ("m", ChordQuality.MINOR),
    ("min", ChordQuality.MINOR),
    ("-", ChordQuality.MINOR),
    ("maj", ChordQuality.MAJOR),
    ("M", ChordQuality.MAJOR),
    ("6", ChordQuality.SIXTH),
    ("9", ChordQuality.NINTH),
    ("7", ChordQuality.DOMINANT_SEVENTH),
    ("5", ChordQuality.FIVE),
    ("o", ChordQuality.DIMINISHED),
]


def _normalize_root(raw: str) -> str:
    letter, accidental = parse_note_name(raw)
    from beatles_chordbook.normalization.pitch import format_note_name

    return format_note_name(letter, accidental)


def _parse_harte(symbol: str) -> Chord:
    body = symbol
    bass_token: str | None = None
    if "/" in body:
        body, bass_token = body.split("/", 1)

    if ":" in body:
        root_raw, quality_raw = body.split(":", 1)
    else:
        root_raw, quality_raw = body, "maj"

    root = _normalize_root(root_raw)

    extensions: tuple[str, ...] = ()
    quality_token = quality_raw
    ext_match = re.search(r"\(([^)]*)\)", quality_raw)
    if ext_match:
        extensions = tuple(t.strip() for t in ext_match.group(1).split(",") if t.strip())
        quality_token = quality_raw[: ext_match.start()]

    quality = _HARTE_QUALITIES.get(quality_token)
    if quality is None:
        quality = ChordQuality.OTHER
        if quality_token and quality_token not in ("", "maj"):
            extensions = (quality_token, *extensions)

    bass_name: str | None = None
    if bass_token:
        is_degree_token = bool(re.fullmatch(r"(#{1,2}|b{1,2})?\d+", bass_token))
        bass_name = spell_degree_from_root(root, bass_token) if is_degree_token else _normalize_root(bass_token)

    return Chord(
        root=root,
        quality=quality,
        bass=bass_name,
        extensions=extensions,
        original_symbol=symbol,
    )


def _parse_pop(symbol: str) -> Chord:
    root_match = _ROOT_RE.match(symbol)
    if not root_match:
        return Chord(root=None, quality=ChordQuality.OTHER, original_symbol=symbol)
    root = _normalize_root(root_match.group(0))
    rest = symbol[root_match.end() :]

    bass_name: str | None = None
    if "/" in rest:
        rest, bass_raw = rest.split("/", 1)
        if bass_raw:
            bass_name = _normalize_root(bass_raw)

    quality = ChordQuality.MAJOR
    extensions: tuple[str, ...] = ()
    if rest:
        for token, mapped in _POP_QUALITIES:
            if rest.startswith(token):
                quality = mapped
                leftover = rest[len(token) :]
                if leftover:
                    extensions = (leftover,)
                break
        else:
            quality = ChordQuality.OTHER
            extensions = (rest,)

    return Chord(root=root, quality=quality, bass=bass_name, extensions=extensions, original_symbol=symbol)


def parse_chord(symbol: str) -> Chord:
    """Parse a chord symbol (Harte or pop notation) into a structural Chord.

    Never raises on unrecognized input: falls back to
    ``ChordQuality.OTHER`` with the raw text preserved in ``extensions``
    and ``original_symbol`` so no information from the source is lost.
    """
    text = symbol.strip()
    if text in ("N", "NC", "N.C.", "X", ""):
        return Chord(root=None, quality=ChordQuality.NO_CHORD, original_symbol=symbol)

    if ":" in text:
        return _parse_harte(text)

    if "/" in text:
        bass_part = text.split("/", 1)[1]
        digit_part = bass_part[1:] if bass_part[:1] in ("#", "b") else bass_part
        if digit_part.isdigit():
            # A bare scale-degree bass (e.g. "G/5", "A/b7") is Harte shorthand
            # for an implied-major chord with that scale degree in the bass,
            # not a pop-notation slash chord (whose bass is a note letter).
            return _parse_harte(text)

    return _parse_pop(text)
