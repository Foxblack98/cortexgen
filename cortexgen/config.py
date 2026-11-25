"""Carga declarativa de configuración opcional `cortexgen.toml`."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]


@dataclass
class CortexGenConfig:
    formato: str = "libro_didactico"
    duracion: int = 60
    out: str | None = None
    evo_project: str | None = None
    evo_db: str = ".cortexgen_evo.db"
    html: bool = False
    config_path: str | None = None


def buscar_archivo_config(start_dir: Path | None = None) -> Path | None:
    """Busca `cortexgen.toml` en `start_dir` y si no existe, en el cwd actual."""
    candidatos: list[Path] = []
    if start_dir is not None:
        candidatos.append(start_dir / "cortexgen.toml")
    cwd_cfg = Path.cwd() / "cortexgen.toml"
    if cwd_cfg not in candidatos:
        candidatos.append(cwd_cfg)
    for c in candidatos:
        if c.is_file():
            return c
    return None


def cargar_config(start_dir: Path | None = None) -> CortexGenConfig:
    """Lee `[cortexgen]` desde `cortexgen.toml` si existe; en caso contrario devuelve valores por defecto."""
    ruta = buscar_archivo_config(start_dir)
    if ruta is None:
        return CortexGenConfig()

    raw: dict[str, Any] = tomllib.loads(ruta.read_text(encoding="utf-8"))
    sec = raw.get("cortexgen", raw)
    if not isinstance(sec, dict):
        return CortexGenConfig(config_path=str(ruta))

    return CortexGenConfig(
        formato=str(sec.get("formato", "libro_didactico")),
        duracion=int(sec.get("duracion", 60)),
        out=str(sec["out"]) if sec.get("out") is not None else None,
        evo_project=str(sec["evo_project"]) if sec.get("evo_project") is not None else None,
        evo_db=str(sec.get("evo_db", ".cortexgen_evo.db")),
        html=bool(sec.get("html", False)),
        config_path=str(ruta),
    )
