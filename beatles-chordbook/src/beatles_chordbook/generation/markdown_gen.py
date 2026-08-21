"""Render ChordbookContent to Markdown (output/<song>.md)."""

from __future__ import annotations

from beatles_chordbook.generation.content import ChordbookContent, format_time as _fmt_time


def render_markdown(content: ChordbookContent) -> str:
    lines: list[str] = []
    add = lines.append

    add(f"# THE BEATLES — {content.title.upper()}")
    add("")
    if content.album:
        add(f"**Album:** {content.album}  ")
    if content.writer:
        add(f"**Writer:** {content.writer}  ")
    add(f"**Key:** {content.key_summary}  ")
    add(f"**Duration:** {_fmt_time(content.duration)}")
    add("")
    add("---")
    add("")

    add("## HARMONIC OVERVIEW")
    add("")
    add(content.prose.basic_language)
    add("")

    add("## CHORD PROGRESSION")
    add("")
    add("_Chord symbols and timings as transcribed in the source chord-annotation data (see SOURCE / METHODOLOGY)._")
    add("")
    for block in content.sections:
        add(f"**{block.name.replace('_', ' ').title()}** ({_fmt_time(block.start)}–{_fmt_time(block.end)})")
        add("")
        symbols = " | ".join(r.symbol for r in block.rows)
        add(symbols if symbols else "_(no chords in this section)_")
        add("")

    add("## ROMAN NUMERALS")
    add("")
    add("| Time | Chord | Roman Numeral | Confidence | Function | Section |")
    add("|---|---|---|---|---|---|")
    for block in content.sections:
        for r in block.rows:
            conf = f"{r.confidence:.2f}" if r.confidence < 0.95 else "—"
            add(
                f"| {_fmt_time(r.start)} | {r.symbol} | {r.roman_numeral} | {conf} | "
                f"{r.function.replace('_', ' ')} | {block.name} |"
            )
    add("")

    add("## HARMONIC DEVICES")
    add("")
    if content.devices:
        for g in content.devices:
            label = g.example.confidence_label()
            occurs = f" (occurs {g.count}x)" if g.count > 1 else ""
            add(f"- **{g.device_type.value.replace('_', ' ').title()}**: {label}{occurs}")
    else:
        add("_No harmonic devices were detected in the source chord data._")
    add("")

    add("## UNUSUAL CHORDS")
    add("")
    if content.unusual:
        seen: set[str] = set()
        for r in content.unusual:
            if r.symbol in seen:
                continue
            seen.add(r.symbol)
            add(f"- **{r.symbol}** ({r.roman_numeral}) — confidence {r.confidence:.2f}")
    else:
        add("_No chords fell outside the plain diatonic set._")
    add("")

    if content.diagrams:
        add("### Chord diagrams")
        add("")
        add(
            "_Diagrams below are generated programmatically from standard-tuning fretboard "
            "geometry, not copied from any chord-chart source; the HTML/PDF editions render "
            "them as figures._"
        )
        add("")
        for d in content.diagrams:
            add(f"- **{d.symbol}** ({d.roman_numeral})")
        add("")

    add("## WHAT TO STEAL")
    add("")
    add("_This isn't a transcription exercise — it's a set of reusable harmonic ideas, generalized to any key._")
    add("")
    for i, tech in enumerate(content.steal, start=1):
        add(f"### {i}. {tech.title}")
        add("")
        add(tech.body)
        add("")

    add("## FURTHER ANALYSIS")
    add("")
    for question, answer in content.prose.sections():
        add(f"**{question}**")
        add("")
        add(answer)
        add("")

    add("## SOURCE / METHODOLOGY")
    add("")
    add(content.sources_note)
    add("")
    add(
        "Every chord shown above originates from the source chord-annotation data; the roman "
        "numerals, harmonic-device labels, and prose analysis are derived from those chords by "
        "this project's analysis engine (see `src/beatles_chordbook/analysis/`). Interpretations "
        "flagged with a confidence below 0.95 are hedged (\"possible ...\") rather than asserted "
        "as fact, per the source data's own ambiguity."
    )
    add("")

    return "\n".join(lines)
