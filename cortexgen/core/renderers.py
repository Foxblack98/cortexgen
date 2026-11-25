"""Renderizadores SSOT de CortexGen para 3 audiencias: Persona, Agente de Código (LLM) y Máquina."""

from __future__ import annotations

import json
from cortexgen.core.models import EstadoCortexGen, ManualCortexGen, SesionUnidad

_COEVALUACION_DEFAULT = [
    "Cumplió con las responsabilidades de su rol (Líder / Secretario / Escriba).",
    "Aportó información verificada o argumentos pertinentes a la solución.",
    "Respetó los tiempos acordados y escuchó las opiniones del equipo.",
]

_TICKET_DEFAULT = [
    ("Saber hacer", "Transferencia", "¿En qué situación concreta de tu trabajo aplicarías lo trabajado hoy?"),
    ("Saber", "Concepto crítico", "¿Cuál fue el paso o regla más compleja y cómo la resolviste?"),
    ("Saber ser", "Metacognición", "¿Qué ajuste harías en tu método de trabajo la próxima vez?"),
]


def render_arquitectura_fase_2(estado: EstadoCortexGen) -> str:
    """Renderiza Ficha Técnica General + Mapa Curricular + resumen de Lógica de Dominio."""
    total_min = sum(item.duracion_min for item in estado.mapa_curricular)
    lineas = [
        f"# Arquitectura del Documento: {estado.titulo}",
        "",
        "## Ficha Técnica General",
        "",
        "| Parámetro | Especificación |",
        "| :--- | :--- |",
        f"| **Título** | {estado.titulo} |",
        f"| **Formato** | {estado.formato_pedagogico.replace('_', ' ').title()} |",
        f"| **Perfil de Ingreso / Público** | {estado.publico_objetivo} |",
        f"| **Modalidad y Contexto** | {estado.modalidad_y_contexto} |",
        f"| **Carga Horaria Planificada** | {total_min} minutos ({len(estado.mapa_curricular)} unidades/capítulos) |",
        "",
        "### Competencia Terminal",
        "",
        f"- **Saber (Conocimiento):** {estado.competencia_terminal_saber}",
        f"- **Saber hacer (Habilidad):** {estado.competencia_terminal_saber_hacer}",
        f"- **Saber ser (Actitud):** {estado.competencia_terminal_saber_ser}",
        "",
        "## Mapa Curricular / Índice Estructurado",
        "",
        "| N° | Título | Resultado de Aprendizaje | Metodología / Estrategia | Instrumento de Evaluación | Tiempo |",
        "| :---: | :--- | :--- | :--- | :--- | :---: |",
    ]
    for item in estado.mapa_curricular:
        lineas.append(
            f"| {item.numero:02d} | {item.titulo} | {item.resultado_aprendizaje} | "
            f"{item.metodologia_estrategia} | {item.instrumento_evaluacion.replace('_', ' ').title()} | {item.duracion_min} min |"
        )
    if estado.logica_dominio:
        ld = estado.logica_dominio
        lineas.extend([
            "",
            "## Lógica Formal del Dominio (Base para Plan de Código y KB)",
            "",
            f"- **Dominio:** {ld.dominio}",
            f"- **Entidades:** {len(ld.entidades)} | **Reglas de negocio:** {len(ld.reglas_negocio)} | "
            f"**Procedimientos:** {len(ld.procedimientos)} | **Casos de prueba:** {len(ld.casos_prueba)}",
        ])
    return "\n".join(lineas) + "\n"


def _render_instrumento_evaluacion(s: SesionUnidad, numero_seccion: str = "5") -> list[str]:
    nombres_inst = {
        "rubrica_analitica": "Rúbrica Analítica (4 Niveles de Logro)",
        "lista_cotejo": "Lista de Cotejo (Verificación Dicotómica)",
        "coevaluacion": "Coevaluación de Trabajo en Equipo (Roles)",
        "ticket_salida": "Ticket de Salida (Evaluación Formativa de Cierre)",
    }
    out = [f"## {numero_seccion}. Instrumento de Evaluación ({nombres_inst[s.tipo_instrumento]})", ""]

    if s.tipo_instrumento == "rubrica_analitica":
        out.extend([
            "| **Criterio (Dimensión)** | **Destacado (4 pts)** | **Logrado (3 pts)** | **En Desarrollo (2 pts)** | **Inicial (1 pt)** |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])
        if s.criterios_rubrica:
            for c in s.criterios_rubrica:
                etq_dim = {"saber": "Saber", "saber_hacer": "Saber hacer", "saber_ser": "Saber ser"}[c.dimension]
                out.append(
                    f"| **{c.criterio}** (*{etq_dim}*) | {c.destacado_4} | {c.logrado_3} | "
                    f"{c.en_desarrollo_2} | {c.inicial_1} |"
                )
        else:
            out.append(
                "| **[DATO REQUERIDO: definir criterios de rúbrica]** (*Saber / Saber hacer / Saber ser*) | "
                "Evidencia verificable superior | Cumple requisitos esenciales | Cumple parcialmente | No cumple requisitos mínimos |"
            )
        return out

    if s.tipo_instrumento == "lista_cotejo":
        out.extend([
            "| **N°** | **Indicador de Logro Observable** | **Sí (1 pt)** | **No (0 pts)** | **Observaciones** |",
            "| :---: | :--- | :---: | :---: | :--- |",
        ])
        if s.items_cotejo:
            for idx, item in enumerate(s.items_cotejo, start=1):
                out.append(f"| {idx} | {item.indicador} | [ ] | [ ] | {item.observaciones} |")
        elif s.items_cotejo_o_preguntas:
            for idx, texto in enumerate(s.items_cotejo_o_preguntas, start=1):
                out.append(f"| {idx} | {texto} | [ ] | [ ] | |")
        else:
            out.append("| 1 | [DATO REQUERIDO: agregar indicadores observables] | [ ] | [ ] | |")
        return out

    if s.tipo_instrumento == "coevaluacion":
        indicadores = s.indicadores_coevaluacion or s.items_cotejo_o_preguntas or _COEVALUACION_DEFAULT
        out.extend([
            "*Escala: 1 = Nunca | 2 = A veces | 3 = Casi siempre | 4 = Siempre*",
            "",
            "| **Indicador de Desempeño Grupal** | **Integrante 1** | **Integrante 2** | **Integrante 3** |",
            "| :--- | :---: | :---: | :---: |",
        ])
        for ind in indicadores:
            out.append(f"| {ind} | | | |")
        return out

    out.append("Responder en máximo 5 minutos al finalizar el Paso 3:")
    out.append("")
    if s.preguntas_ticket:
        for idx, p in enumerate(s.preguntas_ticket, start=1):
            etq_dim = {"saber": "Saber", "saber_hacer": "Saber hacer", "saber_ser": "Saber ser"}[p.dimension]
            out.append(f"{idx}. **{p.etiqueta} (*{etq_dim}*):** {p.pregunta}")
    elif s.items_cotejo_o_preguntas:
        for idx, q in enumerate(s.items_cotejo_o_preguntas, start=1):
            out.append(f"{idx}. {q}")
    else:
        for idx, (dim, etq, preg) in enumerate(_TICKET_DEFAULT, start=1):
            out.append(f"{idx}. **{etq} (*{dim}*):** {preg}")
    return out


def _render_cajas_apoyo(s: SesionUnidad) -> list[str]:
    return [
        f"> **Nota para el facilitador:** {s.nota_facilitador}",
        "",
        "> **Errores frecuentes a monitorear:**",
        *[f"> - {e}" for e in s.errores_frecuentes],
        "",
        "> **Adaptación DUA (Diseño Universal para el Aprendizaje):**",
        *[f"> - {d}" for d in s.adaptacion_dua],
    ]


def _render_sesion_manual(s: SesionUnidad, publico_default: str) -> list[str]:
    etiquetas_dim = {
        "saber": "Saber (Conocimiento)",
        "saber_hacer": "Saber hacer (Habilidad)",
        "saber_ser": "Saber ser (Actitud)",
    }
    publico = s.publico_objetivo or publico_default
    out = [
        f"# Ficha de Sesión N° {s.numero:02d}: {s.titulo}",
        "",
        "## 1. Ficha Técnica de la Sesión",
        "",
        "| **Campo** | **Especificación** |",
        "| :--- | :--- |",
        f"| **Unidad / Módulo** | {s.modulo_o_unidad} |",
        f"| **Público Objetivo** | {publico} |",
        f"| **Modalidad** | {s.modalidad} |",
        f"| **Duración Total** | **{s.duracion_total_min} minutos** |",
        f"| **Metodología Activa** | {s.metodologia_activa} |",
        f"| **Estrategias Didácticas** | {' + '.join(s.estrategias_resumen)} |",
        "",
        "### Resultados de Aprendizaje de la Sesión (Competencia Integral)",
        "",
    ]
    for ra in s.resultados_aprendizaje:
        out.append(f"- **{etiquetas_dim[ra.dimension]}:** {ra.enunciado}")

    out.extend([
        "",
        "## 2. Lista de Materiales e Insumos",
        "",
        *[f"- {m}" for m in s.materiales],
        "",
        f"## 3. Secuencia Didáctica (Cronograma Exacto: {s.duracion_total_min} min)",
        "",
        "| **Paso / Momento** | **Minutos** | **Estrategia / Etapa** | **Actividad del Facilitador** | **Actividad del Estudiante** |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ])
    etq_momento = {"inicio": "Paso 1: Inicio", "desarrollo": "Paso 2: Desarrollo", "cierre": "Paso 3: Cierre"}
    for act in s.secuencia:
        out.append(
            f"| **{etq_momento[act.momento]}** ({act.subtitulo}) | **{act.minutos} min** | "
            f"{act.estrategia} | {act.actividad_facilitador} | {act.actividad_estudiante} |"
        )
    out.append(f"| **TOTAL** | **{s.duracion_total_min} min** | | | |")

    out.extend(["", "## 4. Guion Operativo Paso a Paso (Consignas Literales)", ""])
    titulos_momento = {
        "inicio": "Paso 1: Inicio y Activación",
        "desarrollo": "Paso 2: Desarrollo y Procesamiento",
        "cierre": "Paso 3: Cierre y Transferencia",
    }
    for momento in ("inicio", "desarrollo", "cierre"):
        acts = [a for a in s.secuencia if a.momento == momento]
        if not acts:
            continue
        mins_m = sum(a.minutos for a in acts)
        out.append(f"### {titulos_momento[momento]} ({mins_m} min)")
        out.append("")
        for i, act in enumerate(acts, start=1):
            out.append(
                f"{i}. **{act.subtitulo} ({act.estrategia} - {act.minutos} min):** "
                f"{act.actividad_facilitador} Consigna literal: *\"{act.consigna_literal}\"*"
            )
        out.append("")

    out.extend(_render_cajas_apoyo(s))
    out.append("")
    out.extend(_render_instrumento_evaluacion(s, numero_seccion="5"))
    return out


def _render_capitulo_libro_didactico(s: SesionUnidad) -> list[str]:
    etiquetas_dim = {
        "saber": "Saber (Conocimiento)",
        "saber_hacer": "Saber hacer (Habilidad)",
        "saber_ser": "Saber ser (Actitud)",
    }
    acts_inicio = [a for a in s.secuencia if a.momento == "inicio"]
    acts_desarrollo = [a for a in s.secuencia if a.momento == "desarrollo"]
    acts_cierre = [a for a in s.secuencia if a.momento == "cierre"]

    out = [
        f"# Capítulo {s.numero:02d}: {s.titulo}",
        "",
        f"**Módulo / Eje:** {s.modulo_o_unidad} · **Enfoque:** {s.metodologia_activa} · **Tiempo estimado de estudio:** {s.duracion_total_min} min",
        "",
        "### Propósitos de Aprendizaje del Capítulo",
        "",
        *[f"- **{etiquetas_dim[ra.dimension]}:** {ra.enunciado}" for ra in s.resultados_aprendizaje],
        "",
        "### Recursos Necesarios",
        "",
        *[f"- {m}" for m in s.materiales],
        "",
        "## 1. Activación y Situación Problema Inicial",
        "",
    ]
    for i, act in enumerate(acts_inicio, start=1):
        out.append(
            f"{i}. **{act.subtitulo} ({act.estrategia} · {act.minutos} min):** "
            f"{act.actividad_estudiante} — *Reto inicial:* \"{act.consigna_literal}\""
        )

    out.extend(["", "## 2. Desarrollo Conceptual, Modelado Paso a Paso y Práctica Aplicada", ""])
    for i, act in enumerate(acts_desarrollo, start=1):
        out.append(
            f"{i}. **{act.subtitulo} ({act.estrategia} · {act.minutos} min):** "
            f"**Modelado/Guía:** {act.actividad_facilitador} **Práctica aplicada:** {act.actividad_estudiante} "
            f"— *Consigna de trabajo:* \"{act.consigna_literal}\""
        )

    out.extend(["", "## 3. Síntesis, Autoevaluación y Ejercicios de Transferencia", ""])
    for i, act in enumerate(acts_cierre, start=1):
        out.append(
            f"{i}. **{act.subtitulo} ({act.estrategia} · {act.minutos} min):** "
            f"{act.actividad_estudiante} — *Actividad de transferencia:* \"{act.consigna_literal}\""
        )

    out.append("")
    out.extend(_render_cajas_apoyo(s))
    out.append("")
    out.extend(_render_instrumento_evaluacion(s, numero_seccion="4"))
    return out


def render_libro_publicable_md(manual: ManualCortexGen) -> str:
    """Salida 1 (Personas): Libro/manual editorial listo para lectura humana, Pandoc/PDF o Google Docs."""
    total_min = sum(s.duracion_total_min for s in manual.sesiones)
    titulo_yaml = json.dumps(manual.titulo, ensure_ascii=False)
    subtitulo_yaml = json.dumps(manual.formato_pedagogico.replace("_", " ").title(), ensure_ascii=False)
    lineas = [
        "---",
        f"title: {titulo_yaml}",
        f"subtitle: {subtitulo_yaml}",
        'lang: "es"',
        "toc: true",
        "---",
        "",
        f"# {manual.titulo}",
        "",
        "## Ficha Técnica General",
        "",
        "| Parámetro | Descripción |",
        "| :--- | :--- |",
        f"| **Formato** | {manual.formato_pedagogico.replace('_', ' ').title()} |",
        f"| **Público Objetivo** | {manual.publico_objetivo} |",
        f"| **Modalidad y Contexto** | {manual.modalidad_y_contexto} |",
        f"| **Carga Horaria Total** | {total_min} minutos ({len(manual.sesiones)} unidades/capítulos) |",
        "",
        "### Competencia Terminal",
        "",
        f"- **Saber (Conocimiento):** {manual.competencia_terminal_saber}",
        f"- **Saber hacer (Habilidad):** {manual.competencia_terminal_saber_hacer}",
        f"- **Saber ser (Actitud):** {manual.competencia_terminal_saber_ser}",
        "",
        "## Mapa Curricular",
        "",
        "| N° | Título | Metodología | Duración | Evaluación |",
        "| :---: | :--- | :--- | :---: | :--- |",
    ]
    for s in manual.sesiones:
        lineas.append(
            f"| {s.numero:02d} | {s.titulo} | {s.metodologia_activa} | "
            f"{s.duracion_total_min} min | {s.tipo_instrumento.replace('_', ' ').title()} |"
        )

    if manual.logica_dominio:
        ld = manual.logica_dominio
        lineas.extend([
            "",
            f"## Fundamentos Operativos del Dominio ({ld.dominio})",
            "",
            "### Conceptos y Reglas Fundamentales para el Lector",
            "",
            "| Regla | Cuándo aplica | Qué se debe hacer |",
            "| :--- | :--- | :--- |",
        ])
        for r in ld.reglas_negocio:
            lineas.append(f"| **{r.id} · {r.nombre}** | {r.condicion} | {r.accion} |")

    for s in manual.sesiones:
        lineas.extend(["", "\\newpage", ""])
        if manual.formato_pedagogico == "libro_didactico":
            lineas.extend(_render_capitulo_libro_didactico(s))
        else:
            lineas.extend(_render_sesion_manual(s, manual.publico_objetivo))

    return "\n".join(lineas) + "\n"


def render_plan_codigo_md(manual: ManualCortexGen) -> str:
    """Salida 2 (LLM / Agente de Código): Plan paso a paso para diseñar software e implementar reglas sin ambigüedad."""
    pendientes = manual.recolectar_todos_datos_requeridos()
    lineas = [
        f"# Plan de Implementación Técnica (LLM / Ingeniería): {manual.titulo}",
        "",
        "> **Audiencia:** Agente de programación / equipo de desarrollo. "
        "Este documento traduce el dominio a entidades, reglas de negocio deterministas, procedimientos y pruebas de aceptación.",
        "",
        "## 1. Alcance y Contrato del Sistema",
        f"- **Dominio:** {manual.logica_dominio.dominio if manual.logica_dominio else manual.titulo}",
        f"- **Fuente original:** `{manual.fuente_md or 'definida por sesión'}`",
        f"- **Resultado esperado (Saber hacer):** {manual.competencia_terminal_saber_hacer}",
        f"- **Estado de datos técnicos:** {'⚠️ Bloqueos pendientes (' + str(len(pendientes)) + ')' if pendientes else '✅ Completo para implementar'}",
        "",
    ]

    if pendientes:
        lineas.extend([
            "### Bloqueantes `[DATO REQUERIDO]` antes de pasar a producción",
            *[f"- [ ] {d}" for d in pendientes],
            "",
        ])

    if manual.logica_dominio:
        ld = manual.logica_dominio
        lineas.extend(["## 2. Modelo de Datos e Invariantes", ""])
        for ent in ld.entidades:
            lineas.append(f"### Entidad `{ent.nombre}`")
            lineas.append(f"{ent.descripcion}")
            lineas.append("- **Atributos:** " + ", ".join(f"`{a}`" for a in ent.atributos))
            if ent.invariantes:
                for inv in ent.invariantes:
                    lineas.append(f"- **Invariante obligatorio:** {inv}")
            lineas.append("")

        lineas.extend(["## 3. Reglas de Negocio Deterministas", ""])
        for r in ld.reglas_negocio:
            lineas.append(f"- [ ] **`{r.id}` — {r.nombre}:** **SI** {r.condicion} **ENTONCES** {r.accion}")
            for exc in r.excepciones:
                lineas.append(f"  - *Excepción / borde:* {exc}")

        lineas.extend(["", "## 4. Procedimientos Paso a Paso (Algoritmos de Dominio)", ""])
        for p in ld.procedimientos:
            lineas.append(f"### `{p.id}`: {p.nombre}")
            lineas.append("- **Entradas:** " + ", ".join(f"`{x}`" for x in p.entradas))
            lineas.append("- **Salidas:** " + ", ".join(f"`{x}`" for x in p.salidas))
            if p.reglas_aplicadas:
                lineas.append("- **Reglas aplicadas:** " + ", ".join(f"`{r}`" for r in p.reglas_aplicadas))
            lineas.append("- **Pasos deterministas:**")
            for idx, paso in enumerate(p.pasos, start=1):
                lineas.append(f"  {idx}. {paso}")
            lineas.append("")

        lineas.extend([
            "## 5. Matriz de Pruebas de Aceptación",
            "",
            "| ID | Regla | Descripción | Entrada | Resultado Esperado |",
            "| :--- | :---: | :--- | :--- | :--- |",
        ])
        for tc in ld.casos_prueba:
            lineas.append(
                f"| `{tc.id}` | `{tc.regla_id or '-'}` | {tc.descripcion} | {tc.entrada} | {tc.resultado_esperado} |"
            )
        lineas.append("")
    else:
        lineas.extend([
            "## 2. Requisitos Operativos Extraídos por Unidad",
            "*No se adjuntó `logica_dominio` explícita; usa los pasos operativos por sesión como especificación.*",
            "",
        ])

    lineas.extend(["## 6. Paridad con el Material Pedagógico (Guía de Trazabilidad)", ""])
    for s in manual.sesiones:
        reglas_txt = f" · Reglas: {', '.join(s.reglas_relacionadas)}" if s.reglas_relacionadas else ""
        lineas.append(
            f"- [ ] **Unidad {s.numero:02d}: {s.titulo}** ({s.duracion_total_min} min · {s.metodologia_activa}{reglas_txt})"
        )
        for act in s.secuencia:
            lineas.append(f"  - `{act.momento}` ({act.minutos} min): {act.subtitulo} — *{act.consigna_literal}*")

    return "\n".join(lineas) + "\n"


def render_conocimiento_kb_json(manual: ManualCortexGen) -> str:
    """Salida 3 (Máquina): Base de conocimiento formal (conocimiento.kb.json) determinista."""
    payload = manual.model_dump()
    payload["resumen_operativo"] = manual.calcular_resumen_operativo().model_dump()
    payload["trazabilidad"] = {
        "datos_requeridos": manual.recolectar_todos_datos_requeridos(),
        "unidades_por_regla": (
            {
                r.id: [s.numero for s in manual.sesiones if r.id in s.reglas_relacionadas]
                for r in manual.logica_dominio.reglas_negocio
            }
            if manual.logica_dominio
            else {}
        ),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def render_schema_json() -> str:
    """Devuelve el JSON Schema oficial Draft 2020-12 de ManualCortexGen."""
    return json.dumps(ManualCortexGen.to_json_schema_draft_2020_12(), ensure_ascii=False, indent=2) + "\n"
