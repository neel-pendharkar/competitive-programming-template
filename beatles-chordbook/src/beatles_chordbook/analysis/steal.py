"""Generate the "What to steal" section: reusable compositional techniques
generalized from the detected harmonic devices.

Each technique is phrased as a transferable pattern (roman numerals, not
the song's actual keys/voicings) with a short "try this" prompt, so a
musician can lift the *idea* without reproducing the Beatles' actual
composition.
"""

from __future__ import annotations

from dataclasses import dataclass

from beatles_chordbook.analysis.summarize import group_devices
from beatles_chordbook.models.harmonic import DeviceType
from beatles_chordbook.models.song import Song


@dataclass
class StealTechnique:
    title: str
    body: str


def generate_steal_section(song: Song) -> list[StealTechnique]:
    analysis = song.analysis
    assert analysis is not None
    groups = group_devices(song, analysis.devices)
    techniques: list[StealTechnique] = []

    borrowed = [g for g in groups if g.device_type == DeviceType.BORROWED_CHORD]
    if borrowed:
        numerals = sorted({g.example.roman_numeral for g in borrowed if g.example.roman_numeral})
        techniques.append(
            StealTechnique(
                title="Major → borrowed chord → major (modal mixture)",
                body=(
                    f"This song colors a plain major-key progression with chords borrowed from the "
                    f"parallel minor/mixolydian mode ({', '.join(numerals)} appear here). The technique "
                    f"generalizes to any major key: take a diatonic progression like `I – IV – V – I` and "
                    f"swap one chord for its borrowed counterpart — `I – bVI – V – I` or `I – IV – bVII – I` "
                    f"— then resolve back to a diatonic chord immediately after. The borrowed chord reads as "
                    f"a brief tint rather than a key change because it's surrounded by diatonic harmony on "
                    f"both sides. Try this in other keys: pick any major-key progression you already use and "
                    f"replace one chord with its bIII, bVI, or bVII counterpart."
                ),
            )
        )

    chromatic_bass = [g for g in groups if g.device_type == DeviceType.CHROMATIC_BASS]
    if chromatic_bass:
        techniques.append(
            StealTechnique(
                title="Chromatic bass line under a static or slow-moving chord",
                body=(
                    "Rather than changing the chord to create motion, keep the chord (or a closely related "
                    "family of chords over the same root/quality) mostly still and walk the bass note down "
                    "— or up — by half step: `5 → maj7 → b7 → 6 → b6 → 5` under a single major triad is a "
                    "reusable skeleton (in C: `C → C/B → C/Bb → C/A → C/Ab → C/G`). The ear tracks the "
                    "descending line as the main event; the chord above it barely has to move. This works "
                    "especially well as a two-to-four-bar link between two chords that are a third or a "
                    "fourth apart, since the walk can be aimed to land exactly on the next chord's root or "
                    "fifth. Try this: take any two chords you currently jump between directly, and fill the "
                    "gap with a chromatic bass walk connecting their roots."
                ),
            )
        )

    sec_dom = [g for g in groups if g.device_type == DeviceType.SECONDARY_DOMINANT]
    if sec_dom:
        targets = sorted({g.example.roman_numeral for g in sec_dom if g.example.roman_numeral})
        techniques.append(
            StealTechnique(
                title="Dominant coloration: tonicize the next chord before you get there",
                body=(
                    f"Instead of moving straight from one diatonic chord to the next, insert that chord's "
                    f"own dominant first ({', '.join(targets)} appear here, each resolving down a fifth into "
                    f"its target). The generic move is: before landing on any diatonic chord `X`, play the "
                    f"major or dominant-seventh chord a fifth above `X`'s root for a beat or two. This adds "
                    f"forward pull and a moment of harmonic tension right before an otherwise unremarkable "
                    f"diatonic arrival, without ever really leaving the key. Try this: in a `I – IV` move, "
                    f"insert the dominant of IV (i.e. `I7`-quality-on-the-tonic-root, functioning as V/IV) "
                    f"just before the IV chord."
                ),
            )
        )

    modulation = [g for g in groups if g.device_type == DeviceType.MODULATION]
    if modulation:
        techniques.append(
            StealTechnique(
                title="Direct (unprepared) modulation for a contrasting section",
                body=(
                    "Move a bridge or contrasting section straight into a new key on its downbeat — no "
                    "pivot chord, no chromatic ramp, just a cut. A common and very singable choice is up a "
                    "major third (as here) or up a whole step; both read as a lift in energy specifically "
                    "because there's no harmonic preparation softening the arrival. The trick to making it "
                    "land smoothly rather than jarringly is melodic, not harmonic: carry the last melody "
                    "note (or a note close to it) over as a chord tone of the new key's tonic. Try this: "
                    "write an 8-bar section that ends on your tonic, then start the next section's melody "
                    "on the same pitch, reharmonized as scale degree 1, 3, or 5 of a key a third away."
                ),
            )
        )

    cadence = [
        g
        for g in groups
        if g.device_type
        in (
            DeviceType.CADENCE_DECEPTIVE,
            DeviceType.CADENCE_PLAGAL,
        )
    ]
    if cadence:
        kinds = sorted({g.device_type.value.replace("cadence_", "") for g in cadence})
        techniques.append(
            StealTechnique(
                title="Avoid the obvious cadence",
                body=(
                    f"This progression repeatedly reaches its dominant chord and then resolves somewhere "
                    f"other than the plain authentic V→I ({', '.join(kinds)} cadences occur alongside "
                    f"authentic ones). Deceptive resolution (V → vi) keeps a phrase from feeling fully "
                    f"closed, which is useful right before a repeat or a new verse; plagal motion (IV → I) "
                    f"gives a softer, more hymn-like close than V → I. Try this: the next time a phrase you're "
                    f"writing wants to land on V → I, resolve to vi instead for one pass through the form, "
                    f"and save the authentic cadence for the final time."
                ),
            )
        )

    return techniques
