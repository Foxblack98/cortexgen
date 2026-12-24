"""Autoinstalador seguro de CortexGen (MCP + Skill) para Antigravity, VS Code, Cursor, Gemini CLI y Claude Code."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any

from cortexgen import SKILLS_DIR


def resolver_ejecutable_cortexgen() -> str:
    """Devuelve la ruta absoluta al binario `cortexgen` dentro del entorno actual."""
    exe_name = "cortexgen.exe" if os.name == "nt" else "cortexgen"
    candidato = Path(sys.executable).resolve().parent / exe_name
    if candidato.exists():
        return str(candidato)
    encontrado = shutil.which("cortexgen")
    if encontrado:
        return encontrado
    return str(candidato)


def construir_entrada_mcp(
    command_path: str | None = None,
    args: list[str] | None = None,
) -> dict[str, Any]:
    args_efectivos = list(args) if args else ["serve"]
    if command_path is not None:
        return {"command": command_path, "args": args_efectivos}
    cmd = resolver_ejecutable_cortexgen()
    if Path(cmd).exists():
        return {"command": cmd, "args": args_efectivos}
    return {"command": sys.executable, "args": ["-m", "cortexgen.cli", *args_efectivos]}


def _rutas_destino(home: Path, appdata: Path | None = None) -> dict[str, dict[str, Any]]:
    win_appdata = appdata or Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
    if os.name == "nt":
        vscode_cfg = win_appdata / "Code" / "User" / "mcp.json"
    elif sys.platform == "darwin":
        vscode_cfg = home / "Library" / "Application Support" / "Code" / "User" / "mcp.json"
    else:
        vscode_cfg = home / ".config" / "Code" / "User" / "mcp.json"

    return {
        "antigravity": {
            "mcp_config": home / ".gemini" / "config" / "mcp_config.json",
            "root_key": "mcpServers",
            "skill_dir": home / ".gemini" / "config" / "skills" / "cortexgen",
            "detect_dir": home / ".gemini" / "config",
        },
        "gemini": {
            "mcp_config": home / ".gemini" / "settings.json",
            "root_key": "mcpServers",
            "skill_dir": home / ".gemini" / "skills" / "cortexgen",
            "detect_dir": home / ".gemini",
        },
        "cursor": {
            "mcp_config": home / ".cursor" / "mcp.json",
            "root_key": "mcpServers",
            "skill_dir": home / ".cursor" / "skills" / "cortexgen",
            "detect_dir": home / ".cursor",
        },
        "claude": {
            "mcp_config": home / ".claude.json",
            "root_key": "mcpServers",
            "skill_dir": home / ".claude" / "skills" / "cortexgen",
            "detect_dir": home / ".claude",
        },
        "vscode": {
            "mcp_config": vscode_cfg,
            "root_key": "servers",
            "skill_dir": None,
            "detect_dir": vscode_cfg.parent,
        },
    }


def _leer_json_seguro(ruta: Path) -> dict[str, Any]:
    if not ruta.exists():
        return {}
    raw = ruta.read_text(encoding="utf-8").strip()
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"El archivo '{ruta}' no contiene un objeto JSON en la raíz.")
    return data


def instalar_en_ides(
    target: str = "auto",
    dry_run: bool = False,
    uninstall: bool = False,
    home_override: Path | None = None,
    appdata_override: Path | None = None,
    command_override: str | None = None,
    args_override: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Inyecta o elimina la entrada `cortexgen` y su `SKILL.md` sin sobrescribir otros MCPs."""
    home = home_override or Path.home()
    mapa = _rutas_destino(home, appdata_override)

    if target == "all":
        seleccionados = list(mapa.keys())
    elif target == "auto":
        seleccionados = [
            nombre for nombre, cfg in mapa.items()
            if cfg["detect_dir"].exists() or cfg["mcp_config"].exists()
        ]
        if not seleccionados:
            seleccionados = ["antigravity"]
    elif target in mapa:
        seleccionados = [target]
    else:
        raise ValueError(f"Target inválido '{target}'. Usa: auto, all, {', '.join(mapa.keys())}.")

    entrada_mcp = construir_entrada_mcp(command_override, args_override)
    skill_src = SKILLS_DIR / "cortexgen" / "SKILL.md"
    reporte: list[dict[str, Any]] = []

    for nombre in seleccionados:
        cfg = mapa[nombre]
        cfg_path: Path = cfg["mcp_config"]
        root_key: str = cfg["root_key"]
        skill_dir: Path | None = cfg["skill_dir"]

        data = _leer_json_seguro(cfg_path)
        servers = data.get(root_key)
        if servers is None:
            servers = {}
        elif not isinstance(servers, dict):
            raise ValueError(f"La clave '{root_key}' en '{cfg_path}' no es un objeto JSON.")

        if uninstall:
            removed = "cortexgen" in servers
            servers.pop("cortexgen", None)
            data[root_key] = servers
            if not dry_run and cfg_path.exists():
                cfg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            skill_removed = False
            if skill_dir and skill_dir.exists():
                skill_removed = True
                if not dry_run:
                    shutil.rmtree(skill_dir)
            reporte.append({
                "target": nombre,
                "action": "uninstall",
                "mcp_config": str(cfg_path),
                "removed_mcp": removed,
                "removed_skill": skill_removed,
                "dry_run": dry_run,
            })
        else:
            servers["cortexgen"] = entrada_mcp
            data[root_key] = servers
            skill_dst = (skill_dir / "SKILL.md") if skill_dir else None
            if not dry_run:
                cfg_path.parent.mkdir(parents=True, exist_ok=True)
                cfg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                if skill_dst and skill_src.exists():
                    skill_dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(skill_src, skill_dst)
            reporte.append({
                "target": nombre,
                "action": "install",
                "mcp_config": str(cfg_path),
                "command": entrada_mcp,
                "skill_installed": str(skill_dst) if skill_dst else None,
                "dry_run": dry_run,
            })

    return reporte
