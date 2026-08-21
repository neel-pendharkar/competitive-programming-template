from __future__ import annotations

from beatles_chordbook.models.harmonic import DeviceType
from beatles_chordbook.models.song import Song


def test_flat_six_major_chord_detected_as_borrowed(mini_song: Song) -> None:
    analysis = mini_song.analysis
    assert analysis is not None
    borrowed = analysis.devices_of_type(DeviceType.BORROWED_CHORD)
    assert borrowed, "expected at least one borrowed-chord device"

    ab_events = [e for e in mini_song.chords_only() if e.chord.display_symbol() == "Ab"]
    assert ab_events
    ab = ab_events[0]
    assert ab.roman_numeral == "bVI"
    assert ab.index in {idx for d in borrowed for idx in d.chord_event_indices}


def test_something_bridge_has_flat_seven_borrowed_chord(something_song: Song) -> None:
    analysis = something_song.analysis
    assert analysis is not None
    borrowed = analysis.devices_of_type(DeviceType.BORROWED_CHORD)
    numerals = {d.roman_numeral for d in borrowed}
    assert "bVII" in numerals  # the G chord in the A-major bridge
    assert "bIII" in numerals  # the Eb chord in the C-major verse
