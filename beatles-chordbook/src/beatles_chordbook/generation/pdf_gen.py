"""Render the chordbook HTML to PDF via WeasyPrint."""

from __future__ import annotations

from pathlib import Path


def render_pdf(html: str, out_path: Path) -> None:
    from weasyprint import HTML  # imported lazily: heavy optional dependency

    out_path.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html).write_pdf(str(out_path))
