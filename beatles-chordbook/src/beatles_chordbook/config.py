"""Project-wide path configuration."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DATA_RAW = DATA_DIR / "raw"
DATA_NORMALIZED = DATA_DIR / "normalized"
DATA_ANALYSIS = DATA_DIR / "analysis"
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMPLATES_DIR = PROJECT_ROOT / "templates"

for _dir in (DATA_RAW, DATA_NORMALIZED, DATA_ANALYSIS, OUTPUT_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
