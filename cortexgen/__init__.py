"""CortexGen: de una fuente Markdown a libro humano, plan de código LLM, KB máquina y evolución MAP-Elites."""

from __future__ import annotations

from pathlib import Path

__version__ = "0.2.0"

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent
KB_DIR = REPO_ROOT / "kb"
SKILLS_DIR = REPO_ROOT / "skills"
