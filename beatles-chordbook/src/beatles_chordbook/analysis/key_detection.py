"""Key/modulation extraction.

For this pipeline the key is not statistically guessed: it comes from the
source's own ``key_mode`` annotation (see ``jams_normalizer``). This
module's job is just to expose that data in the shape the analysis engine
wants, and to note (for the "modulation" harmonic device) where secondary
keys occur.
"""

from __future__ import annotations

from beatles_chordbook.models.key import Key
from beatles_chordbook.models.song import Song


def key_for_time(song: Song, t: float) -> Key:
    """The active key at time ``t``, from source-annotated modulations,
    falling back to the song's principal key."""
    for key in song.secondary_keys:
        if key.start is not None and key.end is not None and key.start <= t < key.end:
            return key
    return song.key


def all_keys(song: Song) -> list[Key]:
    return [song.key, *song.secondary_keys]
