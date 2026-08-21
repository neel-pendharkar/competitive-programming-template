"""Source adapter for the Isophonics Beatles reference annotations,
retrieved via their JAMS re-encoding published in the public GitHub
repository ``marl/jams-data`` (permissive ISC-style license; see
SOURCES.md for full provenance).

No paywall, authentication, CAPTCHA, or robots.txt is involved: this is a
plain HTTPS GET of a public file on raw.githubusercontent.com.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import requests

from beatles_chordbook.config import DATA_RAW
from beatles_chordbook.sources.base import SongSource
from beatles_chordbook.sources.registry import lookup

_BASE_URL = "https://raw.githubusercontent.com/marl/jams-data/master/datasets/Isophonics/The%20Beatles/"


class IsophonicsJamsSource(SongSource):
    name = "isophonics-beatles-jams"

    def __init__(self, cache_dir: Path = DATA_RAW, timeout: float = 30.0) -> None:
        self.cache_dir = cache_dir
        self.timeout = timeout

    def raw_cache_path(self, song_title: str) -> Path:
        entry = lookup(song_title)
        return self.cache_dir / entry.cache_filename

    def source_url(self, song_title: str) -> str:
        entry = lookup(song_title)
        return _BASE_URL + quote(entry.jams_relative_path)

    def fetch(self, song_title: str, *, allow_download: bool = True) -> Path:
        cache_path = self.raw_cache_path(song_title)
        if cache_path.exists():
            return cache_path

        if not allow_download:
            raise FileNotFoundError(
                f"No cached raw data at {cache_path} and downloads are disabled "
                f"(--no-download). Run without --no-download at least once."
            )

        url = self.source_url(song_title)
        response = requests.get(url, timeout=self.timeout)
        response.raise_for_status()
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(response.content)
        return cache_path
