"""Operador de cruce selectivo multi-padre ('Frankenstein') sobre campeones MAP-Elites."""

from __future__ import annotations

from typing import Any

from cortexgen.evo.store import EvoStore


def preparar_cruce_frankenstein(
    store: EvoStore,
    project: str,
    dimensiones: list[str] | None = None,
) -> dict[str, Any]:
    """
    Selecciona campeones distintos del tablero MAP-Elites y genera la guía exacta de hibridación
    para combinar las fortalezas de varios candidatos en un nuevo hijo superior.
    """
    board = store.get_elites_board(project)
    champions = board["champions_by_dimension"]
    if not champions:
        return {
            "listo_para_cruce": False,
            "motivo": f"No hay candidatos aprobados registrados para el proyecto '{project}'.",
        }

    dims_objetivo = dimensiones or sorted(champions.keys())
    dims_validas = [d for d in dims_objetivo if d in champions]
    if not dims_validas:
        return {
            "listo_para_cruce": False,
            "motivo": f"Ninguna de las dimensiones solicitadas existe en el tablero: {list(champions.keys())}.",
        }

    # Agrupar dimensiones ganadas por cada candidato padre
    por_padre: dict[int, list[tuple[str, float]]] = {}
    for dim in dims_validas:
        ch = champions[dim]
        por_padre.setdefault(ch["candidate_id"], []).append((dim, ch["score"]))

    padres_info: list[dict[str, Any]] = []
    bloques_prompt: list[str] = [
        f"OBJETIVO: Construir un candidato híbrido ('Frankenstein') para el proyecto '{project}' "
        "combinando exclusivamente las mejores piezas verificadas de los siguientes padres:"
    ]

    for idx, (cid, logros) in enumerate(por_padre.items(), start=1):
        cand = store.get_candidate(cid)
        if not cand:
            continue
        dims_str = ", ".join(f"{d}={s:.3f}" for d, s in logros)
        padres_info.append({
            "candidate_id": cid,
            "summary": cand["summary"],
            "dimensiones_campeon": [d for d, _ in logros],
            "metrics": cand["metrics"],
            "overall_score": cand["overall_score"],
        })
        bloques_prompt.append(
            f"\n### Padre {idx} (ID #{cid} · Campeón en: {dims_str})\n"
            f"Resumen: {cand['summary']}\n"
            f"Instrucción de injerto: Conserva los bloques que maximizan [{', '.join(d for d, _ in logros)}] "
            "y descarta sus secciones más débiles."
        )

    bloques_prompt.append(
        "\n### Restricción del hijo resultante\n"
        f"1. Debe aprobar todas las compuertas duras del evaluador.\n"
        f"2. Regístralo con `parent_ids={[p['candidate_id'] for p in padres_info]}` para preservar trazabilidad genealógica."
    )

    return {
        "listo_para_cruce": True,
        "project": project,
        "es_hibrido_multipadre": len(padres_info) > 1,
        "parent_ids": [p["candidate_id"] for p in padres_info],
        "padres": padres_info,
        "instruccion_cruce": "\n".join(bloques_prompt),
    }
