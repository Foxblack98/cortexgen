"""CortexGen: de una fuente Markdown a libro humano, plan de código LLM, KB máquina y evolución MAP-Elites."""

from __future__ import annotations

from pathlib import Path

__version__ = "0.3.0"

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent
DATA_DIR = PACKAGE_DIR / "data"
KB_DIR = DATA_DIR / "kb"
SKILLS_DIR = DATA_DIR / "skills"
