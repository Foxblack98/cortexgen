"""Suite integral de pruebas para CortexGen (core, evo MAP-Elites, installer, CLI y MCP stdio)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import shutil
import subprocess
import sys

import jsonschema
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import pytest
from pydantic import ValidationError

from cortexgen import KB_DIR, PACKAGE_DIR, REPO_ROOT, SKILLS_DIR, __version__
from cortexgen.core.ingest import compilar_desde_markdown, ingerir_markdown
from cortexgen.core.models import (
    ActividadSecuencia,
    CasoPruebaLogica,
    CriterioRubrica,
    EntidadDominio,
    ItemMapaCurricular,
    LogicaDominio,
    ManualCortexGen,
    ProcedimientoLogico,
    ReglaNegocio,
    ResultadoAprendizaje,
    SesionUnidad,
)
from cortexgen.core.renderers import (
    render_conocimiento_kb_json,
    render_libro_publicable_md,
    render_plan_codigo_md,
    render_schema_json,
)
from cortexgen.core.validators import VERBOS_PROHIBIDOS
from cortexgen.evo.evaluator import CortexGenAdapter
from cortexgen.evo.splicer import preparar_cruce_frankenstein
from cortexgen.evo.store import EvoStore
from cortexgen.installer import construir_entrada_mcp, instalar_en_ides
import cortexgen.server as srv


def _cortex_cmd() -> list[str]:
    encontrado = shutil.which("cortexgen")
    if encontrado:
        return [encontrado]
    exe_dir = Path(sys.executable).resolve().parent
    candidato = exe_dir / ("cortexgen.exe" if sys.platform == "win32" else "cortexgen")
    if candidato.exists():
        return [str(candidato)]
    return [sys.executable, "-m", "cortexgen.cli"]


def _sesion_base(numero: int = 1, reglas: list[str] | None = None) -> SesionUnidad:
    return SesionUnidad(
        numero=numero,
        titulo="Partida Doble y Equilibrio Contable",
        modulo_o_unidad="Módulo 1: Contabilidad",
        modalidad="Presencial / Taller",
        duracion_total_min=60,
        metodologia_activa="Aprendizaje Basado en Tareas (TDL)",
        estrategias_resumen=["Preguntas Exploratorias", "Cuadro Comparativo", "Ticket de Salida"],
        resultados_aprendizaje=[
            ResultadoAprendizaje(dimension="saber", enunciado="Identificar cuentas de Activo, Pasivo y Patrimonio según plan contable."),
            ResultadoAprendizaje(dimension="saber_hacer", enunciado="Aplicar el principio de partida doble en asientos del Libro Diario."),
            ResultadoAprendizaje(dimension="saber_ser", enunciado="Cumplir con el cuadre exacto Debe igual Haber sin omitir respaldos."),
        ],
        materiales=["Comprobantes de ejemplo", "Plantilla de Libro Diario"],
        secuencia=[
            ActividadSecuencia(
                momento="inicio", subtitulo="Activación", minutos=12, estrategia="Preguntas Exploratorias",
                actividad_facilitador="Plantea pregunta sobre descuadres.", actividad_estudiante="Analiza impacto.",
                consigna_literal="¿Qué ocurre si un asiento no cuadra entre Debe y Haber?",
            ),
            ActividadSecuencia(
                momento="desarrollo", subtitulo="Clasificación y registro", minutos=35, estrategia="Cuadro Comparativo",
                actividad_facilitador="Modela naturaleza de cuentas y exige conclusión.", actividad_estudiante="Completa tabla.",
                consigna_literal="Clasifica las 5 cuentas y redacta la conclusión de saldo normal.",
            ),
            ActividadSecuencia(
                momento="cierre", subtitulo="Transferencia", minutos=13, estrategia="Ticket de Salida",
                actividad_facilitador="Aplica Ticket de Salida.", actividad_estudiante="Responde transferencia.",
                consigna_literal="¿Qué validación implementarías primero en un sistema contable?",
            ),
        ],
        nota_facilitador="Verificar siempre la igualdad Debe == Haber antes de mayorizar.",
        errores_frecuentes=["Invertir cargos y abonos en cuentas de Pasivo."],
        adaptacion_dua=["Entregar tarjeta de bolsillo con regla de signos por tipo de cuenta."],
        tipo_instrumento="rubrica_analitica",
        criterios_rubrica=[
            CriterioRubrica(
                criterio="Cuadre de partida doble",
                dimension="saber_hacer",
                destacado_4="Registra 100% de asientos con Debe == Haber.",
                logrado_3="Registra asientos con 1 error menor de glosa.",
                en_desarrollo_2="Presenta descuadre corregido con guía.",
                inicial_1="No logra cuadrar los asientos.",
            ),
        ],
        reglas_relacionadas=reglas or [],
    )


def test_recursos_kb_y_tools_registradas():
    async def _inspect():
        t = await srv.mcp.list_tools()
        r = await srv.mcp.list_resources()
        p = await srv.mcp.list_prompts()
        return t, r, p

    tools, resources, prompts = asyncio.run(_inspect())
    assert len(tools) == 13
    assert len(resources) == 6
    assert len(prompts) == 1
    assert len(list(KB_DIR.glob("*.md"))) == 6
    assert KB_DIR.is_relative_to(PACKAGE_DIR)
    assert SKILLS_DIR.is_relative_to(PACKAGE_DIR)
    assert (SKILLS_DIR / "cortexgen" / "SKILL.md").is_file()
    assert __version__ == "0.3.0"


@pytest.mark.parametrize("verbo", sorted(VERBOS_PROHIBIDOS))
def test_bloom_rechaza_todos_los_verbos_prohibidos(verbo: str):
    res = srv.validar_resultado_aprendizaje(
        f"{verbo.capitalize()} los principios contables básicos.",
        "saber",
    )
    assert res["valido"] is False


def test_bloom_conjugaciones_sin_falsos_positivos():
    assert srv.validar_resultado_aprendizaje("Comprende el balance general.", "saber")["valido"] is False
    assert srv.validar_resultado_aprendizaje("Valora la partida doble.", "saber_ser")["valido"] is False
    assert srv.validar_resultado_aprendizaje("Reconocer las cuentas del activo circulante.", "saber")["valido"] is True


def test_logica_dominio_valida_referencias_y_cobertura():
    with pytest.raises(ValidationError, match="regla inexistente"):
        LogicaDominio(
            dominio="Contabilidad",
            entidades=[EntidadDominio(nombre="Asiento", descripcion="Asiento diario", atributos=["fecha", "lineas"])],
            reglas_negocio=[ReglaNegocio(id="RN-01", nombre="Cuadre", condicion="Al guardar", accion="sum(debe)==sum(haber)")],
            procedimientos=[ProcedimientoLogico(
                id="PROC-01", nombre="Registrar", entradas=["lineas"], pasos=["Validar"], salidas=["ok"],
                reglas_aplicadas=["RN-99"],
            )],
            casos_prueba=[],
        )

    ld = LogicaDominio(
        dominio="Contabilidad",
        entidades=[EntidadDominio(nombre="Asiento", descripcion="Asiento diario", atributos=["fecha", "lineas"], invariantes=["sum(debe)==sum(haber)"])],
        reglas_negocio=[
            ReglaNegocio(id="RN-01", nombre="Cuadre", condicion="Al guardar", accion="sum(debe)==sum(haber)"),
            ReglaNegocio(id="RN-02", nombre="IVA", condicion="Venta afecta", accion="Aplicar [DATO REQUERIDO: tasa IVA]"),
        ],
        procedimientos=[ProcedimientoLogico(
            id="PROC-01", nombre="Registrar", entradas=["lineas"], pasos=["Validar"], salidas=["ok"],
            reglas_aplicadas=["RN-01", "RN-02"],
        )],
        casos_prueba=[
            CasoPruebaLogica(id="TC-01", descripcion="Cuadre ok", entrada="D=100,H=100", resultado_esperado="Aceptado", regla_id="RN-01"),
        ],
    )
    assert ld.cobertura_reglas_en_pruebas == 0.5
    assert any("tasa IVA" in d for d in ld.datos_requeridos_dominio)


def test_compuerta_fase_2_y_triada_ssot_manual(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    work = tmp_path / "w"
    out = tmp_path / "out"
    monkeypatch.setenv("CORTEXGEN_ALLOWED_ROOTS", str(tmp_path))

    ld = LogicaDominio(
        dominio="Contabilidad",
        entidades=[EntidadDominio(nombre="Asiento", descripcion="Registro diario", atributos=["debe", "haber"], invariantes=["debe == haber"])],
        reglas_negocio=[ReglaNegocio(id="RN-01", nombre="Cuadre", condicion="Al contabilizar", accion="Exigir debe == haber")],
        procedimientos=[ProcedimientoLogico(id="PROC-01", nombre="Contabilizar", entradas=["asiento"], pasos=["Sumar"], salidas=["folio"], reglas_aplicadas=["RN-01"])],
        casos_prueba=[CasoPruebaLogica(id="TC-01", descripcion="Descuadre rechazado", entrada="D=100,H=90", resultado_esperado="Error", regla_id="RN-01")],
    )
    f2 = srv.guardar_arquitectura_fase_2(
        titulo='Manual de "Contabilidad" Práctica',
        formato_pedagogico="libro_didactico",
        publico_objetivo="Contadores y agentes de desarrollo",
        modalidad_y_contexto="Autoestudio + software",
        competencia_terminal_saber="Identificar la ecuación patrimonial.",
        competencia_terminal_saber_hacer="Aplicar partida doble en asientos diarios.",
        competencia_terminal_saber_ser="Cumplir normas de registro sin omitir evidencia.",
        mapa_curricular=[
            ItemMapaCurricular(
                numero=1, titulo="Partida Doble", resultado_aprendizaje="Aplicar partida doble en asientos diarios.",
                metodologia_estrategia="TDL", instrumento_evaluacion="rubrica_analitica", duracion_min=60,
            ),
        ],
        logica_dominio=ld,
        directorio_trabajo=str(work),
    )
    assert f2["aprobada_fase_2"] is False

    sesion = _sesion_base(1, reglas=["RN-01"])
    with pytest.raises(Exception) as exc_info:
        srv.guardar_unidad_fase_3(unidad=sesion, directorio_trabajo=str(work))
    assert exc_info.value.__class__.__name__ == "ToolError"
    err_payload = json.loads(str(exc_info.value))
    assert err_payload["error"]["code"] == "PHASE2_NOT_APPROVED"
    assert "Fase 2 no aprobada" in err_payload["error"]["message"]

    srv.aprobar_arquitectura_fase_2(directorio_trabajo=str(work))
    srv.guardar_unidad_fase_3(unidad=sesion, directorio_trabajo=str(work))
    res = srv.exportar_triada_ssot(salida="todas", directorio_trabajo=str(work), directorio_destino=str(out))

    assert len(res["archivos_escritos"]) == 4
    libro = (out / "libro_publicable.md").read_text(encoding="utf-8")
    plan = (out / "Plan.md").read_text(encoding="utf-8")
    kb = json.loads((out / "conocimiento.kb.json").read_text(encoding="utf-8"))
    schema = json.loads((out / "conocimiento.schema.json").read_text(encoding="utf-8"))

    jsonschema.validate(kb, schema)
    assert 'title: "Manual de \\"Contabilidad\\" Práctica"' in libro
    assert "# Capítulo 01:" in libro
    assert "## 3. Reglas de Negocio Deterministas" in plan
    assert "`RN-01`" in plan
    assert "`TC-01`" in plan
    assert kb["trazabilidad"]["unidades_por_regla"]["RN-01"] == [1]
    assert srv.auditar_documento(libro, formato="libro_didactico")["aprobado"] is True


def test_ingesta_contabilidad_end_to_end(tmp_path: Path):
    ej_md = REPO_ROOT / "examples" / "contabilidad_partida_doble.md"
    info = ingerir_markdown(str(ej_md))
    assert info["total_secciones"] == 3
    assert len(info["reglas_candidatas"]) >= 4
    assert any("IVA" in d for d in info["datos_requeridos_detectados"])

    manual = compilar_desde_markdown(ej_md, formato="libro_didactico", duracion_unidad_min=60)
    kb = json.loads(render_conocimiento_kb_json(manual))
    schema = json.loads(render_schema_json())
    jsonschema.validate(kb, schema)

    plan_md = render_plan_codigo_md(manual)
    libro_md = render_libro_publicable_md(manual)
    assert "[DATO REQUERIDO: tasa de IVA local vigente]" in plan_md
    assert "Bloqueantes `[DATO REQUERIDO]`" in plan_md
    assert srv.auditar_documento(libro_md, formato="libro_didactico")["aprobado"] is True


def test_evo_map_elites_frankenstein(tmp_path: Path):
    db_path = tmp_path / "evo.db"
    store = EvoStore(db_path)

    # Candidato A: fuerte en pedagogía, débil en lógica de dominio
    cand_a = store.register_candidate(
        project="contabilidad",
        summary="Borrador A (gran libro humano, poca lógica formal)",
        artifact_text="A",
        metrics={
            "pedagogia_score": 0.95,
            "logica_dominio_score": 0.40,
            "cobertura_pruebas_score": 0.30,
        },
        passed_hard_gates=True,
    )
    # Candidato B: débil en pedagogía, fuerte en lógica de dominio y pruebas
    cand_b = store.register_candidate(
        project="contabilidad",
        summary="Borrador B (reglas y tests sólidos, libro rígido)",
        artifact_text="B",
        metrics={
            "pedagogia_score": 0.55,
            "logica_dominio_score": 0.98,
            "cobertura_pruebas_score": 1.00,
        },
        passed_hard_gates=True,
    )

    # SQLite en WAL y lectores en modo read-only que no crean archivos
    import sqlite3

    with sqlite3.connect(str(db_path)) as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"

    missing_db = tmp_path / "no_existe.db"
    ro_store = EvoStore(missing_db, create=False)
    assert ro_store.get_elites_board("contabilidad")["total_candidates"] == 0
    assert not missing_db.exists()

    # Genética: parent_ids inexistentes o métricas no finitas se rechazan
    with pytest.raises(ValueError, match="parent_ids inexistentes"):
        store.register_candidate("contabilidad", "x", "x", {"a": 1.0}, parent_ids=[999])
    with pytest.raises(ValueError, match="no finita"):
        store.register_candidate("contabilidad", "x", "x", {"a": float("nan")})

    board = store.get_elites_board("contabilidad")
    assert board["champions_by_dimension"]["pedagogia_score"]["candidate_id"] == cand_a["id"]
    assert board["champions_by_dimension"]["logica_dominio_score"]["candidate_id"] == cand_b["id"]

    cruce = preparar_cruce_frankenstein(store, "contabilidad", ["pedagogia_score", "logica_dominio_score"])
    assert cruce["listo_para_cruce"] is True
    assert cruce["es_hibrido_multipadre"] is True
    assert set(cruce["parent_ids"]) == {cand_a["id"], cand_b["id"]}
    assert "Frankenstein" in cruce["instruccion_cruce"]

    # Evaluador determinista en cascada sobre objeto real
    manual = compilar_desde_markdown(REPO_ROOT / "examples" / "contabilidad_partida_doble.md")
    ev = CortexGenAdapter().evaluate(manual)
    assert ev.passed_hard_gates is True
    assert ev.metrics["pedagogia_score"] > 0.8


def test_installer_seguro_con_archivo_vacio_y_preservando_otros_mcps(tmp_path: Path):
    home = tmp_path / "home"
    cfg_dir = home / ".gemini" / "config"
    cfg_dir.mkdir(parents=True)
    # Caso 1: archivo de 0 bytes
    cfg_file = cfg_dir / "mcp_config.json"
    cfg_file.write_text("", encoding="utf-8")

    res = instalar_en_ides(
        target="antigravity",
        home_override=home,
        command_override="C:\\fake\\cortexgen.exe",
    )
    assert res[0]["action"] == "install"
    data = json.loads(cfg_file.read_text(encoding="utf-8"))
    assert data["mcpServers"]["cortexgen"]["args"] == ["serve"]
    assert (cfg_dir / "skills" / "cortexgen" / "SKILL.md").exists()
    assert construir_entrada_mcp("uvx", ["cortexgen", "serve"]) == {
        "command": "uvx",
        "args": ["cortexgen", "serve"],
    }

    # Caso 2: preservar otro servidor existente al actualizar y desinstalar
    data["mcpServers"]["otro-servidor"] = {"command": "node", "args": ["srv.js"]}
    cfg_file.write_text(json.dumps(data), encoding="utf-8")

    instalar_en_ides(target="antigravity", uninstall=True, home_override=home)
    data_after = json.loads(cfg_file.read_text(encoding="utf-8"))
    assert "cortexgen" not in data_after["mcpServers"]
    assert data_after["mcpServers"]["otro-servidor"]["command"] == "node"
    assert not (cfg_dir / "skills" / "cortexgen").exists()

    # Caso 3: flags --command/--arg para registrar uvx cortexgen serve
    res_uvx = instalar_en_ides(
        target="cursor",
        dry_run=True,
        home_override=home,
        command_override="uvx",
        args_override=["cortexgen", "serve"],
    )
    assert res_uvx[0]["command"] == {"command": "uvx", "args": ["cortexgen", "serve"]}

    from cortexgen.cli import build_parser

    parsed = build_parser().parse_args(
        ["install", "--dry-run", "--target", "cursor", "--command", "uvx", "--arg", "cortexgen", "--arg", "serve"]
    )
    assert parsed.command == "install"
    assert parsed.command_override == "uvx"
    assert parsed.arg == ["cortexgen", "serve"]


def test_cli_run_evo_doctor_y_mcp_stdio(tmp_path: Path):
    cortex_cmd = _cortex_cmd()

    out_dir = tmp_path / "cli_out"
    db_path = tmp_path / "cli_evo.db"
    ej_md = REPO_ROOT / "examples" / "contabilidad_partida_doble.md"

    run_proc = subprocess.run(
        [
            *cortex_cmd, "run", str(ej_md),
            "--out", str(out_dir),
            "--evo-project", "contabilidad",
            "--db", str(db_path),
        ],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    run_json = json.loads(run_proc.stdout)
    assert len(run_json["archivos_escritos"]) == 4
    assert run_json["evo_registrado"]["candidate_id"] == 1

    evo_proc = subprocess.run(
        [*cortex_cmd, "evo", "contabilidad", "--db", str(db_path)],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    assert json.loads(evo_proc.stdout)["total_candidates"] == 1

    doc_proc = subprocess.run(
        [*cortex_cmd, "doctor"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    doc_json = json.loads(doc_proc.stdout)
    assert doc_json["status"] == "OK"
    assert doc_json["version"] == __version__
    assert doc_json["mcp_stdio_handshake"] == {"tools": 13, "resources": 6, "prompts": 1}

    async def _stdio_roundtrip():
        params = StdioServerParameters(command=cortex_cmd[0], args=[*cortex_cmd[1:], "serve"])
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                init = await session.initialize()
                assert init.server_info.name == "cortexgen"
                assert init.server_info.version == __version__
                assert init.instructions and "verificar_parametros_fase_1" in init.instructions

                tools_res = await session.list_tools()
                by_name = {t.name: t for t in tools_res.tools}
                assert len(by_name) == 13
                assert by_name["verificar_parametros_fase_1"].annotations.read_only_hint is True
                assert by_name["guardar_arquitectura_fase_2"].annotations.read_only_hint is False
                assert by_name["evo_registrar_candidato"].annotations.idempotent_hint is False
                assert all(t.annotations is not None and t.title for t in tools_res.tools)

                resources_res = await session.list_resources()
                assert len(resources_res.resources) == 6
                assert all(r.mime_type == "text/markdown" for r in resources_res.resources)
                bloom = await session.read_resource("kb://taxonomy/bloom")
                assert "Bloom" in bloom.contents[0].text and len(bloom.contents[0].text) > 500

                prompts_res = await session.list_prompts()
                assert len(prompts_res.prompts) == 1

                call_res = await session.call_tool(
                    "ingerir_fuente_markdown",
                    {"ruta_md": str(ej_md), "compilar_borrador": False},
                )
                assert call_res.is_error is False
                payload = json.loads(call_res.content[0].text)
                assert payload["total_secciones"] == 3

                # Error estructurado de dominio y confinamiento de rutas vía protocolo
                bad_res = await session.call_tool(
                    "ingerir_fuente_markdown",
                    {"ruta_md": str(tmp_path / "fuera.md")},
                )
                assert bad_res.is_error is True
                bad_text = bad_res.content[0].text
                assert '"code": "PATH_NOT_ALLOWED"' in bad_text
                assert '"details"' in bad_text

    asyncio.run(_stdio_roundtrip())


def test_metadatos_de_publicacion_mcp_y_pypi():
    server = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
    assert server["$schema"] == "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
    assert server["name"] == "io.github.foxblack98/cortexgen"
    assert server["version"] == __version__
    assert 1 <= len(server["description"]) <= 100
    assert server["repository"]["url"] == "https://github.com/Foxblack98/cortexgen"
    pkg = server["packages"][0]
    assert pkg["registryType"] == "pypi"
    assert pkg["identifier"] == "cortexgen"
    assert pkg["version"] == __version__
    assert pkg["runtimeHint"] == "uvx"
    assert pkg["transport"] == {"type": "stdio"}
    assert any(arg.get("value") == "serve" for arg in pkg["packageArguments"])

    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "\n<!-- mcp-name: io.github.foxblack98/cortexgen -->\n" in readme
    assert (REPO_ROOT / "glama.json").is_file()
    assert (REPO_ROOT / "Dockerfile").is_file()
    assert not (REPO_ROOT / "smithery.yaml").exists()


def test_endurecimiento_rutas_y_estado_corrupto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    permitido = tmp_path / "permitido"
    permitido.mkdir()
    monkeypatch.setenv("CORTEXGEN_ALLOWED_ROOTS", str(permitido))

    # Traversal fuera de raíces permitidas
    with pytest.raises(Exception) as exc_info:
        srv.exportar_triada_ssot(
            salida="todas",
            directorio_trabajo=str(permitido),
            directorio_destino=str(tmp_path / "fuera"),
        )
    assert json.loads(str(exc_info.value))["error"]["code"] == "PATH_NOT_ALLOWED"
    assert not (tmp_path / "fuera").exists()

    # Estado corrupto / versión no soportada / ausente
    estado_path = permitido / srv.STATE_FILENAME
    with pytest.raises(Exception) as exc_missing:
        srv.aprobar_arquitectura_fase_2(directorio_trabajo=str(permitido))
    assert json.loads(str(exc_missing.value))["error"]["code"] == "STATE_NOT_FOUND"

    estado_path.write_text("{no es json", encoding="utf-8")
    with pytest.raises(Exception) as exc_corrupt:
        srv.aprobar_arquitectura_fase_2(directorio_trabajo=str(permitido))
    assert json.loads(str(exc_corrupt.value))["error"]["code"] == "STATE_CORRUPT"

    estado_path.write_text(json.dumps({"schema_version": "1.0.0"}), encoding="utf-8")
    with pytest.raises(Exception) as exc_version:
        srv.aprobar_arquitectura_fase_2(directorio_trabajo=str(permitido))
    assert json.loads(str(exc_version.value))["error"]["code"] == "STATE_VERSION_UNSUPPORTED"

    # Markdown inválido: extensión y tamaño
    txt = permitido / "nota.txt"
    txt.write_text("hola", encoding="utf-8")
    with pytest.raises(Exception) as exc_tipo:
        srv.ingerir_fuente_markdown(ruta_md=str(txt))
    assert json.loads(str(exc_tipo.value))["error"]["code"] == "INVALID_FILE_TYPE"

    # Herramientas evo read-only no crean la BD
    db = permitido / "inexistente.db"
    board = srv.evo_tablero_elites(proyecto="demo", db_path=str(db))
    assert board["total_candidates"] == 0
    assert not db.exists()
    cruce = srv.evo_preparar_cruce(proyecto="demo", db_path=str(db))
    assert cruce["listo_para_cruce"] is False


def test_adapter_registry_y_cli_adapter_externo(tmp_path: Path):
    from cortexgen.evo.evaluator import EvaluationResult, ProjectAdapter
    from cortexgen.evo.registry import AdapterRegistry

    reg = AdapterRegistry()
    assert "cortexgen" in reg.list_adapters()
    assert "cli" in reg.list_adapters()

    class DummyAdapter(ProjectAdapter):
        def evaluate(self, artifact):
            return EvaluationResult(passed_hard_gates=True, metrics={"custom": 0.9}, overall_score=0.9)

    reg.register("dummy", lambda: DummyAdapter())
    assert reg.resolve("dummy").evaluate("x").overall_score == 0.9

    eval_script = tmp_path / "eval_ext.py"
    eval_script.write_text(
        'import json, sys; _ = sys.stdin.read(); print(json.dumps({"passed": True, "metrics": {"lint": 1.0, "tests": 0.8}}))',
        encoding="utf-8",
    )
    cli_adp = reg.resolve("cli", command=[sys.executable, str(eval_script)])
    res = cli_adp.evaluate({"codigo": "ok"})
    assert res.passed_hard_gates is True
    assert res.metrics == {"lint": 1.0, "tests": 0.8}
    assert res.overall_score == 0.9


def test_cortexgen_toml_y_html_imprimible_y_segundo_ejemplo(tmp_path: Path):
    from cortexgen.core.renderers import render_libro_html

    api_md = REPO_ROOT / "examples" / "onboarding_api_rest.md"
    manual_api = compilar_desde_markdown(api_md, formato="libro_didactico", duracion_unidad_min=60)
    kb = json.loads(render_conocimiento_kb_json(manual_api))
    schema = json.loads(render_schema_json())
    jsonschema.validate(kb, schema)
    assert any("requests por minuto" in d for d in manual_api.recolectar_todos_datos_requeridos())

    html_doc = render_libro_html(manual_api)
    assert "<!DOCTYPE html>" in html_doc
    assert "@media print" in html_doc
    assert "callout-dua" in html_doc
    assert "Onboarding de Ingeniería" in html_doc

    # Probar cortexgen.toml + precedencia CLI + --html + --pretty
    work = tmp_path / "proj"
    work.mkdir()
    fuente = work / "api.md"
    fuente.write_text(api_md.read_text(encoding="utf-8"), encoding="utf-8")
    out_cfg = work / "salida_toml"
    db_cfg = work / "evo_toml.db"
    (work / "cortexgen.toml").write_text(
        f'[cortexgen]\nformato = "manual_sesiones"\nduracion = 60\nout = "{out_cfg.as_posix()}"\nevo_project = "api_rest"\nevo_db = "{db_cfg.as_posix()}"\nhtml = true\n',
        encoding="utf-8",
    )

    cortex_cmd = _cortex_cmd()

    run_p = subprocess.run([*cortex_cmd, "run", str(fuente)], capture_output=True, text=True, encoding="utf-8", check=True)
    run_data = json.loads(run_p.stdout)
    assert run_data["config_aplicada"].endswith("cortexgen.toml")
    assert (out_cfg / "libro_publicable.html").exists()

    evo_pretty = subprocess.run(
        [*cortex_cmd, "evo", "api_rest", "--db", str(db_cfg), "--pretty"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    assert "CortexGen MAP-Elites" in evo_pretty.stdout

    doc_pretty = subprocess.run(
        [*cortex_cmd, "doctor", "--pretty"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    assert "Doctor [OK]" in doc_pretty.stdout

