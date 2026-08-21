from __future__ import annotations

from beatles_chordbook.models.key import Mode
from beatles_chordbook.models.song import Song


def test_mini_song_progression_matches_fixture_exactly(mini_song: Song) -> None:
    symbols = [e.chord.original_symbol for e in mini_song.chord_events]
    assert symbols == ["C", "F", "G:7", "C", "A:7", "D:min", "Ab", "G", "B:dim", "C"]

    first = mini_song.chord_events[0]
    assert first.start == 0.0
    assert first.end == 2.0
    assert first.section == "verse"

    assert mini_song.key.tonic == "C"
    assert mini_song.key.mode is Mode.MAJOR
    assert mini_song.duration == 20.0


def test_something_progression_has_no_hallucinated_chords(something_song: Song) -> None:
    """Every chord symbol in the analyzed song must come from the raw JAMS
    chord annotation -- nothing invented."""
    import json
    from pathlib import Path

    raw = json.loads((Path(__file__).parent / "fixtures" / "something.jams").read_text())
    chord_ann = next(a for a in raw["annotations"] if a["namespace"] == "chord")
    raw_symbols = [item["value"] for item in chord_ann["data"]]

    assert len(something_song.chord_events) == len(raw_symbols)
    for event, raw_symbol in zip(something_song.chord_events, raw_symbols, strict=True):
        assert event.chord.original_symbol == raw_symbol


def test_something_key_and_modulation_come_from_source(something_song: Song) -> None:
    assert something_song.key.tonic == "C"
    assert something_song.key.mode is Mode.MAJOR
    assert len(something_song.secondary_keys) == 1
    bridge_key = something_song.secondary_keys[0]
    assert bridge_key.tonic == "A"
    assert bridge_key.mode is Mode.MAJOR
    assert bridge_key.start is not None and bridge_key.end is not None
    assert bridge_key.start < bridge_key.end


def test_something_sections_are_non_empty(something_song: Song) -> None:
    section_names = {s.name for s in something_song.sections}
    assert "verse" in section_names
    assert "bridge" in section_names
    assert "outro" in section_names
