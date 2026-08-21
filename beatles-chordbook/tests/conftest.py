from __future__ import annotations

from pathlib import Path

import pytest

from beatles_chordbook.analysis.harmony_detectors import build_harmonic_analysis
from beatles_chordbook.models.song import Song
from beatles_chordbook.normalization.jams_normalizer import normalize_jams
from beatles_chordbook.sources.registry import SongSourceEntry

FIXTURES_DIR = Path(__file__).parent / "fixtures"

MINI_ENTRY = SongSourceEntry(
    title="Mini Test Song",
    album="Test Album",
    writer="Test Writer",
    jams_relative_path="mini_song.jams",
    cache_filename="mini_song.jams",
)

SOMETHING_ENTRY = SongSourceEntry(
    title="Something",
    album="Abbey Road",
    writer="George Harrison",
    jams_relative_path="11_-_Abbey_Road/02_-_Something.jams",
    cache_filename="something.jams",
)


@pytest.fixture
def mini_song() -> Song:
    song = normalize_jams(FIXTURES_DIR / "mini_song.jams", MINI_ENTRY, "https://example.invalid/mini_song.jams")
    build_harmonic_analysis(song)
    return song


@pytest.fixture
def something_song() -> Song:
    song = normalize_jams(FIXTURES_DIR / "something.jams", SOMETHING_ENTRY, "https://example.invalid/something.jams")
    build_harmonic_analysis(song)
    return song
