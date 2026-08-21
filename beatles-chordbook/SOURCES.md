# Sources

This document records where every piece of structured musical data in this
project comes from, its license/usage terms, and what it was used for. This
project does **not** manually transcribe chords, and every chord in the
generated chordbook is traceable back to one of the sources below.

## 1. Isophonics "Reference Annotations: The Beatles" (chord / key / structure ground truth)

- **Source name:** Isophonics Reference Annotations — The Beatles
- **Original publisher:** Centre for Digital Music (C4DM), Queen Mary
  University of London. Chord annotations by Christopher Harte (as
  described in his 2010 PhD thesis, *Towards Automatic Extraction of
  Harmony Information from Music Signals*); key and structural-segmentation
  annotations by Matthias Mauch et al.
- **Canonical landing page:** `https://isophonics.net/content/reference-annotations-beatles`
  (linked from `https://isophonics.net/datasets`). This page documents the
  dataset and its intended research/educational use. **Note:** this
  environment's outbound network policy blocks direct requests to
  `isophonics.net`, so the dataset was retrieved through the distribution
  channel below rather than isophonics.net directly.
- **Distribution channel actually used by the adapter:**
  `https://raw.githubusercontent.com/marl/jams-data/master/datasets/Isophonics/The%20Beatles/11_-_Abbey_Road/02_-_Something.jams`
  — a JSON re-encoding (JAMS: JSON Annotated Music Specification) of the
  same Isophonics annotation data, published by the Music and Audio
  Research Lab (MARL), NYU, in the public GitHub repository
  `https://github.com/marl/jams-data`.
- **License / usage terms:** `marl/jams-data` is published under an
  ISC-style permissive license (see
  `https://github.com/marl/jams-data/blob/master/LICENSE`):

  > Permission to use, copy, modify, and/or distribute this software for
  > any purpose with or without fee is hereby granted, provided that the
  > above copyright notice and this permission notice appear in all
  > copies.

  This permits retrieval, redistribution of the raw annotation file inside
  `data/raw/`, and derivative/transformative use (normalization, harmonic
  analysis, and generation of a new written analysis), which is what this
  project does. The underlying Isophonics annotations themselves are
  published by C4DM for research and educational use; no audio, sheet
  music, or lyrics are included or redistributed by this project — only
  the symbolic chord/key/segment/beat labels.
- **Retrieval date:** 2026-08-21
- **What was obtained:**
  - **Chord data:** a chronological list of `(start_time, end_time, chord_label)`
    triples using Chris Harte's chord shorthand syntax (e.g. `E:min/5`,
    `G:sus4(2)/2`, `Ab:aug`, `N` for silence).
  - **Key data:** time-stamped `key_mode` annotation. For "Something" this
    states the song is in **C major** for most of its duration, with an
    explicit annotated shift to **A major** for the bridge
    (`~70.96s`–`~98.40s`), then back to C major.
  - **Structural data:** `segment_open` annotation giving section labels
    (`intro`, `verse`, `bridge`, `verse_(instrumental)`, `outro`, `silence`)
    with start/end times.
  - **Beat data:** beat-position annotation (not used in the current
    chordbook output, retained in the raw file for future use, e.g.
    rhythmic notation).
- **Used for:** chord data, key data, structural (section) data — this is
  the sole harmonic-content source for the project. Every `ChordEvent` in
  `data/normalized/something.json` carries a `source` field pointing back
  to this entry.

## 2. Publicly known metadata (album / writer credit)

- **Source:** widely and consistently documented public metadata about the
  Beatles' *Abbey Road* album (release 1969), track 2, "Something,"
  written by George Harrison. This is standard discography metadata, not a
  transcription of any copyrighted analysis or lyrics.
- **Used for:** `Song.album`, `Song.writer` display fields in the
  chordbook header only. Not used for any harmonic content.

## What was *not* used

- No lyrics are stored or reproduced anywhere in this project.
- No copyrighted sheet music, tab, or chord-diagram images were copied.
  Guitar chord diagrams in the chordbook are generated programmatically
  (`src/beatles_chordbook/analysis/diagrams.py`) from a small table of
  standard, uncopyrightable open-position guitar fingerings, rendered as
  original SVG.
- No prose, analysis, or explanatory text was copied from Isophonics,
  Wikipedia, songfacts sites, or chord/tab sites. All analysis prose in
  `output/something.md` is generated from the structured harmonic-analysis
  data by `src/beatles_chordbook/analysis/prose.py`.
- No paywalled, authenticated, CAPTCHA-protected, or robots.txt-disallowed
  resource was accessed or bypassed.

## Provenance at the chord-event level

`data/normalized/something.json` stores, for every chord event, a
`source` object of the form:

```json
{
  "dataset": "isophonics-beatles-jams",
  "file": "data/raw/something.jams",
  "field": "annotations[namespace=chord].data",
  "retrieved": "2026-08-21"
}
```

so that any chord appearing in the final chordbook can be traced back to
the exact raw annotation record it came from.
