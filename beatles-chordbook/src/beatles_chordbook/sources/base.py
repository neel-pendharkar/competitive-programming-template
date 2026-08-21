"""Abstract interface for a song data source.

Any future source adapter (a different dataset, a different song) plugs
in here without touching the analysis or generation engines: the rest of
the pipeline only depends on the normalized :class:`~beatles_chordbook.models.song.Song`
model, never on a specific source's raw format.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class SongSource(ABC):
    """A source adapter: knows how to fetch+cache raw data for one song and
    hand back the local path to it."""

    name: str

    @abstractmethod
    def raw_cache_path(self, song_title: str) -> Path:
        """Where the raw data for this song is/would be cached on disk."""

    @abstractmethod
    def fetch(self, song_title: str, *, allow_download: bool = True) -> Path:
        """Ensure the raw data for ``song_title`` is available locally and
        return its path. If ``allow_download`` is False, only cached data
        may be used (raises if not cached)."""
