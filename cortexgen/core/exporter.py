"""Compilación y escritura atómica de la tríada SSOT (persona, LLM de código, máquina)."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

from cortexgen.core.models import ManualCortexGen
from cortexgen.core.renderers import (
    render_conocimiento_kb_json,
    render_libro_html,
    render_libro_publicable_md,
    render_plan_codigo_md,
    render_schema_json,
)


def escribir_texto_atomico(ruta: Path, contenido: str) -> None:
    """Escribe UTF-8 con `os.replace` para evitar archivos truncados si el proceso muere."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{ruta.name}.", suffix=".tmp", dir=str(ruta.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(contenido)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, ruta)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def compilar_salidas_ssot(
    manual: ManualCortexGen,
    salida: str = "todas",
    incluir_html: bool = False,
) -> dict[str, str]:
    """Renderiza en memoria las salidas SSOT solicitadas."""
    resultados: dict[str, str] = {}
    if salida in ("libro_publicable", "todas"):
        resultados["libro_publicable.md"] = render_libro_publicable_md(manual)
        if incluir_html:
            resultados["libro_publicable.html"] = render_libro_html(manual)
    if salida in ("plan_codigo", "todas"):
        resultados["Plan.md"] = render_plan_codigo_md(manual)
    if salida in ("conocimiento_kb", "todas"):
        resultados["conocimiento.kb.json"] = render_conocimiento_kb_json(manual)
        resultados["conocimiento.schema.json"] = render_schema_json()
    return resultados


def escribir_salidas_ssot(directorio: Path, resultados: dict[str, str]) -> list[str]:
    """Escribe cada salida de forma atómica dentro del directorio destino."""
    directorio.mkdir(parents=True, exist_ok=True)
    escritos: list[str] = []
    for nombre, contenido in resultados.items():
        ruta = directorio / nombre
        escribir_texto_atomico(ruta, contenido)
        escritos.append(str(ruta))
    return escritos
