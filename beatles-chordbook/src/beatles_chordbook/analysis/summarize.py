"""Collapse repeated harmonic-device occurrences (e.g. the same V/IV chord
appearing in every verse) into one representative entry + a count, for
display purposes. The full per-occurrence data stays on the Song/analysis
objects; this is purely a presentation-layer grouping."""

from __future__ import annotations

from dataclasses import dataclass

from beatles_chordbook.models.harmonic import DeviceType, HarmonicDevice
from beatles_chordbook.models.song import Song


@dataclass
class DeviceGroup:
    device_type: DeviceType
    example: HarmonicDevice
    count: int
    chord_symbols: list[str]


def _group_key(device: HarmonicDevice) -> tuple:
    if device.device_type in (DeviceType.CHROMATIC_BASS, DeviceType.MODULATION):
        return (device.device_type, device.description)
    return (device.device_type, device.roman_numeral)


def group_devices(song: Song, devices: list[HarmonicDevice]) -> list[DeviceGroup]:
    by_key: dict[tuple, list[HarmonicDevice]] = {}
    for d in devices:
        by_key.setdefault(_group_key(d), []).append(d)

    events_by_index = {e.index: e for e in song.chord_events}
    groups: list[DeviceGroup] = []
    for members in by_key.values():
        best = max(members, key=lambda d: d.confidence)
        symbols: list[str] = []
        for d in members:
            for idx in d.chord_event_indices:
                event = events_by_index.get(idx)
                if event and event.chord.display_symbol() not in symbols:
                    symbols.append(event.chord.display_symbol())
        groups.append(DeviceGroup(device_type=best.device_type, example=best, count=len(members), chord_symbols=symbols))

    order = {t: i for i, t in enumerate(DeviceType)}
    groups.sort(key=lambda g: (order[g.device_type], -g.example.confidence))
    return groups
