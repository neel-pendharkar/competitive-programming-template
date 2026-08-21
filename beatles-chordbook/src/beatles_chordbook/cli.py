"""Pipeline orchestration + CLI.

    python -m beatles_chordbook song "Something"
    python -m beatles_chordbook song "Something" --no-download

Each stage is a plain function so the pipeline can be driven from tests or
other tools, not just the CLI.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from beatles_chordbook.analysis.harmony_detectors import build_harmonic_analysis
from beatles_chordbook.config import DATA_NORMALIZED, OUTPUT_DIR
from beatles_chordbook.generation.content import build_content
from beatles_chordbook.generation.html_gen import render_html
from beatles_chordbook.generation.markdown_gen import render_markdown
from beatles_chordbook.generation.pdf_gen import render_pdf
from beatles_chordbook.models.song import Song
from beatles_chordbook.normalization.jams_normalizer import normalize_jams, write_normalized
from beatles_chordbook.sources.isophonics_jams import IsophonicsJamsSource
from beatles_chordbook.sources.registry import REGISTRY, lookup


def run_song_pipeline(song_title: str, *, allow_download: bool = True, generate_pdf: bool = True) -> Song:
    """Run the full retrieve -> normalize -> analyze -> generate pipeline
    for one song and return the analyzed Song."""
    entry = lookup(song_title)
    source = IsophonicsJamsSource()

    raw_path = source.fetch(song_title, allow_download=allow_download)
    song = normalize_jams(raw_path, entry, source.source_url(song_title))

    build_harmonic_analysis(song)

    normalized_path = DATA_NORMALIZED / f"{entry.cache_filename.removesuffix('.jams')}.json"
    write_normalized(song, normalized_path)

    content = build_content(song)
    slug = entry.cache_filename.removesuffix(".jams")

    md_path = OUTPUT_DIR / f"{slug}.md"
    md_path.write_text(render_markdown(content))

    html = render_html(content)
    html_path = OUTPUT_DIR / f"{slug}.html"
    html_path.write_text(html)

    if generate_pdf:
        pdf_path = OUTPUT_DIR / f"{slug}.pdf"
        render_pdf(html, pdf_path)

    return song


def run_all(*, allow_download: bool = True) -> None:
    for entry in REGISTRY.values():
        run_song_pipeline(entry.title, allow_download=allow_download)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="beatles_chordbook")
    subparsers = parser.add_subparsers(dest="command", required=True)

    song_parser = subparsers.add_parser("song", help="Build the chordbook page for one song.")
    song_parser.add_argument("title", help='Song title, e.g. "Something"')
    song_parser.add_argument(
        "--no-download", action="store_true", help="Use cached raw data only; fail if not cached."
    )
    song_parser.add_argument("--no-pdf", action="store_true", help="Skip PDF generation.")

    all_parser = subparsers.add_parser(
        "all", help="Build the chordbook for every song currently registered (extensibility stub)."
    )
    all_parser.add_argument("--no-download", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "song":
        try:
            song = run_song_pipeline(
                args.title, allow_download=not args.no_download, generate_pdf=not args.no_pdf
            )
        except KeyError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        except FileNotFoundError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        slug = lookup(args.title).cache_filename.removesuffix(".jams")
        print(f"Built chordbook for {song.title!r}: output/{slug}.md, output/{slug}.html"
              + ("" if args.no_pdf else f", output/{slug}.pdf"))
        return 0

    if args.command == "all":
        run_all(allow_download=not args.no_download)
        print(f"Built chordbook for {len(REGISTRY)} song(s).")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
