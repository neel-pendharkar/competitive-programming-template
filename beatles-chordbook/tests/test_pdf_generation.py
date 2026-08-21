from __future__ import annotations

from pathlib import Path

from beatles_chordbook.generation.content import build_content
from beatles_chordbook.generation.html_gen import render_html
from beatles_chordbook.generation.markdown_gen import render_markdown
from beatles_chordbook.generation.pdf_gen import render_pdf
from beatles_chordbook.models.song import Song


def test_markdown_generation_contains_required_sections(mini_song: Song) -> None:
    content = build_content(mini_song)
    md = render_markdown(content)
    for heading in (
        "HARMONIC OVERVIEW",
        "CHORD PROGRESSION",
        "ROMAN NUMERALS",
        "HARMONIC DEVICES",
        "UNUSUAL CHORDS",
        "WHAT TO STEAL",
        "SOURCE / METHODOLOGY",
    ):
        assert heading in md


def test_html_generation_is_well_formed(mini_song: Song) -> None:
    content = build_content(mini_song)
    html = render_html(content)
    assert "<html" in html
    assert "Mini Test Song" in html or "MINI TEST SONG" in html.upper()


def test_pdf_generation_produces_a_valid_pdf_file(mini_song: Song, tmp_path: Path) -> None:
    content = build_content(mini_song)
    html = render_html(content)
    out_path = tmp_path / "mini_song.pdf"
    render_pdf(html, out_path)

    assert out_path.exists()
    data = out_path.read_bytes()
    assert data[:5] == b"%PDF-"
    assert len(data) > 1000
