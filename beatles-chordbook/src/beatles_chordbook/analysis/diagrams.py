"""Programmatic guitar chord-diagram generation.

Fingerings are *derived*, not looked up from any chord-chart website or
image: :func:`find_voicing` brute-forces standard-tuning fretboard
positions using plain pitch-class arithmetic (the same interval tables
used elsewhere in the analysis engine) until it finds a voicing that
contains every pitch class the chord's quality implies, with the chord
root in the bass. :func:`render_svg` then draws that voicing as an
original SVG fretboard diagram -- no image assets, no copied artwork.
"""

from __future__ import annotations

from dataclasses import dataclass

from beatles_chordbook.models.chord import QUALITY_INTERVALS, Chord, ChordQuality
from beatles_chordbook.normalization.pitch import pitch_class

# Standard tuning, low string (6) to high string (1).
_OPEN_STRING_PC = [4, 9, 2, 7, 11, 4]  # E A D G B E
_STRING_NAMES = ["E", "A", "D", "G", "B", "e"]
_MAX_FINGERS = 4
_WINDOW = 4  # frets visible in one diagram position


@dataclass(frozen=True)
class Voicing:
    root: str
    quality: ChordQuality
    frets: list[int | None]  # length 6, low-to-high string; None = muted
    base_fret: int  # 1 = open position; otherwise the fret shown at top of diagram

    @property
    def open_position(self) -> bool:
        return self.base_fret == 1


def _required_pcs(root_pc: int, quality: ChordQuality) -> set[int]:
    intervals = QUALITY_INTERVALS.get(quality, (0, 4, 7))
    return {(root_pc + i) % 12 for i in intervals}


def find_voicing(chord: Chord) -> Voicing | None:
    """Find a playable open/low-position voicing for ``chord`` by brute
    force over standard-tuning fret positions. Returns None if the chord
    has no root (e.g. a no-chord marker)."""
    if chord.root is None:
        return None
    root_pc = pitch_class(chord.root)
    required = _required_pcs(root_pc, chord.quality)

    best: Voicing | None = None
    for base_fret in range(0, 10):
        window_frets = range(0, _WINDOW + 1) if base_fret == 0 else range(base_fret, base_fret + _WINDOW)
        # Try every combination of (mute | fret-in-window) per string via
        # simple recursive search; the search space per base_fret is at
        # most 6^6 and this only runs a handful of times per chord.
        found = _search_window(root_pc, required, window_frets, base_fret)
        if found is not None:
            best = Voicing(
                root=chord.root,
                quality=chord.quality,
                frets=found,
                base_fret=1 if base_fret == 0 else base_fret,
            )
            break
    return best


def _search_window(root_pc: int, required: set[int], window: range, base_fret: int) -> list[int | None] | None:
    options_per_string: list[list[int | None]] = []
    for open_pc in _OPEN_STRING_PC:
        opts: list[int | None] = [None]
        for f in window:
            opts.append(f)
        options_per_string.append(opts)

    best_choice: list[int | None] | None = None
    best_score: tuple | None = None

    def recurse(i: int, choice: list[int | None]) -> None:
        nonlocal best_choice, best_score
        if i == 6:
            sounded = [(s, f) for s, f in enumerate(choice) if f is not None]
            if len(sounded) < 3:
                return
            lowest_string_idx = sounded[0][0]
            lowest_fret = choice[lowest_string_idx]
            lowest_pc = (_OPEN_STRING_PC[lowest_string_idx] + lowest_fret) % 12
            if lowest_pc != root_pc:
                return
            pcs = {(_OPEN_STRING_PC[s] + f) % 12 for s, f in sounded}
            if pcs != required:
                return
            fretted = [f for f in choice if f and f > 0]
            if len(fretted) > _MAX_FINGERS:
                return
            span = (max(fretted) - min(fretted)) if fretted else 0
            if span > 3:
                return
            score = (-len(sounded), len(fretted), span)
            if best_score is None or score < best_score:
                best_score = score
                best_choice = list(choice)
            return
        for opt in options_per_string[i]:
            choice.append(opt)
            recurse(i + 1, choice)
            choice.pop()

    recurse(0, [])
    if best_choice and base_fret > 0 and not any(f == base_fret for f in best_choice if f is not None):
        return None
    return best_choice


_SVG_WIDTH = 160
_SVG_HEIGHT = 215
_MARGIN_X = 24
_MARGIN_TOP = 58
_FRET_H = 30
_STRING_GAP = (_SVG_WIDTH - 2 * _MARGIN_X) / 5


def render_svg(voicing: Voicing, symbol: str, roman_numeral: str | None) -> str:
    lines: list[str] = []
    lines.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_SVG_WIDTH} {_SVG_HEIGHT}" '
        f'width="{_SVG_WIDTH}" height="{_SVG_HEIGHT}" font-family="Georgia, serif">'
    )
    lines.append(f'<rect x="0" y="0" width="{_SVG_WIDTH}" height="{_SVG_HEIGHT}" fill="white"/>')

    title = symbol
    title_font_size = 15 if len(title) <= 8 else 12
    lines.append(
        f'<text x="{_SVG_WIDTH / 2}" y="16" text-anchor="middle" font-size="{title_font_size}" '
        f'font-weight="bold">{title}</text>'
    )
    if roman_numeral:
        lines.append(
            f'<text x="{_SVG_WIDTH / 2}" y="30" text-anchor="middle" font-size="11" fill="#555">{roman_numeral}</text>'
        )

    grid_top = _MARGIN_TOP
    grid_bottom = grid_top + _FRET_H * _WINDOW
    for i in range(_WINDOW + 1):
        y = grid_top + i * _FRET_H
        width = 2 if (i == 0 and voicing.open_position) else 1
        lines.append(
            f'<line x1="{_MARGIN_X}" y1="{y}" x2="{_SVG_WIDTH - _MARGIN_X}" y2="{y}" stroke="black" stroke-width="{width}"/>'
        )
    for s in range(6):
        x = _MARGIN_X + s * _STRING_GAP
        lines.append(f'<line x1="{x}" y1="{grid_top}" x2="{x}" y2="{grid_bottom}" stroke="black" stroke-width="1"/>')

    if not voicing.open_position:
        lines.append(
            f'<text x="{_MARGIN_X - 8}" y="{grid_top + _FRET_H / 2 + 4}" text-anchor="end" font-size="11">'
            f"{voicing.base_fret}fr</text>"
        )

    marker_row_y = grid_top - 14
    for s, fret in enumerate(voicing.frets):
        x = _MARGIN_X + s * _STRING_GAP
        if fret is None:
            lines.append(
                f'<text x="{x}" y="{marker_row_y + 4}" text-anchor="middle" font-size="12">×</text>'
            )
            continue
        if fret == 0:
            lines.append(
                f'<circle cx="{x}" cy="{marker_row_y}" r="4.5" fill="none" stroke="black" stroke-width="1.3"/>'
            )
            continue
        rel_fret = fret if voicing.open_position else fret - voicing.base_fret + 1
        y = grid_top + (rel_fret - 1) * _FRET_H + _FRET_H / 2
        lines.append(f'<circle cx="{x}" cy="{y}" r="7" fill="black"/>')

    lines.append("</svg>")
    return "\n".join(lines)


def diagram_svg_for_chord(chord: Chord, symbol: str, roman_numeral: str | None) -> str | None:
    voicing = find_voicing(chord)
    if voicing is None:
        return None
    return render_svg(voicing, symbol, roman_numeral)
