from __future__ import annotations

from beatles_chordbook.models.harmonic import DeviceType
from beatles_chordbook.models.song import Song


def test_a7_resolving_to_dm_detected_as_v_of_ii(mini_song: Song) -> None:
    analysis = mini_song.analysis
    assert analysis is not None
    sec_dom = analysis.devices_of_type(DeviceType.SECONDARY_DOMINANT)
    assert sec_dom, "expected at least one secondary dominant device"

    a7_events = [e for e in mini_song.chords_only() if e.chord.display_symbol() == "A7"]
    assert a7_events, "fixture should contain an A7 chord"
    a7 = a7_events[0]

    assert a7.roman_numeral == "V/ii"
    # A7 -> Dm in the fixture is a textbook resolution, so confidence should
    # be boosted above the base "unconfirmed" guess.
    assert a7.roman_numeral_confidence >= 0.8

    matching = [d for d in sec_dom if a7.index in d.chord_event_indices]
    assert matching
    assert "V/ii" in matching[0].description


def test_something_verse_has_v_of_iv_and_v_of_v(something_song: Song) -> None:
    numerals = {e.roman_numeral for e in something_song.chords_only()}
    assert "V/IV" in numerals  # C7 in the verse
    assert "V/V" in numerals  # D / D7 in the verse
