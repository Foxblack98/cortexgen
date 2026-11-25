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
from cortexgen.core.ingest import compilar_desde_markdown
from cortexgen.evo.evaluator import CortexGenAdapter
from cortexgen.evo.splicer import preparar_cruce_frankenstein
from cortexgen.evo.store import EvoStore
from cortexgen.installer import instalar_en_ides, resolver_ejecutable_cortexgen
from cortexgen.server import DEFAULT_EVO_DB, exportar_triada_ssot, run_server


def _cmd_install(args: argparse.Namespace) -> int:
    res = instalar_en_ides(
        target=args.target,
        dry_run=args.dry_run,
        uninstall=args.uninstall,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    ruta_md = Path(args.archivo_md)
    out_dir = Path(args.out) if args.out else ruta_md.parent / f"out_{ruta_md.stem}"
    manual = compilar_desde_markdown(
        ruta_md,
        formato=args.formato,
        duracion_unidad_min=args.duracion,
    )
    export_res = exportar_triada_ssot(
        salida="todas",
        directorio_destino=str(out_dir),
        manual=manual,
    )
    salida: dict[str, Any] = {
        "archivo_fuente": str(ruta_md),
        "directorio_salida": str(out_dir),
        "archivos_escritos": export_res["archivos_escritos"],
        "resumen_operativo": export_res["resumen_operativo"],
    }

    if args.evo_project:
        ev = CortexGenAdapter().evaluate(manual)
        store = EvoStore(args.db)
        reg = store.register_candidate(
            project=args.evo_project,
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
    store = EvoStore(args.db)
    if args.splice:
        res = preparar_cruce_frankenstein(store, args.proyecto, args.dims)
    else:
        res = store.get_elites_board(args.proyecto)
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


def _cmd_doctor(_: argparse.Namespace) -> int:
    kb_files = sorted(p.name for p in KB_DIR.glob("*.md")) if KB_DIR.exists() else []
    skill_ok = (SKILLS_DIR / "cortexgen" / "SKILL.md").exists()
    exe_path = resolver_ejecutable_cortexgen()

    # Verificar SQLite en memoria
    conn = sqlite3.connect(":memory:")
    conn.execute("SELECT 1").fetchone()
    conn.close()

    mcp_probe = asyncio.run(_probe_stdio_mcp())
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
        "mcp_stdio_handshake": mcp_probe,
    }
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
    p_inst.set_defaults(func=_cmd_install)

    p_srv = sub.add_parser("serve", help="Arranca el servidor MCP por stdio.")
    p_srv.set_defaults(func=lambda _: (run_server(), 0)[1])

    p_run = sub.add_parser("run", help="Ingiere un .md y compila las 3 salidas SSOT en disco.")
    p_run.add_argument("archivo_md", help="Ruta al archivo Markdown fuente")
    p_run.add_argument("--out", help="Directorio destino para las salidas SSOT")
    p_run.add_argument(
        "--formato",
        default="libro_didactico",
        choices=["libro_didactico", "manual_sesiones", "guia_practica"],
    )
    p_run.add_argument("--duracion", type=int, default=60, help="Minutos por unidad/capítulo")
    p_run.add_argument("--evo-project", help="Nombre del proyecto MAP-Elites donde registrar el resultado")
    p_run.add_argument("--db", default=DEFAULT_EVO_DB, help="Ruta a SQLite MAP-Elites")
    p_run.set_defaults(func=_cmd_run)

    p_evo = sub.add_parser("evo", help="Consulta el tablero MAP-Elites o prepara cruce Frankenstein.")
    p_evo.add_argument("proyecto", help="Nombre del proyecto en SQLite")
    p_evo.add_argument("--db", default=DEFAULT_EVO_DB)
    p_evo.add_argument("--splice", action="store_true", help="Prepara instrucción de cruce multipadre")
    p_evo.add_argument("--dims", nargs="*", help="Dimensiones específicas a combinar")
    p_evo.set_defaults(func=_cmd_evo)

    p_doc = sub.add_parser("doctor", help="Verifica Python, kb/, SQLite y handshake MCP stdio.")
    p_doc.set_defaults(func=_cmd_doctor)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    code = args.func(args)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
