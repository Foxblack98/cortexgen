"""Ingestor determinista de fuentes Markdown crudas hacia LogicaDominio y ManualCortexGen."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from cortexgen.core.models import (
    ActividadSecuencia,
    CasoPruebaLogica,
    CriterioRubrica,
    EntidadDominio,
    FormatoPedagogico,
    ItemCotejo,
    LogicaDominio,
    ManualCortexGen,
    ProcedimientoLogico,
    ReglaNegocio,
    ResultadoAprendizaje,
    SesionUnidad,
)
from cortexgen.core.validators import (
    detectar_verbos_prohibidos,
    extraer_datos_requeridos,
    normalizar_texto,
)

_RE_REGLA_CUE = re.compile(
    r"^(?:si\s+|cuando\s+|todo\s+|toda\s+|nunca\s+|siempre\s+|regla\b|invariante\b|debe\b)",
    re.IGNORECASE,
)


def _sanear_verbo_objetivo(texto: str, verbo_fallback: str) -> str:
    """Garantiza que una frase comience con verbo observable y no contenga verbos prohibidos."""
    limpio = re.sub(r"\s+", " ", texto).strip(" .:-")
    if not limpio:
        return f"{verbo_fallback} los procedimientos operativos del dominio según criterios técnicos."
    norm = normalizar_texto(limpio)
    if detectar_verbos_prohibidos(norm):
        return f"{verbo_fallback} {limpio[:90]} aplicando criterios verificables del dominio."
    return f"{verbo_fallback} {limpio[0].lower() + limpio[1:]}" if len(limpio) > 1 else f"{verbo_fallback} {limpio}"


def ingerir_markdown(ruta_o_texto: str, es_archivo: bool = True) -> dict[str, Any]:
    """Analiza un .md crudo del usuario extrayendo título, secciones, reglas candidatas, pasos y vacíos."""
    if es_archivo:
        ruta = Path(ruta_o_texto)
        if not ruta.exists():
            raise FileNotFoundError(f"No existe el archivo Markdown: '{ruta}'.")
        texto = ruta.read_text(encoding="utf-8")
        origen = str(ruta)
    else:
        texto = ruta_o_texto
        origen = "<texto-inline>"

    titulo = "Dominio sin título"
    secciones: list[dict[str, Any]] = []
    actual: dict[str, Any] | None = None
    en_bloque_codigo = False

    for linea in texto.splitlines():
        stripped = linea.strip()
        if stripped.startswith("```"):
            en_bloque_codigo = not en_bloque_codigo
            continue
        if en_bloque_codigo:
            if actual is not None and stripped:
                actual["formulas_o_codigo"].append(stripped)
            continue

        if stripped.startswith("# ") and titulo == "Dominio sin título":
            titulo = stripped[2:].strip()
            continue

        if stripped.startswith("## ") or stripped.startswith("### "):
            nivel = 2 if stripped.startswith("## ") else 3
            nombre_sec = stripped.lstrip("#").strip()
            actual = {
                "nivel": nivel,
                "titulo": nombre_sec,
                "items": [],
                "parrafos": [],
                "reglas_detectadas": [],
                "pasos_detectados": [],
                "formulas_o_codigo": [],
            }
            secciones.append(actual)
            continue

        if not stripped:
            continue

        if actual is None:
            actual = {
                "nivel": 2,
                "titulo": "Introducción",
                "items": [],
                "parrafos": [],
                "reglas_detectadas": [],
                "pasos_detectados": [],
                "formulas_o_codigo": [],
            }
            secciones.append(actual)

        m_bullet = re.match(r"^[-*]\s+(.+)$", stripped)
        m_num = re.match(r"^\d+[.)]\s+(.+)$", stripped)
        if m_num:
            paso = m_num.group(1).strip()
            actual["pasos_detectados"].append(paso)
            actual["items"].append(paso)
        elif m_bullet:
            item = m_bullet.group(1).strip()
            actual["items"].append(item)
            if _RE_REGLA_CUE.search(normalizar_texto(item)) or "==" in item or "=" in item:
                actual["reglas_detectadas"].append(item)
        else:
            actual["parrafos"].append(stripped)
            if _RE_REGLA_CUE.search(normalizar_texto(stripped)):
                actual["reglas_detectadas"].append(stripped)

    datos_requeridos = extraer_datos_requeridos(texto)
    todas_reglas = [r for s in secciones for r in s["reglas_detectadas"]]
    todos_pasos = [p for s in secciones for p in s["pasos_detectados"]]

    return {
        "origen": origen,
        "titulo": titulo,
        "total_secciones": len(secciones),
        "secciones": secciones,
        "reglas_candidatas": todas_reglas,
        "pasos_candidatos": todos_pasos,
        "datos_requeridos_detectados": datos_requeridos,
        "advertencias_ingesta": (
            ["No se detectaron reglas condicionales explícitas; revisar [DATO REQUERIDO]."]
            if not todas_reglas
            else []
        ),
    }


def _construir_logica_desde_ingesta(info: dict[str, Any]) -> LogicaDominio:
    dominio = info["titulo"]
    secciones = info["secciones"]

    entidades: list[EntidadDominio] = []
    reglas: list[ReglaNegocio] = []
    procedimientos: list[ProcedimientoLogico] = []
    casos_prueba: list[CasoPruebaLogica] = []

    for sec in secciones:
        titulo_sec = sec["titulo"]
        atributos = sec["items"][:6] or sec["parrafos"][:3] or [f"[DATO REQUERIDO: atributos de {titulo_sec}]"]
        invariantes = [
            r for r in sec["reglas_detectadas"]
            if any(k in normalizar_texto(r) for k in ("debe", "siempre", "nunca", "==", "igual", "invariante"))
        ][:3]
        entidades.append(
            EntidadDominio(
                nombre=re.sub(r"[^A-Za-z0-9ÁÉÍÓÚÑáéíóúñ]+", "_", titulo_sec).strip("_") or "Concepto",
                descripcion=(sec["parrafos"][0] if sec["parrafos"] else f"Bloque conceptual sobre {titulo_sec}."),
                atributos=atributos,
                invariantes=invariantes,
            )
        )

    reglas_raw = info["reglas_candidatas"]
    if not reglas_raw:
        reglas_raw = [f"Si se procesa {dominio}, entonces validar [DATO REQUERIDO: regla de validación principal]."]

    for idx, raw in enumerate(reglas_raw, start=1):
        rid = f"RN-{idx:02d}"
        m_si = re.search(r"si\s+(.+?)(?:,|entonces|->)\s*(.+)$", raw, re.IGNORECASE)
        if m_si:
            cond, acc = m_si.group(1).strip(), m_si.group(2).strip()
        else:
            cond = f"Se ejecuta operación en {dominio}"
            acc = raw
        reglas.append(
            ReglaNegocio(
                id=rid,
                nombre=f"Regla operativa {idx}",
                condicion=cond,
                accion=acc,
                excepciones=[f"Si falta un parámetro obligatorio, emitir [DATO REQUERIDO] y detener validación de {rid}."],
            )
        )

    pasos_global = info["pasos_candidatos"] or [
        f"Recibir entradas estructuradas para {dominio}.",
        "Validar invariantes y reglas de negocio aplicables.",
        "Emitir salida verificable y registrar evidencia.",
    ]
    procedimientos.append(
        ProcedimientoLogico(
            id="PROC-01",
            nombre=f"Flujo determinista principal de {dominio}",
            entradas=[f"Datos de entrada de {e.nombre}" for e in entidades[:3]],
            pasos=pasos_global,
            salidas=[f"Resultado validado conforme a {', '.join(r.id for r in reglas)}"],
            reglas_aplicadas=[r.id for r in reglas],
        )
    )

    for idx, r in enumerate(reglas, start=1):
        casos_prueba.append(
            CasoPruebaLogica(
                id=f"TC-{idx:02d}",
                descripcion=f"Verificar cumplimiento de {r.id}: {r.nombre}",
                entrada=f"Caso válido bajo condición: {r.condicion}",
                resultado_esperado=f"Se cumple acción: {r.accion}",
                regla_id=r.id,
            )
        )

    return LogicaDominio(
        dominio=dominio,
        entidades=entidades,
        reglas_negocio=reglas,
        procedimientos=procedimientos,
        casos_prueba=casos_prueba,
    )


def compilar_desde_markdown(
    ruta_md: Path | str,
    formato: FormatoPedagogico = "libro_didactico",
    duracion_unidad_min: int = 60,
) -> ManualCortexGen:
    """Transforma un archivo .md crudo en un ManualCortexGen completo validado por SSOT."""
    info = ingerir_markdown(str(ruta_md), es_archivo=True)
    logica = _construir_logica_desde_ingesta(info)
    secciones = info["secciones"] or [{"titulo": info["titulo"], "items": ["Concepto base"], "parrafos": []}]

    # Seleccionar metodología compatible con el número de unidades/capítulos
    n_unid = len(secciones)
    metodologia = "Aprendizaje Basado en Tareas (TDL)" if formato == "libro_didactico" else "Aprendizaje Colaborativo"
    if duracion_unidad_min < 45:
        duracion_unidad_min = 60

    sesiones: list[SesionUnidad] = []
    reglas_ids = [r.id for r in logica.reglas_negocio]

    for idx, sec in enumerate(secciones, start=1):
        t_sec = sec["titulo"]
        regla_asoc = [reglas_ids[(idx - 1) % len(reglas_ids)]] if reglas_ids else []
        m_ini = max(10, round(duracion_unidad_min * 0.20))
        m_cie = max(10, round(duracion_unidad_min * 0.20))
        m_des = duracion_unidad_min - m_ini - m_cie
        # Cuadrar límites de estrategia: Preguntas Exploratorias [10-20], Trabajo en grupo / Cuadro Comparativo [20-35]
        estrategia_des = "Cuadro Comparativo" if 20 <= m_des <= 35 else "Trabajo en grupo"

        insumos = sec["items"][:4] or [f"Texto fuente de {t_sec}"]
        criterio_regla = next((r for r in logica.reglas_negocio if r.id in regla_asoc), logica.reglas_negocio[0])

        sesion = SesionUnidad(
            numero=idx,
            titulo=t_sec,
            modulo_o_unidad=f"Módulo {idx}: {info['titulo']}",
            modalidad="Autoestudio guiado / Taller técnico" if formato == "libro_didactico" else "Presencial / Taller",
            duracion_total_min=duracion_unidad_min,
            metodologia_activa=metodologia,
            estrategias_resumen=["Preguntas Exploratorias", estrategia_des, "Ticket de Salida"],
            resultados_aprendizaje=[
                ResultadoAprendizaje(
                    dimension="saber",
                    enunciado=_sanear_verbo_objetivo(
                        f"los conceptos, atributos y reglas ({criterio_regla.id}) de {t_sec}",
                        "Identificar",
                    ),
                ),
                ResultadoAprendizaje(
                    dimension="saber_hacer",
                    enunciado=_sanear_verbo_objetivo(
                        f"procedimientos verificables sobre {t_sec} cumpliendo {criterio_regla.id}",
                        "Aplicar",
                    ),
                ),
                ResultadoAprendizaje(
                    dimension="saber_ser",
                    enunciado=_sanear_verbo_objetivo(
                        f"rigor documental y criterios verificables al trabajar {t_sec}",
                        "Cumplir",
                    ),
                ),
            ],
            materiales=[
                f"Sección fuente '{t_sec}' extraída de {Path(info['origen']).name}",
                *[f"Insumo clave: {it}" for it in insumos[:2]],
            ],
            secuencia=[
                ActividadSecuencia(
                    momento="inicio",
                    subtitulo="Activación y situación inicial",
                    minutos=m_ini,
                    estrategia="Preguntas Exploratorias",
                    actividad_facilitador=f"Plantea pregunta detonadora sobre {t_sec} y da 3 min de análisis individual.",
                    actividad_estudiante=f"Identifica qué ocurre si se incumple la regla {criterio_regla.id}.",
                    consigna_literal=f"¿Qué falla ocurriría en {t_sec} si no aplicamos {criterio_regla.id}?",
                ),
                ActividadSecuencia(
                    momento="desarrollo",
                    subtitulo="Modelado y práctica aplicada",
                    minutos=m_des,
                    estrategia=estrategia_des,
                    actividad_facilitador=f"Modela la regla {criterio_regla.id} ({criterio_regla.condicion}) y verifica conclusión.",
                    actividad_estudiante=f"Resuelve ejercicios sobre {t_sec} y documenta su conclusión.",
                    consigna_literal=f"Aplica la regla '{criterio_regla.accion}' sobre los insumos de {t_sec} y redacta tu conclusión.",
                ),
                ActividadSecuencia(
                    momento="cierre",
                    subtitulo="Síntesis y transferencia",
                    minutos=m_cie,
                    estrategia="Ticket de Salida",
                    actividad_facilitador="Verifica transferencia con Ticket de Salida y cierra brechas detectadas.",
                    actividad_estudiante="Responde las preguntas de transferencia y metacognición.",
                    consigna_literal=f"¿Cómo aplicarías {criterio_regla.id} en un caso real o en código automatizado?",
                ),
            ],
            nota_facilitador=f"Validar siempre el cumplimiento estricto de {criterio_regla.id} antes de avanzar a la siguiente unidad.",
            errores_frecuentes=[
                f"Omitir la condición '{criterio_regla.condicion}' al resolver casos prácticos de {t_sec}.",
            ],
            adaptacion_dua=[
                f"Entregar resumen visual con las reglas clave ({', '.join(regla_asoc) or 'principales'}) y ejemplo paso a paso.",
            ],
            tipo_instrumento="rubrica_analitica" if idx % 2 == 1 else "lista_cotejo",
            criterios_rubrica=(
                [
                    CriterioRubrica(
                        criterio=f"Dominio conceptual de {t_sec}",
                        dimension="saber",
                        destacado_4=f"Identifica todos los atributos y aplica {criterio_regla.id} sin omisiones.",
                        logrado_3=f"Identifica atributos esenciales y cita {criterio_regla.id}.",
                        en_desarrollo_2="Reconoce definiciones parciales sin conectar con la regla.",
                        inicial_1="No identifica atributos ni reglas del bloque.",
                    ),
                    CriterioRubrica(
                        criterio=f"Aplicación práctica en {t_sec}",
                        dimension="saber_hacer",
                        destacado_4="Ejecuta el procedimiento completo respetando todas las invariantes.",
                        logrado_3="Ejecuta el procedimiento con 1 ajuste menor corregible.",
                        en_desarrollo_2="Ejecuta pasos aislados con errores de secuencia.",
                        inicial_1="No logra ejecutar el procedimiento solicitado.",
                    ),
                ]
                if idx % 2 == 1
                else []
            ),
            items_cotejo=(
                [
                    ItemCotejo(indicador=f"Verifica la condición previa: {criterio_regla.condicion}"),
                    ItemCotejo(indicador=f"Aplica la acción esperada: {criterio_regla.accion}"),
                    ItemCotejo(indicador="Registra evidencia verificable sin inventar datos faltantes."),
                ]
                if idx % 2 == 0
                else []
            ),
            reglas_relacionadas=regla_asoc,
        )
        sesiones.append(sesion)

    return ManualCortexGen(
        titulo=info["titulo"],
        formato_pedagogico=formato,
        publico_objetivo=f"Lectores técnicos, agentes de programación y sistemas que operan {info['titulo']}",
        modalidad_y_contexto=f"Compilado desde fuente Markdown ({Path(info['origen']).name}) · {n_unid} unidades",
        competencia_terminal_saber=f"Identificar las entidades, reglas ({len(logica.reglas_negocio)}) e invariantes de {info['titulo']}.",
        competencia_terminal_saber_hacer=f"Aplicar los procedimientos deterministas de {info['titulo']} en práctica humana y código.",
        competencia_terminal_saber_ser="Cumplir rigurosamente con la trazabilidad y marcar cualquier vacío con [DATO REQUERIDO].",
        fuente_md=info["origen"],
        logica_dominio=logica,
        sesiones=sesiones,
    )
