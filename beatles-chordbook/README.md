# Beatles Chordbook — prototype: "Something"

A working, end-to-end pipeline that turns **legally-sourced structured chord
data** for a single Beatles song into an original harmonic analysis and a
polished chordbook chapter (Markdown / HTML / PDF). No chord in this project
is manually transcribed or hand-entered — everything traces back to the
source dataset documented in [`SOURCES.md`](./SOURCES.md).

This prototype covers exactly one song, "Something" (Abbey Road, 1969,
written by George Harrison), by design — see "Extending to more songs"
below for what it takes to add another.

## Pipeline

```
Isophonics chord/key/segment annotations (via marl/jams-data on GitHub)
        │  sources/isophonics_jams.py  (download + cache)
        ▼
data/raw/something.jams
        │  normalization/jams_normalizer.py + chord_parser.py
        ▼
data/normalized/something.json        (canonical Song/ChordEvent model)
        │  analysis/harmony_detectors.py, roman_numerals.py, key_detection.py
        ▼
HarmonicAnalysis (roman numerals, secondary dominants, borrowed chords,
                  diminished chords, chromatic bass, cadences, modulation)
        │  analysis/prose.py, steal.py, diagrams.py
        ▼
generation/{markdown,html,pdf}_gen.py
        ▼
output/something.{md,html,pdf}
```

Every stage is a plain, typed, testable function — the CLI (`cli.py`) just
wires them together.

## Quick start

```bash
cd beatles-chordbook
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -e ".[dev]"

python -m beatles_chordbook song "Something"
# -> output/something.md, output/something.html, output/something.pdf

python -m beatles_chordbook song "Something" --no-download   # use cached data only
python -m beatles_chordbook song "Something" --no-pdf        # skip the (slower) PDF step

pytest   # no network required; uses tests/fixtures/
```

## What's actually in the chordbook

- **Harmonic overview, chord progression, roman numerals** — every chord
  event from the source data, timestamped, sectioned, and roman-numeral
  analyzed relative to the key active at that moment (the source's own
  `key_mode` annotation, including the bridge's modulation to A major).
- **Harmonic devices** — secondary dominants, modal-mixture/borrowed
  chords, diminished chords (leading-tone / passing / common-tone),
  chromatic bass lines, cadences (authentic/plagal/deceptive/half), and
  modulation, each with a confidence score. Anything below 0.95 confidence
  is written as "possible X — confidence 0.NN", never asserted as fact.
- **Unusual chords + guitar diagrams** — the harmonically interesting
  chords, with fretboard diagrams generated programmatically (brute-force
  search over standard-tuning fret positions using plain pitch-class math;
  see `analysis/diagrams.py`) — no copied chord-chart images.
- **Further analysis** — nine questions (basic harmonic language, unusual
  chords, departures from diatonic harmony, borrowed chords, secondary
  dominants, bass movement, modulation, emotional character, compositional
  takeaways), each answered in prose *generated from the structured
  analysis data* (`analysis/prose.py`) — not copied from any website.
- **What to steal** — reusable compositional techniques generalized from
  the detected devices (e.g. "walk the bass chromatically under a static
  chord"), phrased so a musician can apply the idea in any key without
  reproducing the Beatles' actual composition.
- **Source / methodology** — provenance for every chord, linking back to
  `SOURCES.md`.

No lyrics, no copied sheet music, no copied prose or diagrams anywhere in
the output.

## Data model

`src/beatles_chordbook/models/`: `Song`, `Section`, `Chord` (root, quality,
bass, extensions, and the original source symbol), `Key`, `ChordEvent`,
`HarmonicAnalysis`, `HarmonicDevice`. `Chord.quality` supports major,
minor, dominant 7, major 7, minor 7, 6, 9, diminished, half-diminished,
augmented, sus2/sus4, and slash/inversion chords, all parsed by
`normalization/chord_parser.py` from either the source's Harte-shorthand
notation (`E:min/5`, `G:sus4(2)/2`, `Ab:aug`) or plain pop notation
(`Cmaj7`, `F#m7b5`, `A7/C#`).

## Extending to more songs

The architecture is deliberately song-agnostic:

1. Add an entry to `sources/registry.py` (title, album, writer, and the
   relative path within the Isophonics/JAMS Beatles tree).
2. Run `python -m beatles_chordbook song "<title>"`.

Nothing in `normalization/`, `analysis/`, or `generation/` references
"Something" by name — they operate on whatever `Song` the registry entry
points to. `python -m beatles_chordbook all` already loops over every
registered song; today that registry has one entry on purpose, per the
brief.

## Tests

`tests/` covers chord parsing (pop + Harte notation), roman-numeral
conversion, secondary-dominant detection, borrowed-chord detection,
diminished-chord classification, progression extraction (including a
byte-for-byte check that every analyzed chord traces back to the raw
source file), and PDF generation. All tests run against local fixtures in
`tests/fixtures/` — no network access is required or used.
