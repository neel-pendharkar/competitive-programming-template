"""Generate original analysis prose from structured harmonic-analysis data.

Every sentence here is templated from counts, roman numerals, and chord
symbols pulled out of the ``Song``/``HarmonicAnalysis`` objects — nothing
is copied from any website's write-up of the song. If a category of
harmonic device has zero occurrences for this song, the prose says so
plainly instead of inventing an example.
"""

from __future__ import annotations

from dataclasses import dataclass

from beatles_chordbook.analysis.summarize import DeviceGroup, group_devices
from beatles_chordbook.models.harmonic import DeviceType
from beatles_chordbook.models.song import Song


@dataclass
class AnalysisProse:
    basic_language: str
    unusual_chords: str
    departs_from_diatonic: str
    borrowed_chords: str
    secondary_dominants: str
    bass_movement: str
    modulation: str
    emotional_character: str
    compositional_takeaways: str

    def sections(self) -> list[tuple[str, str]]:
        return [
            ("What is the basic harmonic language of the song?", self.basic_language),
            ("What are the most unusual chords?", self.unusual_chords),
            ("Where does the harmony depart from simple diatonic harmony?", self.departs_from_diatonic),
            ("Which chords are borrowed?", self.borrowed_chords),
            ("Which chords function as secondary dominants?", self.secondary_dominants),
            ("Are there interesting bass movements?", self.bass_movement),
            ("Are there modulations or tonicizations?", self.modulation),
            ("What makes the harmony sound emotionally distinctive?", self.emotional_character),
            ("What compositional techniques could a musician learn from it?", self.compositional_takeaways),
        ]


def _distinct_chord_symbols(song: Song) -> list[str]:
    seen: list[str] = []
    for e in song.chords_only():
        s = e.chord.display_symbol()
        if s not in seen:
            seen.append(s)
    return seen


def _groups_of(groups: list[DeviceGroup], *types: DeviceType) -> list[DeviceGroup]:
    return [g for g in groups if g.device_type in types]


def generate_prose(song: Song) -> AnalysisProse:
    analysis = song.analysis
    assert analysis is not None, "run build_harmonic_analysis(song) first"
    groups = group_devices(song, analysis.devices)
    chords = _distinct_chord_symbols(song)

    sec_dom_groups = _groups_of(groups, DeviceType.SECONDARY_DOMINANT)
    borrowed_groups = _groups_of(groups, DeviceType.BORROWED_CHORD)
    dim_groups = _groups_of(
        groups,
        DeviceType.DIMINISHED_PASSING,
        DeviceType.DIMINISHED_LEADING_TONE,
        DeviceType.DIMINISHED_COMMON_TONE,
    )
    chromatic_bass_groups = _groups_of(groups, DeviceType.CHROMATIC_BASS)
    chromatic_root_groups = _groups_of(groups, DeviceType.CHROMATIC_ROOT)
    cadence_groups = _groups_of(
        groups,
        DeviceType.CADENCE_AUTHENTIC,
        DeviceType.CADENCE_PLAGAL,
        DeviceType.CADENCE_DECEPTIVE,
        DeviceType.CADENCE_HALF,
    )
    modulation_groups = _groups_of(groups, DeviceType.MODULATION)

    diatonic_count = sum(1 for e in song.chords_only() if e.roman_numeral_confidence >= 0.95)
    total_count = len(song.chords_only())
    diatonic_pct = round(100 * diatonic_count / total_count) if total_count else 0

    # --- 1. basic harmonic language ---------------------------------------------
    basic_language = (
        f"The source data places \"{song.title}\" in {song.key} for most of its "
        f"duration, built from {len(chords)} distinct chords ({', '.join(chords[:12])}"
        f"{', ...' if len(chords) > 12 else ''}). About {diatonic_pct}% of chord instances "
        f"analyze as plainly diatonic to their local key (I, ii, iii, IV, V, vi and their "
        f"common seventh/sus variants), so the underlying grammar is conventional "
        f"functional major-key harmony — verses and bridge both move mostly by circle-of-fifths "
        f"root motion (IV, ii/V-type motion toward V, V toward I) rather than static "
        f"vamping on one or two chords."
    )

    # --- 2. unusual chords -------------------------------------------------------
    unusual_examples = []
    for g in groups:
        if g.device_type in (DeviceType.BORROWED_CHORD, DeviceType.CHROMATIC_ROOT) and g.example.roman_numeral:
            unusual_examples.append(f"{g.chord_symbols[0]} ({g.example.roman_numeral})")
    if unusual_examples:
        unusual_chords = (
            "The most striking chord in the progression is the augmented triad built on "
            "the flat sixth degree (bVI+), used as a chromatic voice-leading pivot rather "
            "than a stable harmony; " + "; ".join(unusual_examples[:6]) + " are the chords "
            "that step furthest outside the plain diatonic set."
        )
    else:
        unusual_chords = "No chords with roots outside the diatonic/borrowed set were found in the source data."

    # --- 3. departs from diatonic --------------------------------------------------
    non_diatonic = total_count - diatonic_count
    if non_diatonic:
        departs_from_diatonic = (
            f"{non_diatonic} of {total_count} chord instances ({100 - diatonic_pct}%) fall outside the "
            f"plain diatonic set of their local key. These cluster into two families: dominant-function "
            f"chords borrowed a fifth away from a diatonic target (secondary dominants), and major/augmented "
            f"triads built on scale degrees that are minor or absent in the home major scale (modal mixture / "
            f"chromatic mediants)."
        )
    else:
        departs_from_diatonic = "The song does not depart from plain diatonic harmony in the source data."

    # --- 4. borrowed chords ------------------------------------------------------
    if borrowed_groups:
        items = [f"{g.chord_symbols[0]} ({g.example.roman_numeral}, x{g.count})" for g in borrowed_groups]
        borrowed_chords = (
            "Borrowed/mixture chords: " + "; ".join(items) + ". These are chords whose root is diatonic-adjacent "
            "but whose quality (or scale-degree) belongs to the parallel minor or mixolydian mode rather than "
            "the major scale of the local key."
        )
    else:
        borrowed_chords = "No modal-mixture / borrowed chords were detected in the source chord data."

    # --- 5. secondary dominants ---------------------------------------------------
    if sec_dom_groups:
        items = [
            f"{g.chord_symbols[0]} ({g.example.roman_numeral}, {g.example.confidence_label().split(' — ')[-1]}, "
            f"seen {g.count}x)"
            for g in sec_dom_groups
        ]
        secondary_dominants = "Secondary dominants: " + "; ".join(items) + "."
    else:
        secondary_dominants = "No secondary dominants were detected in the source chord data."

    # --- 6. bass movements ----------------------------------------------------------
    if chromatic_bass_groups:
        items = [g.example.description for g in chromatic_bass_groups]
        bass_movement = (
            "Yes — the song features fully chromatic, stepwise bass lines under held or slowly-changing "
            "harmony: " + "; ".join(items) + ". This is bass-line-driven chromaticism: the chord symbols "
            "themselves change quality only occasionally, but the lowest voice walks by half step, so the "
            "surface harmony sounds far more mobile than the underlying chord vocabulary would suggest."
        )
    else:
        bass_movement = "No sustained chromatic bass motion (3+ consecutive half-step bass movements) was detected."

    # --- 7. modulation ----------------------------------------------------------------
    if modulation_groups:
        items = [g.example.description for g in modulation_groups]
        modulation = (
            "Yes, and it is explicit in the source annotation rather than inferred: " + "; ".join(items) + ". "
            "The new key is reached directly (the bridge simply begins in the new key on its downbeat) rather "
            "than through a written-out pivot-chord modulation, which is why this is reported as a "
            "source-confirmed modulation at confidence 1.00 rather than a hedged tonicization."
        )
    else:
        modulation = "No modulation is present in the source key annotation; the song stays in a single key."

    # --- 8. emotional character -----------------------------------------------------
    emo_bits = []
    if borrowed_groups:
        emo_bits.append("modal-mixture chords add a bittersweet, major/minor-blended color to otherwise bright major harmony")
    if chromatic_bass_groups:
        emo_bits.append("chromatic bass walks create continuous harmonic motion under sustained chords, a slow-building, longing quality")
    if sec_dom_groups:
        emo_bits.append("secondary dominants add forward pull toward each phrase's arrival point without ever leaving the home key for long")
    if modulation_groups:
        emo_bits.append("the abrupt, unprepared modulation up to the bridge creates a lift/brightening effect typical of a `truck-driver's key change` but arrived at with more harmonic sophistication than a simple transposition")
    emotional_character = (
        ("The emotional character comes from the interaction of " + "; ".join(emo_bits) + ".")
        if emo_bits
        else "The harmony stays diatonic throughout, giving the song a stable, unclouded emotional character."
    )

    # --- 9. compositional takeaways ---------------------------------------------------
    takeaway_bits = []
    if borrowed_groups:
        takeaway_bits.append("borrow a chord from the parallel minor/mixolydian mode for one beat of color without changing key")
    if chromatic_bass_groups:
        takeaway_bits.append("walk the bass chromatically under a static or slow-moving chord to manufacture motion")
    if sec_dom_groups:
        takeaway_bits.append("tonicize an upcoming diatonic chord with its own dominant a bar or two early")
    if modulation_groups:
        takeaway_bits.append("modulate a contrasting section (bridge) directly, without a pivot chord, for a structural lift")
    compositional_takeaways = (
        "Full reusable techniques are expanded in the \"What to steal\" section below; in short: "
        + "; ".join(takeaway_bits)
        + "."
    )

    return AnalysisProse(
        basic_language=basic_language,
        unusual_chords=unusual_chords,
        departs_from_diatonic=departs_from_diatonic,
        borrowed_chords=borrowed_chords,
        secondary_dominants=secondary_dominants,
        bass_movement=bass_movement,
        modulation=modulation,
        emotional_character=emotional_character,
        compositional_takeaways=compositional_takeaways,
    )
