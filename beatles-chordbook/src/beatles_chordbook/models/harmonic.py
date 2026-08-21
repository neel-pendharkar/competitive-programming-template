"""Harmonic analysis / harmonic device models."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class DeviceType(str, Enum):
    SECONDARY_DOMINANT = "secondary_dominant"
    BORROWED_CHORD = "borrowed_chord"
    DIMINISHED_PASSING = "diminished_passing"
    DIMINISHED_LEADING_TONE = "diminished_leading_tone"
    DIMINISHED_COMMON_TONE = "diminished_common_tone"
    CHROMATIC_ROOT = "chromatic_root"
    CHROMATIC_BASS = "chromatic_bass"
    CADENCE_AUTHENTIC = "cadence_authentic"
    CADENCE_PLAGAL = "cadence_plagal"
    CADENCE_DECEPTIVE = "cadence_deceptive"
    CADENCE_HALF = "cadence_half"
    MODULATION = "modulation"
    TONICIZATION = "tonicization"


@dataclass
class HarmonicDevice:
    """A single detected harmonic device, anchored to one or more chord events."""

    device_type: DeviceType
    description: str
    chord_event_indices: tuple[int, ...]
    confidence: float
    roman_numeral: str | None = None

    def confidence_label(self) -> str:
        if self.confidence >= 0.95:
            return f"{self.description} — confidence {self.confidence:.2f}"
        return f"possible {self.description} — confidence {self.confidence:.2f}"


@dataclass
class HarmonicAnalysis:
    """The full structured harmonic analysis of a song, from which prose is generated."""

    primary_key_summary: str
    devices: list[HarmonicDevice] = field(default_factory=list)
    unusual_chord_indices: tuple[int, ...] = field(default_factory=tuple)

    def devices_of_type(self, *types: DeviceType) -> list[HarmonicDevice]:
        return [d for d in self.devices if d.device_type in types]
