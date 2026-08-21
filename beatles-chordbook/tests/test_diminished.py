from __future__ import annotations

from beatles_chordbook.models.harmonic import DeviceType
from beatles_chordbook.models.song import Song


def test_leading_tone_diminished_detected(mini_song: Song) -> None:
    analysis = mini_song.analysis
    assert analysis is not None
    dim_devices = analysis.devices_of_type(
        DeviceType.DIMINISHED_LEADING_TONE,
        DeviceType.DIMINISHED_PASSING,
        DeviceType.DIMINISHED_COMMON_TONE,
    )
    assert dim_devices, "expected the B dim chord to be detected"

    bdim_events = [e for e in mini_song.chords_only() if e.chord.display_symbol() == "Bdim"]
    assert bdim_events
    bdim = bdim_events[0]
    # B is the leading tone of C major (semitone 11 from tonic).
    assert bdim.roman_numeral is not None and bdim.roman_numeral.startswith("vii")

    matching = [d for d in dim_devices if bdim.index in d.chord_event_indices]
    assert matching
    assert matching[0].device_type is DeviceType.DIMINISHED_LEADING_TONE


def test_something_has_no_diminished_chords_and_says_so(something_song: Song) -> None:
    # "Something"'s source chord data contains no diminished-family chords;
    # the detector must not invent any.
    analysis = something_song.analysis
    assert analysis is not None
    dim_devices = analysis.devices_of_type(
        DeviceType.DIMINISHED_LEADING_TONE,
        DeviceType.DIMINISHED_PASSING,
        DeviceType.DIMINISHED_COMMON_TONE,
    )
    assert dim_devices == []
