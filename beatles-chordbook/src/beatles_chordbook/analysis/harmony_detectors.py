"""Detect harmonic devices across a song's chord-event sequence.

This module runs the roman-numeral engine over every chord event (using
the source-annotated key active at that moment), then looks for patterns
across *neighboring* events that a single-chord analysis can't see:
secondary-dominant resolutions, chromatic bass lines, cadences, and
modulations. Every finding carries a confidence score; nothing here is
asserted as fact when the source data is genuinely ambiguous.
"""

from __future__ import annotations

from beatles_chordbook.analysis.key_detection import key_for_time
from beatles_chordbook.analysis.roman_numerals import analyze_chord
from beatles_chordbook.models.chord import ChordQuality
from beatles_chordbook.models.chord_event import ChordFunction
from beatles_chordbook.models.harmonic import DeviceType, HarmonicAnalysis, HarmonicDevice
from beatles_chordbook.models.key import Key
from beatles_chordbook.models.song import Song
from beatles_chordbook.normalization.pitch import pitch_class


def _bass_note(event) -> str | None:  # noqa: ANN001 - ChordEvent, avoid import cycle in signature
    if event.chord.is_no_chord:
        return None
    return event.chord.bass or event.chord.root


def annotate_roman_numerals(song: Song) -> None:
    """Fill in ``roman_numeral``, ``roman_numeral_confidence`` and
    ``function`` on every chord event, in place."""
    for event in song.chord_events:
        active_key = key_for_time(song, event.start)
        result = analyze_chord(event.chord, active_key)
        event.roman_numeral = result.numeral
        event.roman_numeral_confidence = result.confidence
        event.function = result.function


def _detect_secondary_dominants(song: Song) -> list[HarmonicDevice]:
    devices: list[HarmonicDevice] = []
    events = song.chords_only()
    for i, event in enumerate(events):
        if not event.roman_numeral or not event.roman_numeral.startswith("V/"):
            continue
        target_label = event.roman_numeral.split("/", 1)[1]
        confidence = event.roman_numeral_confidence
        note = f"secondary dominant tonicizing {target_label} (next chord does not confirm the resolution)"
        if i + 1 < len(events):
            nxt = events[i + 1]
            active_key = key_for_time(song, event.start)
            expected_target_semitone = (pitch_class(event.chord.root) - 7) % 12
            next_semitone = (pitch_class(nxt.chord.root) - pitch_class(active_key.tonic)) % 12
            if next_semitone == expected_target_semitone:
                confidence = min(0.95, confidence + 0.3)
                note = f"secondary dominant resolving to {target_label} ({nxt.chord.display_symbol()})"
        devices.append(
            HarmonicDevice(
                device_type=DeviceType.SECONDARY_DOMINANT,
                description=f"{event.chord.display_symbol()} functions as {event.roman_numeral}, {note}",
                chord_event_indices=(event.index,),
                confidence=confidence,
                roman_numeral=event.roman_numeral,
            )
        )
        event.roman_numeral_confidence = confidence
    return devices


def _detect_borrowed_chords(song: Song) -> list[HarmonicDevice]:
    devices: list[HarmonicDevice] = []
    for event in song.chords_only():
        if event.roman_numeral_confidence >= 0.95:
            continue
        numeral = event.roman_numeral or ""
        if numeral.startswith("V/"):
            continue
        if any(numeral.startswith(deg) for deg in ("bII", "bIII", "bVI", "bVII")) or numeral.startswith("iv"):
            devices.append(
                HarmonicDevice(
                    device_type=DeviceType.BORROWED_CHORD,
                    description=(
                        f"{event.chord.display_symbol()} ({numeral}) reads as modal mixture: "
                        f"a chord borrowed from the parallel minor/mixolydian mode of the local key"
                    ),
                    chord_event_indices=(event.index,),
                    confidence=event.roman_numeral_confidence,
                    roman_numeral=numeral,
                )
            )
    return devices


def _detect_diminished(song: Song) -> list[HarmonicDevice]:
    devices: list[HarmonicDevice] = []
    events = song.chords_only()
    for i, event in enumerate(events):
        if not event.chord.quality.is_minor_family or event.chord.quality not in (
            ChordQuality.DIMINISHED,
            ChordQuality.DIMINISHED_SEVENTH,
            ChordQuality.HALF_DIMINISHED,
        ):
            continue
        prev_event = events[i - 1] if i > 0 else None
        next_event = events[i + 1] if i + 1 < len(events) else None
        device_type = DeviceType.DIMINISHED_PASSING
        confidence = 0.55
        note = "diminished chord"
        active_key = key_for_time(song, event.start)
        root_semitone = (pitch_class(event.chord.root) - pitch_class(active_key.tonic)) % 12
        if root_semitone == 11:
            device_type = DeviceType.DIMINISHED_LEADING_TONE
            confidence = 0.75
            note = "leading-tone diminished chord (resolves toward the tonic)"
        elif (
            prev_event
            and next_event
            and not prev_event.chord.is_no_chord
            and not next_event.chord.is_no_chord
            and pitch_class(prev_event.chord.root) == pitch_class(next_event.chord.root)
        ):
            device_type = DeviceType.DIMINISHED_COMMON_TONE
            confidence = 0.7
            note = "common-tone diminished chord, decorating a static harmony"
        elif (
            prev_event
            and next_event
            and not prev_event.chord.is_no_chord
            and not next_event.chord.is_no_chord
        ):
            prev_pc, next_pc, root_pc = (
                pitch_class(prev_event.chord.root),
                pitch_class(next_event.chord.root),
                pitch_class(event.chord.root),
            )
            if min((root_pc - prev_pc) % 12, (prev_pc - root_pc) % 12) == 1 and min(
                (root_pc - next_pc) % 12, (next_pc - root_pc) % 12
            ) == 1:
                confidence = 0.75
                note = "passing diminished chord, connecting two chords a step apart"
        devices.append(
            HarmonicDevice(
                device_type=device_type,
                description=f"{event.chord.display_symbol()} ({event.roman_numeral}) — {note}",
                chord_event_indices=(event.index,),
                confidence=confidence,
                roman_numeral=event.roman_numeral,
            )
        )
    return devices


def _detect_chromatic(song: Song) -> list[HarmonicDevice]:
    devices: list[HarmonicDevice] = []
    for event in song.chords_only():
        if event.roman_numeral_confidence < 0.7 and not (event.roman_numeral or "").startswith("V/"):
            numeral = event.roman_numeral or ""
            if not any(numeral.startswith(deg) for deg in ("bII", "bIII", "bVI", "bVII", "iv")):
                devices.append(
                    HarmonicDevice(
                        device_type=DeviceType.CHROMATIC_ROOT,
                        description=(
                            f"{event.chord.display_symbol()} ({numeral}) has a root outside the diatonic "
                            f"collection of the local key and doesn't fit a common secondary-dominant or "
                            f"modal-mixture pattern"
                        ),
                        chord_event_indices=(event.index,),
                        confidence=event.roman_numeral_confidence,
                        roman_numeral=numeral,
                    )
                )
    return devices


def _detect_chromatic_bass(song: Song) -> list[HarmonicDevice]:
    devices: list[HarmonicDevice] = []
    events = song.chords_only()
    run: list[int] = []
    direction = 0

    def flush(run_indices: list[int]) -> None:
        if len(run_indices) >= 3:
            chords = [events[i] for i in run_indices]
            symbols = " → ".join(c.chord.display_symbol() for c in chords)
            devices.append(
                HarmonicDevice(
                    device_type=DeviceType.CHROMATIC_BASS,
                    description=f"chromatic bass line: {symbols}",
                    chord_event_indices=tuple(events[i].index for i in run_indices),
                    confidence=0.95,
                )
            )

    for i in range(1, len(events)):
        prev_bass = _bass_note(events[i - 1])
        cur_bass = _bass_note(events[i])
        if prev_bass is None or cur_bass is None:
            flush(run)
            run = []
            direction = 0
            continue
        prev_pc, cur_pc = pitch_class(prev_bass), pitch_class(cur_bass)
        up = (cur_pc - prev_pc) % 12
        down = (prev_pc - cur_pc) % 12
        step_dir = 1 if up == 1 else (-1 if down == 1 else 0)
        if step_dir == 0:
            flush(run)
            run = [i]
            direction = 0
            continue
        if not run:
            run = [i - 1, i]
            direction = step_dir
        elif step_dir == direction:
            run.append(i)
        else:
            flush(run)
            run = [i - 1, i]
            direction = step_dir
    flush(run)
    return devices


_CADENCE_RULES: list[tuple[str, str, DeviceType, float]] = [
    ("V", "I", DeviceType.CADENCE_AUTHENTIC, 0.85),
    ("V7", "I", DeviceType.CADENCE_AUTHENTIC, 0.9),
    ("IV", "I", DeviceType.CADENCE_PLAGAL, 0.8),
    ("V", "vi", DeviceType.CADENCE_DECEPTIVE, 0.75),
    ("V7", "vi", DeviceType.CADENCE_DECEPTIVE, 0.75),
]


def _strip_extensions(numeral: str) -> str:
    for suffix in ("sus4", "sus2", "9", "7", "6", "°", "ø", "+"):
        if numeral.endswith(suffix) and numeral != suffix:
            return numeral[: -len(suffix)]
    return numeral


def _detect_cadences(song: Song) -> list[HarmonicDevice]:
    devices: list[HarmonicDevice] = []
    events = song.chords_only()
    for i in range(len(events) - 1):
        cur, nxt = events[i], events[i + 1]
        cur_num, next_num = cur.roman_numeral or "", nxt.roman_numeral or ""
        matched = False
        for cur_pat, next_pat, device_type, confidence in _CADENCE_RULES:
            if cur_num == cur_pat and next_num == next_pat:
                devices.append(
                    HarmonicDevice(
                        device_type=device_type,
                        description=(
                            f"{cur.chord.display_symbol()} → {nxt.chord.display_symbol()} "
                            f"({cur_num} → {next_num})"
                        ),
                        chord_event_indices=(cur.index, nxt.index),
                        confidence=confidence,
                        roman_numeral=f"{cur_num}-{next_num}",
                    )
                )
                matched = True
                break
        if matched:
            continue
        # Half cadence: a phrase-ending dominant with no immediate resolution shown
        # (last chord of a section is V/V7 and the section changes).
        if cur.section != nxt.section and _strip_extensions(cur_num) == "V":
            devices.append(
                HarmonicDevice(
                    device_type=DeviceType.CADENCE_HALF,
                    description=f"section '{cur.section}' ends on {cur.chord.display_symbol()} ({cur_num})",
                    chord_event_indices=(cur.index,),
                    confidence=0.6,
                    roman_numeral=cur_num,
                )
            )
    return devices


def _detect_modulations(song: Song) -> list[HarmonicDevice]:
    devices: list[HarmonicDevice] = []
    for key in song.secondary_keys:
        devices.append(
            HarmonicDevice(
                device_type=DeviceType.MODULATION,
                description=(
                    f"modulation from {song.key} to {key} "
                    f"(source-annotated key change, {key.start:.1f}s–{key.end:.1f}s)"
                    if key.start is not None and key.end is not None
                    else f"modulation from {song.key} to {key}"
                ),
                chord_event_indices=(),
                confidence=key.confidence,
            )
        )
    return devices


def build_harmonic_analysis(song: Song) -> HarmonicAnalysis:
    annotate_roman_numerals(song)

    devices: list[HarmonicDevice] = []
    devices += _detect_modulations(song)
    devices += _detect_secondary_dominants(song)
    devices += _detect_borrowed_chords(song)
    devices += _detect_diminished(song)
    devices += _detect_chromatic(song)
    devices += _detect_chromatic_bass(song)
    devices += _detect_cadences(song)

    flagged_indices: set[int] = set()
    for d in devices:
        flagged_indices.update(d.chord_event_indices)
    for e in song.chords_only():
        if e.roman_numeral_confidence < 0.95 or e.chord.quality in (
            ChordQuality.AUGMENTED,
            ChordQuality.DIMINISHED,
            ChordQuality.DIMINISHED_SEVENTH,
            ChordQuality.HALF_DIMINISHED,
        ):
            flagged_indices.add(e.index)

    summary = f"Principal key: {song.key}."
    if song.secondary_keys:
        summary += " " + "; ".join(f"modulates to {k} ({k.label})" for k in song.secondary_keys)

    analysis = HarmonicAnalysis(
        primary_key_summary=summary,
        devices=devices,
        unusual_chord_indices=tuple(sorted(flagged_indices)),
    )
    song.analysis = analysis
    return analysis
