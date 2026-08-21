"""Registry mapping a song title to where its source data lives.

This is the single place that needs a new entry to extend the pipeline to
another Beatles song later (``python -m beatles_chordbook song "Michelle"``
etc.) -- the source adapter, normalizer, analysis engine, and generators
are all song-agnostic and read this registry rather than hard-coding
"Something" anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SongSourceEntry:
    title: str
    album: str
    writer: str
    # Path segment within the marl/jams-data "Isophonics/The Beatles" tree,
    # e.g. "11_-_Abbey_Road/02_-_Something.jams".
    jams_relative_path: str
    cache_filename: str
    artist: str = "The Beatles"


REGISTRY: dict[str, SongSourceEntry] = {
    "something": SongSourceEntry(
        title="Something",
        album="Abbey Road",
        writer="George Harrison",
        jams_relative_path="11_-_Abbey_Road/02_-_Something.jams",
        cache_filename="something.jams",
    ),
    # Future songs get added here, e.g.:
    # "in my life": SongSourceEntry(
    #     title="In My Life", album="Rubber Soul", writer="Lennon-McCartney",
    #     jams_relative_path="07_-_Rubber_Soul/10_-_In_My_Life.jams",
    #     cache_filename="in_my_life.jams",
    # ),
}


def lookup(song_title: str) -> SongSourceEntry:
    key = song_title.strip().lower()
    try:
        return REGISTRY[key]
    except KeyError as exc:
        available = ", ".join(sorted(e.title for e in REGISTRY.values()))
        raise KeyError(
            f"No source registered for song {song_title!r}. Available: {available}"
        ) from exc
