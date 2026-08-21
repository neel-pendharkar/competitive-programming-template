"""Normalize a raw Isophonics/JAMS annotation file into the canonical
:class:`~beatles_chordbook.models.song.Song` model, and serialize that to
``data/normalized/<song>.json``.

Every chord in the result comes directly from the ``chord`` namespace of
the source file -- nothing is invented or hard-coded here.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from beatles_chordbook.models.chord_event import ChordEvent
from beatles_chordbook.models.key import Key, Mode
from beatles_chordbook.models.section import Section
from beatles_chordbook.models.song import Song, SourceRef
from beatles_chordbook.normalization.chord_parser import parse_chord
from beatles_chordbook.sources.registry import SongSourceEntry

RETRIEVAL_DATE = "2026-08-21"
SOURCE_LICENSE = "ISC-style permissive license (marl/jams-data), underlying annotations by C4DM/Isophonics"


def _annotation(raw: dict[str, Any], namespace: str) -> dict[str, Any]:
    for ann in raw["annotations"]:
        if ann["namespace"] == namespace:
            return ann
    raise KeyError(f"No annotation with namespace={namespace!r} in JAMS file")


def _parse_key_token(value: str) -> tuple[str, Mode]:
    """Isophonics key_mode values are plain Harte-style tokens: a bare tonic
    letter (e.g. "C") implies major, or "tonic:mode" (e.g. "A:minor")."""
    if ":" in value:
        tonic, mode_raw = value.split(":", 1)
        mode = Mode.MINOR if mode_raw.strip().lower().startswith("min") else Mode.MAJOR
    else:
        tonic, mode = value, Mode.MAJOR
    return tonic, mode


def _find_containing(intervals: list[tuple[float, float, Any]], t: float) -> Any | None:
    for start, end, value in intervals:
        if start <= t < end or (t == end and value is not None):
            return value
    # Fall back to the last interval that started before t (handles float edge rounding).
    candidates = [v for s, e, v in intervals if s <= t]
    return candidates[-1] if candidates else None


def normalize_jams(raw_path: Path, entry: SongSourceEntry, source_url: str) -> Song:
    raw = json.loads(raw_path.read_text())

    chord_ann = _annotation(raw, "chord")
    key_ann = _annotation(raw, "key_mode")
    try:
        segment_ann = _annotation(raw, "segment_open")
    except KeyError:
        segment_ann = _annotation(raw, "segment")

    duration = float(raw["file_metadata"].get("duration") or 0.0)

    # --- key / modulations -------------------------------------------------
    key_intervals: list[tuple[float, float, tuple[str, Mode]]] = []
    for item in key_ann["data"]:
        tonic, mode = _parse_key_token(str(item["value"]))
        start = float(item["time"])
        end = start + float(item["duration"])
        key_intervals.append((start, end, (tonic, mode)))
    key_intervals.sort(key=lambda x: x[0])

    if not key_intervals:
        raise ValueError("Source provided no key_mode annotation; cannot determine key.")

    # Principal key = the tonic/mode covering the most total duration.
    coverage: dict[tuple[str, Mode], float] = {}
    for start, end, tm in key_intervals:
        coverage[tm] = coverage.get(tm, 0.0) + (end - start)
    principal_tm = max(coverage, key=lambda k: coverage[k])
    principal_key = Key(
        tonic=principal_tm[0],
        mode=principal_tm[1],
        source=f"isophonics key_mode annotation ({source_url})",
        confidence=1.0,
    )

    secondary_keys: list[Key] = []
    for start, end, tm in key_intervals:
        if tm == principal_tm:
            continue
        secondary_keys.append(
            Key(
                tonic=tm[0],
                mode=tm[1],
                source=f"isophonics key_mode annotation ({source_url})",
                confidence=1.0,
                start=start,
                end=end,
                label="modulation (source-annotated)",
            )
        )

    # --- sections ------------------------------------------------------------
    sections: list[Section] = []
    for item in segment_ann["data"]:
        start = float(item["time"])
        end = start + float(item["duration"])
        sections.append(Section(name=str(item["value"]), start=start, end=end))

    segment_intervals = [(s.start, s.end, s.name) for s in sections]

    # --- chord events ----------------------------------------------------------
    chord_events: list[ChordEvent] = []
    for idx, item in enumerate(chord_ann["data"]):
        start = float(item["time"])
        end = start + float(item["duration"])
        chord = parse_chord(str(item["value"]))
        section_name = _find_containing(segment_intervals, start)
        key_tonic, key_mode = _find_containing(key_intervals, start) or principal_tm
        chord_events.append(
            ChordEvent(
                index=idx,
                start=start,
                end=end,
                chord=chord,
                section=section_name,
                key_tonic=key_tonic,
                key_mode=key_mode.value,
            )
        )

    source_ref = SourceRef(
        dataset="isophonics-beatles-jams",
        file=str(raw_path),
        retrieved=RETRIEVAL_DATE,
        license=SOURCE_LICENSE,
        url=source_url,
    )

    return Song(
        title=entry.title,
        artist=entry.artist,
        album=entry.album,
        writer=entry.writer,
        duration=duration,
        key=principal_key,
        secondary_keys=secondary_keys,
        sections=sections,
        chord_events=chord_events,
        sources=[source_ref],
    )


def song_to_dict(song: Song) -> dict[str, Any]:
    def key_dict(k: Key) -> dict[str, Any]:
        return {
            "tonic": k.tonic,
            "mode": k.mode.value,
            "source": k.source,
            "confidence": k.confidence,
            "start": k.start,
            "end": k.end,
            "label": k.label,
        }

    return {
        "title": song.title,
        "artist": song.artist,
        "album": song.album,
        "writer": song.writer,
        "duration": song.duration,
        "key": f"{song.key.tonic} {song.key.mode.value}",
        "key_detail": key_dict(song.key),
        "secondary_keys": [key_dict(k) for k in song.secondary_keys],
        "sections": [
            {"name": s.name, "start": s.start, "end": s.end} for s in song.sections
        ],
        "chord_events": [
            {
                "index": e.index,
                "start": e.start,
                "end": e.end,
                "section": e.section,
                "key_tonic": e.key_tonic,
                "key_mode": e.key_mode,
                "chord": {
                    "root": e.chord.root,
                    "quality": e.chord.quality.value,
                    "bass": e.chord.bass,
                    "extensions": list(e.chord.extensions),
                    "original_symbol": e.chord.original_symbol,
                    "display_symbol": e.chord.display_symbol(),
                },
                "roman_numeral": e.roman_numeral,
                "roman_numeral_confidence": e.roman_numeral_confidence,
                "function": e.function.value if e.function else None,
                "source_field": e.source_field,
            }
            for e in song.chord_events
        ],
        "sources": [
            {
                "dataset": s.dataset,
                "file": s.file,
                "retrieved": s.retrieved,
                "license": s.license,
                "url": s.url,
            }
            for s in song.sources
        ],
    }


def write_normalized(song: Song, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(song_to_dict(song), indent=2))
