"""Assemble a single structured content object that both the Markdown and
HTML/PDF generators render from, so the two outputs never drift apart."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from beatles_chordbook.analysis.diagrams import diagram_svg_for_chord
from beatles_chordbook.config import PROJECT_ROOT
from beatles_chordbook.analysis.prose import AnalysisProse, generate_prose
from beatles_chordbook.analysis.steal import StealTechnique, generate_steal_section
from beatles_chordbook.analysis.summarize import DeviceGroup, group_devices
from beatles_chordbook.models.chord_event import ChordEvent
from beatles_chordbook.models.song import Song

# The handful of chords worth a diagram: important structural chords plus
# the harmonically unusual ones. Curated by roman-numeral role, not by
# picking every occurrence (many chords in the song are the same triad in
# a different inversion).
_DIAGRAM_ROMAN_PRIORITY = [
    "I",
    "IV",
    "V",
    "vi",
    "iii",
    "bIII",
    "bVI+",
    "bVII",
    "V/IV",
    "V/V",
    "Vsus4",
]


@dataclass
class ProgressionRow:
    start: float
    symbol: str
    original_symbol: str
    roman_numeral: str
    confidence: float
    function: str
    section: str


@dataclass
class SectionBlock:
    name: str
    start: float
    end: float
    rows: list[ProgressionRow] = field(default_factory=list)


@dataclass
class DiagramEntry:
    symbol: str
    roman_numeral: str
    svg: str


@dataclass
class ChordbookContent:
    title: str
    artist: str
    album: str | None
    writer: str | None
    key_summary: str
    duration: float
    sections: list[SectionBlock]
    devices: list[DeviceGroup]
    unusual: list[ProgressionRow]
    diagrams: list[DiagramEntry]
    prose: AnalysisProse
    steal: list[StealTechnique]
    sources_note: str


def format_time(t: float) -> str:
    m, s = divmod(int(round(t)), 60)
    return f"{m}:{s:02d}"


def _row(e: ChordEvent) -> ProgressionRow:
    return ProgressionRow(
        start=e.start,
        symbol=e.chord.display_symbol(),
        original_symbol=e.chord.original_symbol,
        roman_numeral=e.roman_numeral or "",
        confidence=e.roman_numeral_confidence,
        function=e.function.value if e.function else "",
        section=e.section or "",
    )


def build_content(song: Song) -> ChordbookContent:
    analysis = song.analysis
    assert analysis is not None, "run build_harmonic_analysis(song) first"

    sections: list[SectionBlock] = []
    by_name: dict[tuple[str, float], SectionBlock] = {}
    for sec in song.sections:
        if sec.name == "silence":
            continue
        block = SectionBlock(name=sec.name, start=sec.start, end=sec.end)
        by_name[(sec.name, sec.start)] = block
        sections.append(block)

    for e in song.chords_only():
        target = None
        for block in sections:
            if block.start <= e.start < block.end:
                target = block
                break
        if target is not None:
            target.rows.append(_row(e))

    device_groups = group_devices(song, analysis.devices)

    unusual_rows = [_row(e) for e in song.chord_events if e.index in analysis.unusual_chord_indices]

    events_by_roman: dict[str, ChordEvent] = {}
    for e in song.chords_only():
        if e.roman_numeral and e.roman_numeral not in events_by_roman:
            events_by_roman[e.roman_numeral] = e

    diagrams: list[DiagramEntry] = []
    seen_roots: set[str] = set()
    for roman in _DIAGRAM_ROMAN_PRIORITY:
        e = events_by_roman.get(roman)
        if e is None:
            continue
        key = f"{e.chord.root}:{e.chord.quality.value}"
        if key in seen_roots:
            continue
        # Diagrams show a root-position voicing (find_voicing ignores the
        # slash bass), so label them without the "/bass" suffix to avoid
        # implying the diagram depicts that specific inversion.
        root_position_symbol = e.chord.display_symbol().split("/")[0]
        svg = diagram_svg_for_chord(e.chord, root_position_symbol, e.roman_numeral)
        if svg:
            diagrams.append(DiagramEntry(symbol=root_position_symbol, roman_numeral=e.roman_numeral or "", svg=svg))
            seen_roots.add(key)

    prose = generate_prose(song)
    steal = generate_steal_section(song)

    key_summary = f"{song.key}"
    if song.secondary_keys:
        key_summary += " (bridge modulates to " + ", ".join(str(k) for k in song.secondary_keys) + ")"

    src = song.sources[0] if song.sources else None
    if src:
        try:
            display_path = Path(src.file).relative_to(PROJECT_ROOT)
        except ValueError:
            display_path = Path(src.file)
        sources_note = (
            f"Chord, key, and section data retrieved from the {src.dataset} dataset "
            f"(originally Isophonics/C4DM annotations, redistributed by MARL under a permissive license), "
            f"file `{display_path}`, retrieved {src.retrieved}. See SOURCES.md for full provenance."
        )
    else:
        sources_note = "See SOURCES.md for provenance."

    return ChordbookContent(
        title=song.title,
        artist=song.artist,
        album=song.album,
        writer=song.writer,
        key_summary=key_summary,
        duration=song.duration,
        sections=sections,
        devices=device_groups,
        unusual=unusual_rows,
        diagrams=diagrams,
        prose=prose,
        steal=steal,
        sources_note=sources_note,
    )
