"""CLI unificada de CortexGen (`install`, `serve`, `run`, `evo`, `doctor`)."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sqlite3
import sys
from typing import Any

from cortexgen import KB_DIR, SKILLS_DIR, __version__
from cortexgen.config import cargar_config
from cortexgen.core.exporter import compilar_salidas_ssot, escribir_salidas_ssot
from cortexgen.core.ingest import compilar_desde_markdown
from cortexgen.evo.evaluator import CortexGenAdapter
from cortexgen.evo.registry import default_registry
from cortexgen.evo.splicer import preparar_cruce_frankenstein
from cortexgen.evo.store import EvoStore
from cortexgen.installer import instalar_en_ides, resolver_ejecutable_cortexgen
from cortexgen.server import DEFAULT_EVO_DB, run_server


def _barra_score(score: float, ancho: int = 12) -> str:
    llenos = max(0, min(ancho, round(score * ancho)))
    return "█" * llenos + "░" * (ancho - llenos)


def _cmd_install(args: argparse.Namespace) -> int:
    res = instalar_en_ides(
        target=args.target,
        dry_run=args.dry_run,
        uninstall=args.uninstall,
        command_override=args.command_override,
        args_override=args.arg,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    ruta_md = Path(args.archivo_md)
    cfg = cargar_config(ruta_md.parent)

    formato = args.formato or cfg.formato
    duracion = args.duracion if args.duracion is not None else cfg.duracion
    out_raw = args.out or cfg.out
    out_dir = Path(out_raw) if out_raw else ruta_md.parent / f"out_{ruta_md.stem}"
    evo_project = args.evo_project or cfg.evo_project
    db_path = args.db or cfg.evo_db
    incluir_html = bool(args.html or cfg.html)

    manual = compilar_desde_markdown(
        ruta_md,
        formato=formato,  # type: ignore[arg-type]
        duracion_unidad_min=duracion,
    )
    resultados = compilar_salidas_ssot(manual, salida="todas", incluir_html=incluir_html)
    archivos_escritos = escribir_salidas_ssot(out_dir, resultados)
    salida: dict[str, Any] = {
        "archivo_fuente": str(ruta_md),
        "config_aplicada": cfg.config_path,
        "directorio_salida": str(out_dir),
        "archivos_escritos": archivos_escritos,
        "resumen_operativo": manual.calcular_resumen_operativo().model_dump(),
    }

    if evo_project:
        ev = CortexGenAdapter().evaluate(manual)
        store = EvoStore(db_path)
        reg = store.register_candidate(
            project=evo_project,
            summary=f"{manual.titulo} ({manual.formato_pedagogico})",
            artifact_text=manual.model_dump_json(),
            metrics=ev.metrics,
            passed_hard_gates=ev.passed_hard_gates,
            notes=f"Compilado desde {ruta_md.name}",
        )
        salida["evo_registrado"] = {
            "candidate_id": reg["id"],
            "overall_score": reg["overall_score"],
            "metrics": reg["metrics"],
        }

    print(json.dumps(salida, ensure_ascii=False, indent=2))
    return 0


def _cmd_evo(args: argparse.Namespace) -> int:
    cfg = cargar_config()
    db_path = args.db or cfg.evo_db
    store = EvoStore(db_path, create=False)
    if args.splice:
        res = preparar_cruce_frankenstein(store, args.proyecto, args.dims)
    else:
        res = store.get_elites_board(args.proyecto)

    if args.pretty:
        if args.splice:
            print(res.get("instruccion_cruce") or res.get("motivo", ""))
            return 0
        print(f"CortexGen MAP-Elites · Proyecto: {res['project']} (candidatos={res['total_candidates']}, aprobados={res['passed_candidates']})")
        if res["best_overall"]:
            b = res["best_overall"]
            print(f"Mejor global: #{b['candidate_id']} ({b['overall_score']:.3f}) — {b['summary']}")
        for dim, ch in res["champions_by_dimension"].items():
            print(f"  - {dim:<30} [{_barra_score(ch['score'])}] {ch['score']:.3f}  (ID #{ch['candidate_id']})")
        return 0

    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


async def _probe_stdio_mcp() -> dict[str, Any]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "cortexgen.cli", "serve"],
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            resources = await session.list_resources()
            prompts = await session.list_prompts()
            return {
                "tools": len(tools.tools),
                "resources": len(resources.resources),
                "prompts": len(prompts.prompts),
            }


def _cmd_doctor(args: argparse.Namespace) -> int:
    kb_files = sorted(p.name for p in KB_DIR.glob("*.md")) if KB_DIR.exists() else []
    skill_ok = (SKILLS_DIR / "cortexgen" / "SKILL.md").exists()
    exe_path = resolver_ejecutable_cortexgen()

    conn = sqlite3.connect(":memory:")
    conn.execute("SELECT 1").fetchone()
    conn.close()

    mcp_probe = asyncio.run(_probe_stdio_mcp())
    adapters = default_registry.list_adapters()
    ok = (
        len(kb_files) == 6
        and skill_ok
        and mcp_probe["tools"] == 13
        and mcp_probe["resources"] == 6
        and mcp_probe["prompts"] == 1
    )
    reporte = {
        "status": "OK" if ok else "ERROR",
        "version": __version__,
        "python": sys.version.split()[0],
        "executable": exe_path,
        "executable_exists": Path(exe_path).exists(),
        "kb_files_count": len(kb_files),
        "skill_present": skill_ok,
        "sqlite_ok": True,
        "adapters_registered": adapters,
        "mcp_stdio_handshake": mcp_probe,
    }
    if args.pretty:
        mark = "OK" if ok else "ERROR"
        print(f"CortexGen v{__version__} · Doctor [{mark}]")
        print(f"  Python:     {reporte['python']}")
        print(f"  Ejecutable: {exe_path} ({'presente' if reporte['executable_exists'] else 'no encontrado'})")
        print(f"  KB / Skill: {len(kb_files)}/6 docs · SKILL.md={'OK' if skill_ok else 'FALTA'}")
        print(f"  Adaptadores:{', '.join(adapters)}")
        print(f"  MCP stdio:  {mcp_probe['tools']} tools · {mcp_probe['resources']} resources · {mcp_probe['prompts']} prompt")
        return 0 if ok else 1

    print(json.dumps(reporte, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cortexgen",
        description="CortexGen: 1 .md -> Libro humano + Plan código LLM + KB máquina + MAP-Elites ($0, CPU).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inst = sub.add_parser("install", help="Configura MCP y SKILL.md en tu IDE.")
    p_inst.add_argument(
        "--target",
        default="auto",
        choices=["auto", "antigravity", "vscode", "cursor", "gemini", "claude", "all"],
    )
    p_inst.add_argument("--dry-run", action="store_true")
    p_inst.add_argument("--uninstall", action="store_true")
    p_inst.add_argument(
        "--command",
        dest="command_override",
        default=None,
        help="Ejecutable del servidor MCP a registrar (ej. uvx). Por defecto usa el ejecutable actual.",
    )
    p_inst.add_argument(
        "--arg",
        action="append",
        default=None,
        help="Argumento para el comando MCP (repetible). Ej: --arg cortexgen --arg serve.",
    )
    p_inst.set_defaults(func=_cmd_install)

    p_srv = sub.add_parser("serve", help="Arranca el servidor MCP por stdio.")
    p_srv.set_defaults(func=lambda _: (run_server(), 0)[1])

    p_run = sub.add_parser("run", help="Ingiere un .md y compila las salidas SSOT en disco.")
    p_run.add_argument("archivo_md", help="Ruta al archivo Markdown fuente")
    p_run.add_argument("--out", default=None, help="Directorio destino para las salidas SSOT")
    p_run.add_argument(
        "--formato",
        default=None,
        choices=["libro_didactico", "manual_sesiones", "guia_practica"],
    )
    p_run.add_argument("--duracion", type=int, default=None, help="Minutos por unidad/capítulo")
    p_run.add_argument("--evo-project", default=None, help="Nombre del proyecto MAP-Elites donde registrar")
    p_run.add_argument("--db", default=None, help="Ruta a SQLite MAP-Elites")
    p_run.add_argument("--html", action="store_true", help="Genera también libro_publicable.html listo para imprimir a PDF")
    p_run.set_defaults(func=_cmd_run)

    p_evo = sub.add_parser("evo", help="Consulta el tablero MAP-Elites o prepara cruce Frankenstein.")
    p_evo.add_argument("proyecto", help="Nombre del proyecto en SQLite")
    p_evo.add_argument("--db", default=None)
    p_evo.add_argument("--splice", action="store_true", help="Prepara instrucción de cruce multipadre")
    p_evo.add_argument("--dims", nargs="*", help="Dimensiones específicas a combinar")
    p_evo.add_argument("--pretty", action="store_true", help="Muestra tablero legible en consola")
    p_evo.set_defaults(func=_cmd_evo)

    p_doc = sub.add_parser("doctor", help="Verifica Python, data/kb, SQLite, adaptadores y handshake MCP stdio.")
    p_doc.add_argument("--pretty", action="store_true", help="Muestra resumen legible en consola")
    p_doc.set_defaults(func=_cmd_doctor)

    return parser


def _configurar_salida_utf8() -> None:
    """Evita UnicodeEncodeError en consolas Windows con code page heredada (cp1252, etc.)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def main(argv: list[str] | None = None) -> None:
    _configurar_salida_utf8()
    parser = build_parser()
    args = parser.parse_args(argv)
    code = args.func(args)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
