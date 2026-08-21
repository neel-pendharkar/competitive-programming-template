"""Render ChordbookContent to a standalone HTML "chapter" page."""

from __future__ import annotations

from jinja2 import Environment, FileSystemLoader, select_autoescape

from beatles_chordbook.config import TEMPLATES_DIR
from beatles_chordbook.generation.content import ChordbookContent, format_time


def render_html(content: ChordbookContent) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "jinja"]),
    )
    env.globals["fmt_time"] = format_time
    template = env.get_template("chordbook.html.jinja")
    return template.render(content=content)
