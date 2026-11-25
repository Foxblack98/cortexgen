"""Servidor MCP oficial de CortexGen (stdio): 6 resources, 13 tools y 1 prompt."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any, Literal

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:  # Compatibilidad con mcp<2
    from mcp.server.fastmcp import FastMCP as MCPServer
from pydantic import BaseModel, Field

from cortexgen import KB_DIR
from cortexgen.core.ingest import compilar_desde_markdown, ingerir_markdown
from cortexgen.core.models import (
    EstadoCortexGen,
    FormatoPedagogico,
    FormatosSalida,
    ItemMapaCurricular,
    LogicaDominio,
    ManualCortexGen,
    SesionUnidad,
)
from cortexgen.core.renderers import (
    render_arquitectura_fase_2,
    render_conocimiento_kb_json,
    render_libro_html,
    render_libro_publicable_md,
    render_plan_codigo_md,
    render_schema_json,
)
from cortexgen.core.validators import (
    detectar_verbos_prohibidos,
    extraer_datos_requeridos,
    normalizar_texto,
    validar_alcance_metodologia,
    validar_cronograma,
    validar_metodologia_o_estrategia,
    validar_ra,
)
from cortexgen.evo.evaluator import CortexGenAdapter
from cortexgen.evo.splicer import preparar_cruce_frankenstein
from cortexgen.evo.store import EvoStore

mcp = MCPServer("cortexgen")
STATE_FILENAME = ".cortexgen_estado.json"
DEFAULT_EVO_DB = ".cortexgen_evo.db"


def _leer_kb(nombre_archivo: str) -> str:
    ruta = KB_DIR / nombre_archivo
    if not ruta.exists():
        return f"[DATO REQUERIDO: falta el archivo {ruta} en la base de conocimiento]"
    return ruta.read_text(encoding="utf-8")


# --- 1. RESOURCES (6) ---


@mcp.resource("kb://system/prompt")
def recurso_system_prompt() -> str:
    """Reglas anti-alucinación, flujo obligatorio en 3 fases y auditoría silenciosa."""
    return _leer_kb("00_system_prompt.md")


@mcp.resource("kb://catalog/methodologies")
def recurso_metodologias() -> str:
    """Catálogo cerrado de competencias, 7 metodologías y 11 estrategias."""
    return _leer_kb("01_catalogo_metodologias_limpio.md")


@mcp.resource("kb://taxonomy/bloom")
def recurso_bloom() -> str:
    """Fórmula de resultados de aprendizaje, verbos observables y lista negra."""
    return _leer_kb("02_taxonomia_bloom_y_competencias.md")


@mcp.resource("kb://heuristics/timing")
def recurso_tiempos() -> str:
    """Distribución porcentual, pisos/techos por estrategia y tiempos ocultos."""
    return _leer_kb("03_heuristica_tiempos_reales.md")


@mcp.resource("kb://templates/evaluation")
def recurso_evaluacion() -> str:
    """Plantillas oficiales: Rúbrica analítica, Lista de cotejo, Coevaluación y Ticket de salida."""
    return _leer_kb("04_plantillas_evaluacion.md")


@mcp.resource("kb://examples/golden-session")
def recurso_golden_sample() -> str:
    """Estándar de referencia (Golden Sample) para fichas de sesión."""
    return _leer_kb("05_ejemplo_maestro_sesion.md")


# --- 2. MODELOS DE ENTRADA ---


class ActividadCronometrada(BaseModel):
    nombre: str = Field(..., description="Nombre de la actividad o etapa")
    momento: Literal["inicio", "desarrollo", "cierre"]
    estrategia: str = Field(..., description="Estrategia del catálogo o etapa auxiliar")
    minutos: int = Field(..., gt=0)


# --- 3. TOOLS DE INGESTA, PEDAGOGÍA Y COMPILACIÓN SSOT (10) ---


@mcp.tool()
def ingerir_fuente_markdown(
    ruta_md: str,
    compilar_borrador: bool = False,
    formato: FormatoPedagogico = "libro_didactico",
    duracion_unidad_min: int = 60,
    directorio_destino: str | None = None,
) -> dict[str, Any]:
    """
    Lee un archivo .md crudo del usuario (ej. contabilidad.md), extrae estructura, reglas candidatas y
    etiquetas [DATO REQUERIDO]. Opcionalmente compila directamente las 3 salidas SSOT en CPU ($0).
    """
    analisis = ingerir_markdown(ruta_md, es_archivo=True)
    if not compilar_borrador:
        return analisis

    manual = compilar_desde_markdown(ruta_md, formato=formato, duracion_unidad_min=duracion_unidad_min)
    salida_export = exportar_triada_ssot(
        salida="todas",
        directorio_destino=directorio_destino,
        manual=manual,
    )
    return {
        "ingesta": {
            "titulo": analisis["titulo"],
            "total_secciones": analisis["total_secciones"],
            "reglas_detectadas": len(analisis["reglas_candidatas"]),
            "datos_requeridos": analisis["datos_requeridos_detectados"],
        },
        "compilacion": salida_export,
    }


@mcp.tool()
def verificar_parametros_fase_1(
    formato_entregable: str | None = None,
    tema_y_alcance: str | None = None,
    publico_objetivo: str | None = None,
    extension_carga_horaria: str | None = None,
    modalidad_y_contexto: str | None = None,
) -> dict[str, Any]:
    """Compuerta de Diagnóstico (Fase 1): verifica los 5 parámetros mínimos antes de Fase 2."""
    campos = {
        "1. Formato del entregable (Manual, Libro didáctico o Guía práctica)": formato_entregable,
        "2. Tema y alcance disciplinar (materia o archivo .md fuente)": tema_y_alcance,
        "3. Público objetivo (personas + agentes/máquinas consumidoras)": publico_objetivo,
        "4. Extensión o carga horaria (capítulos/sesiones y duración)": extension_carga_horaria,
        "5. Modalidad y contexto (autoestudio, presencial, taller o software)": modalidad_y_contexto,
    }
    faltantes = [k for k, v in campos.items() if not v or not str(v).strip()]
    return {
        "aprobado_para_fase_2": len(faltantes) == 0,
        "faltantes": faltantes,
        "instruccion": (
            "Fase 1 aprobada. Avanza a Fase 2 con `guardar_arquitectura_fase_2`."
            if not faltantes
            else "BLOQUEADO. Detente y solicita únicamente los datos faltantes en una lista numerada breve."
        ),
    }


@mcp.tool()
def validar_resultado_aprendizaje(
    texto_ra: str,
    dimension: Literal["saber", "saber_hacer", "saber_ser"],
) -> dict[str, Any]:
    """Valida un Resultado de Aprendizaje contra Bloom y los 14 verbos prohibidos (incluye conjugaciones)."""
    return validar_ra(texto_ra, dimension)


@mcp.tool()
def validar_tiempos_sesion(
    duracion_total_min: int,
    actividades: list[ActividadCronometrada],
    cantidad_grupos: int = 0,
    grupos_exponen: int = 0,
    metodologia_activa: str | None = None,
    total_sesiones_plan: int = 1,
) -> dict[str, Any]:
    """Valida suma exacta al minuto, porcentajes, límites por estrategia, tiempos ocultos y alcance."""
    acts_dict = [a.model_dump() for a in actividades]
    resultado = validar_cronograma(
        duracion_total_min=duracion_total_min,
        actividades=acts_dict,
        cantidad_grupos=cantidad_grupos,
        grupos_exponen=grupos_exponen,
    )
    if metodologia_activa:
        alc = validar_alcance_metodologia(metodologia_activa, total_sesiones=total_sesiones_plan)
        if alc["errores"]:
            resultado["errores"].extend(alc["errores"])
            resultado["valido"] = False
        if alc.get("advertencia_externa"):
            resultado["advertencias"].append(alc["advertencia_externa"])
        resultado["alcance_metodologia"] = alc
    return resultado


@mcp.tool()
def guardar_arquitectura_fase_2(
    titulo: str,
    formato_pedagogico: FormatoPedagogico,
    publico_objetivo: str,
    modalidad_y_contexto: str,
    competencia_terminal_saber: str,
    competencia_terminal_saber_hacer: str,
    competencia_terminal_saber_ser: str,
    mapa_curricular: list[ItemMapaCurricular],
    logica_dominio: LogicaDominio | None = None,
    fuente_md: str | None = None,
    directorio_trabajo: str = ".",
) -> dict[str, Any]:
    """Fase 2: valida RAs, metodologías/estrategias y LogicaDominio, y pausa esperando aprobación."""
    for dim, txt in (
        ("saber", competencia_terminal_saber),
        ("saber_hacer", competencia_terminal_saber_hacer),
        ("saber_ser", competencia_terminal_saber_ser),
    ):
        res_ra = validar_ra(txt, dim)
        if not res_ra["valido"]:
            raise ValueError(f"Competencia terminal '{dim}' inválida: {'; '.join(res_ra['errores'])}")

    total_sesiones = len(mapa_curricular)
    advertencias: list[str] = []
    for item in mapa_curricular:
        alc = validar_metodologia_o_estrategia(item.metodologia_estrategia, total_sesiones=total_sesiones)
        if alc["errores"]:
            raise ValueError(f"Unidad {item.numero}: {'; '.join(alc['errores'])}")
        if alc.get("advertencia_externa"):
            advertencias.append(f"Unidad {item.numero}: {alc['advertencia_externa']}")

    estado = EstadoCortexGen(
        titulo=titulo,
        formato_pedagogico=formato_pedagogico,
        publico_objetivo=publico_objetivo,
        modalidad_y_contexto=modalidad_y_contexto,
        competencia_terminal_saber=competencia_terminal_saber,
        competencia_terminal_saber_hacer=competencia_terminal_saber_hacer,
        competencia_terminal_saber_ser=competencia_terminal_saber_ser,
        fuente_md=fuente_md,
        logica_dominio=logica_dominio,
        mapa_curricular=sorted(mapa_curricular, key=lambda x: x.numero),
        aprobada_fase_2=False,
        sesiones=[],
    )

    ruta_estado = Path(directorio_trabajo) / STATE_FILENAME
    ruta_estado.parent.mkdir(parents=True, exist_ok=True)
    ruta_estado.write_text(estado.model_dump_json(indent=2), encoding="utf-8")

    return {
        "fase": "fase_2_arquitectura",
        "estado_guardado_en": str(ruta_estado),
        "aprobada_fase_2": False,
        "total_unidades": total_sesiones,
        "advertencias": advertencias,
        "arquitectura_markdown": render_arquitectura_fase_2(estado),
        "mensaje_pausa": (
            "Arquitectura Fase 2 lista y bloqueada. Solicita confirmación del usuario y ejecuta "
            "`aprobar_arquitectura_fase_2` antes de redactar Fase 3."
        ),
    }


@mcp.tool()
def aprobar_arquitectura_fase_2(directorio_trabajo: str = ".") -> dict[str, Any]:
    """Compuerta explícita Fase 2 -> Fase 3: habilita la redacción modular en `.cortexgen_estado.json`."""
    ruta_estado = Path(directorio_trabajo) / STATE_FILENAME
    if not ruta_estado.exists():
        raise FileNotFoundError(f"No existe '{ruta_estado}'. Ejecuta primero `guardar_arquitectura_fase_2`.")
    estado = EstadoCortexGen.model_validate_json(ruta_estado.read_text(encoding="utf-8"))
    estado.aprobada_fase_2 = True
    ruta_estado.write_text(estado.model_dump_json(indent=2), encoding="utf-8")
    return {
        "aprobada_fase_2": True,
        "estado_guardado_en": str(ruta_estado),
        "siguiente_paso": "Fase 3 habilitada. Redacta la Unidad 1 con `guardar_unidad_fase_3`.",
    }


@mcp.tool()
def guardar_unidad_fase_3(
    unidad: SesionUnidad,
    directorio_trabajo: str = ".",
    confirmacion_usuario_fase_2: bool = False,
) -> dict[str, Any]:
    """Fase 3: valida, audita y persiste UNA sola unidad/capítulo por turno en `.cortexgen_estado.json`."""
    ruta_estado = Path(directorio_trabajo) / STATE_FILENAME
    if not ruta_estado.exists():
        raise FileNotFoundError(f"No existe '{ruta_estado}'. Ejecuta primero `guardar_arquitectura_fase_2`.")

    unidad = SesionUnidad.model_validate(unidad.model_dump())
    estado = EstadoCortexGen.model_validate_json(ruta_estado.read_text(encoding="utf-8"))
    if not estado.aprobada_fase_2:
        if confirmacion_usuario_fase_2:
            estado.aprobada_fase_2 = True
        else:
            raise ValueError(
                "Fase 2 no aprobada aún. Solicita confirmación explícita del usuario y ejecuta "
                "`aprobar_arquitectura_fase_2` (o pasa `confirmacion_usuario_fase_2=True`)."
            )

    total_sesiones = len(estado.mapa_curricular)
    alc = validar_alcance_metodologia(unidad.metodologia_activa, total_sesiones=total_sesiones)
    if alc["errores"]:
        raise ValueError(f"Unidad {unidad.numero}: {'; '.join(alc['errores'])}")

    sesiones_filtradas = [s for s in estado.sesiones if s.numero != unidad.numero]
    sesiones_filtradas.append(unidad)
    estado.sesiones = sorted(sesiones_filtradas, key=lambda s: s.numero)
    ruta_estado.write_text(estado.model_dump_json(indent=2), encoding="utf-8")

    cierre = f"--- [Unidad {unidad.numero} completada. Indica ajustes o confirma para generar la Unidad {unidad.numero + 1}]"
    return {
        "fase": "fase_3_unidad",
        "unidad_numero": unidad.numero,
        "unidades_completadas": len(estado.sesiones),
        "unidades_totales_mapa": total_sesiones,
        "datos_requeridos_pendientes": unidad.datos_requeridos_pendientes,
        "advertencias_auditoria": unidad.advertencias_auditoria,
        "estado_guardado_en": str(ruta_estado),
        "linea_cierre_obligatoria": cierre,
    }


@mcp.tool()
def exportar_triada_ssot(
    salida: FormatosSalida = "todas",
    directorio_trabajo: str = ".",
    directorio_destino: str | None = None,
    manual: ManualCortexGen | None = None,
    incluir_html: bool = False,
) -> dict[str, Any]:
    """
    Compila la Tríada SSOT sincronizada para las 3 audiencias:
      - Persona: `libro_publicable.md` (y opcionalmente `libro_publicable.html` imprimible)
      - LLM de código: `Plan.md`
      - Máquina: `conocimiento.kb.json` + `conocimiento.schema.json`
    """
    if manual is None:
        ruta_estado = Path(directorio_trabajo) / STATE_FILENAME
        if not ruta_estado.exists():
            raise FileNotFoundError(f"No se proporcionó `manual` ni existe '{ruta_estado}'.")
        estado = EstadoCortexGen.model_validate_json(ruta_estado.read_text(encoding="utf-8"))
        manual_obj = ManualCortexGen.desde_estado(estado)
    else:
        manual_obj = ManualCortexGen.model_validate(manual.model_dump())

    resultados: dict[str, str] = {}
    if salida in ("libro_publicable", "todas"):
        resultados["libro_publicable.md"] = render_libro_publicable_md(manual_obj)
        if incluir_html:
            resultados["libro_publicable.html"] = render_libro_html(manual_obj)
    if salida in ("plan_codigo", "todas"):
        resultados["Plan.md"] = render_plan_codigo_md(manual_obj)
    if salida in ("conocimiento_kb", "todas"):
        resultados["conocimiento.kb.json"] = render_conocimiento_kb_json(manual_obj)
        resultados["conocimiento.schema.json"] = render_schema_json()

    archivos_escritos: list[str] = []
    if directorio_destino:
        base = Path(directorio_destino)
        base.mkdir(parents=True, exist_ok=True)
        for nombre, contenido in resultados.items():
            ruta = base / nombre
            ruta.write_text(contenido, encoding="utf-8")
            archivos_escritos.append(str(ruta))

    return {
        "validado": True,
        "total_sesiones": len(manual_obj.sesiones),
        "resumen_operativo": manual_obj.calcular_resumen_operativo().model_dump(),
        "archivos_escritos": archivos_escritos,
        "contenidos": {} if directorio_destino else resultados,
    }


@mcp.tool()
def auditar_documento(
    markdown_documento: str,
    formato: FormatoPedagogico = "manual_sesiones",
) -> dict[str, Any]:
    """Audita documentos multi-sesión o libro didáctico contra Bloom, secciones y [DATO REQUERIDO]."""
    norm = normalizar_texto(markdown_documento)
    if formato == "libro_didactico":
        requeridos = [
            ("propositos de aprendizaje", "Propósitos de Aprendizaje del Capítulo"),
            ("saber", "Dimensión: Saber"),
            ("saber hacer", "Dimensión: Saber hacer"),
            ("saber ser", "Dimensión: Saber ser"),
            ("activacion y situacion problema inicial", "1. Activación y Situación Problema Inicial"),
            ("desarrollo conceptual", "2. Desarrollo Conceptual, Modelado y Práctica"),
            ("sintesis, autoevaluacion y ejercicios de transferencia", "3. Síntesis, Autoevaluación y Transferencia"),
            ("nota para el facilitador", "Caja: Nota para el facilitador"),
            ("errores frecuentes", "Caja: Errores frecuentes"),
            ("adaptacion dua", "Caja: Adaptación DUA"),
            ("instrumento de evaluacion", "4. Instrumento de Evaluación"),
        ]
    else:
        requeridos = [
            ("ficha tecnica", "1. Ficha Técnica de la Sesión"),
            ("saber", "Resultado de Aprendizaje: Saber"),
            ("saber hacer", "Resultado de Aprendizaje: Saber hacer"),
            ("saber ser", "Resultado de Aprendizaje: Saber ser"),
            ("materiales", "2. Lista de Materiales e Insumos"),
            ("secuencia didactica", "3. Secuencia Didáctica"),
            ("guion operativo", "4. Guion Operativo Paso a Paso"),
            ("nota para el facilitador", "Caja: Nota para el facilitador"),
            ("errores frecuentes", "Caja: Errores frecuentes"),
            ("adaptacion dua", "Caja: Adaptación DUA"),
            ("instrumento de evaluacion", "5. Instrumento de Evaluación"),
        ]
    faltantes = [etiqueta for patron, etiqueta in requeridos if patron not in norm]

    prohibidos_set: set[str] = set()
    patron_bloques = re.compile(
        r"(?:resultados|prop[oó]sitos) de aprendizaje.*?(?=^##\s*(?:1\.|2\.|3\.)|\Z)",
        re.IGNORECASE | re.DOTALL | re.MULTILINE,
    )
    for match in patron_bloques.finditer(markdown_documento):
        ra_norm = re.sub(r"[*_`]+", "", normalizar_texto(match.group(0)))
        ra_limpio = re.sub(r"\bsaber(?:\s+hacer|\s+ser)?(?:\s*\([^)]*\))?\s*:", " ", ra_norm)
        prohibidos_set.update(detectar_verbos_prohibidos(ra_limpio))

    return {
        "aprobado": len(faltantes) == 0 and len(prohibidos_set) == 0,
        "elementos_faltantes": faltantes,
        "verbos_prohibidos_en_ra": sorted(prohibidos_set),
        "datos_requeridos_detectados": extraer_datos_requeridos(markdown_documento),
    }


@mcp.tool()
def obtener_esquema_lenguaje_maquina() -> str:
    """Devuelve el JSON Schema Draft 2020-12 oficial de `ManualCortexGen`."""
    return render_schema_json()


# --- 4. TOOLS EVOLUTIVAS TRANSVERSALES "FRANKENSTEIN" (3) ---


@mcp.tool()
def evo_registrar_candidato(
    proyecto: str,
    resumen: str,
    artefacto_texto: str,
    metricas: dict[str, float] | None = None,
    evaluar_como_cortexgen: bool = False,
    parent_ids: list[int] | None = None,
    notas: str = "",
    db_path: str = DEFAULT_EVO_DB,
) -> dict[str, Any]:
    """
    Registra un candidato en el almacén MAP-Elites (SQLite).
    Si `evaluar_como_cortexgen=True`, ejecuta primero la cascada determinista sobre `artefacto_texto` JSON.
    """
    passed = True
    eval_info: dict[str, Any] | None = None
    metricas_finales = dict(metricas or {})

    if evaluar_como_cortexgen:
        res = CortexGenAdapter().evaluate(artefacto_texto)
        passed = res.passed_hard_gates
        metricas_finales = res.metrics
        eval_info = res.model_dump()

    store = EvoStore(db_path)
    reg = store.register_candidate(
        project=proyecto,
        summary=resumen,
        artifact_text=artefacto_texto,
        metrics=metricas_finales,
        passed_hard_gates=passed,
        parent_ids=parent_ids,
        notes=notas,
    )
    return {"candidato": reg, "evaluacion": eval_info}


@mcp.tool()
def evo_tablero_elites(proyecto: str, db_path: str = DEFAULT_EVO_DB) -> dict[str, Any]:
    """Muestra el tablero MAP-Elites con el campeón por cada dimensión y el mejor global."""
    return EvoStore(db_path).get_elites_board(proyecto)


@mcp.tool()
def evo_preparar_cruce(
    proyecto: str,
    dimensiones_objetivo: list[str] | None = None,
    db_path: str = DEFAULT_EVO_DB,
) -> dict[str, Any]:
    """Prepara una instrucción de cruce multipadre ('Frankenstein') combinando los mejores nichos."""
    return preparar_cruce_frankenstein(EvoStore(db_path), proyecto, dimensiones_objetivo)


# --- 5. PROMPT DEL SISTEMA (1) ---


@mcp.prompt()
def cortexgen_flujo() -> str:
    """Activa el flujo SSOT de CortexGen (1 fuente .md -> Persona + LLM Código + Máquina + MAP-Elites)."""
    return (
        "Actúa con el flujo determinista de CortexGen.\n"
        "1. Si el usuario entrega un .md crudo, analízalo con `ingerir_fuente_markdown`.\n"
        "2. FASE 1: Llama a `verificar_parametros_fase_1`. Si falta alguno, detente.\n"
        "3. FASE 2: Diseña Mapa Curricular + LogicaDominio con `guardar_arquitectura_fase_2`, pausa y aprueba con `aprobar_arquitectura_fase_2`.\n"
        "4. FASE 3: Redacta unidad por unidad con `guardar_unidad_fase_3` validando Bloom y tiempos.\n"
        "5. Compila las 3 salidas (`libro_publicable.md`, `Plan.md`, `conocimiento.kb.json` + schema) con `exportar_triada_ssot`.\n"
        "6. Para mejorar borradores combinando fortalezas, registra variantes con `evo_registrar_candidato` y cruza campeones con `evo_preparar_cruce`."
    )


def run_server() -> None:
    """Arranca el servidor MCP por stdio."""
    mcp.run()


if __name__ == "__main__":
    run_server()
