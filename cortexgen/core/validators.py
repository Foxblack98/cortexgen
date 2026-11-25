"""Validadores deterministas de CortexGen (Bloom, catálogo, tiempos, lógica de dominio y trazabilidad)."""

from __future__ import annotations

import re
import unicodedata
from typing import Any


def normalizar_texto(texto: str) -> str:
    """Normaliza texto a minúsculas sin acentos ni espacios múltiples."""
    sin_acentos = "".join(
        c
        for c in unicodedata.normalize("NFKD", texto or "")
        if not unicodedata.combining(c)
    )
    return re.sub(r"\s+", " ", sin_acentos.lower().strip())


VERBOS_PROHIBIDOS: set[str] = {
    "entender",
    "comprender",
    "conocer",
    "saber",
    "aprender",
    "internalizar",
    "apreciar",
    "valorar",
    "concientizar",
    "sensibilizar",
    "familiarizarse",
    "reflexionar",
    "darse cuenta",
    "asimilar",
}

_PATRONES_PROHIBIDOS: dict[str, re.Pattern[str]] = {
    "entender": re.compile(r"\b(?:entender(?:se)?|entiend[aeo]s?|entendemos|entenden|entendiendo|entendido)\b"),
    "comprender": re.compile(r"\b(?:comprender|comprend[aeio]s?|comprendemos|comprenden|comprendiendo|comprendido)\b"),
    "conocer": re.compile(r"\b(?:conocer|conozc[ao]s?|conoc[ei]s?|conocemos|conocen|conociendo|conocido)\b"),
    "saber": re.compile(r"\b(?:saber|sab[ei]s?|sabemos|saben|sepa[ns]?|sabiendo)\b"),
    "aprender": re.compile(r"\b(?:aprender|aprend[aeio]s?|aprendemos|aprenden|aprendiendo|aprendido)\b"),
    "internalizar": re.compile(r"\b(?:internalizar|internaliz[ao]s?|internalic[e]s?|internalizando)\b"),
    "apreciar": re.compile(r"\b(?:apreciar|apreci[aeo]s?|apreciamos|aprecian|apreciando)\b"),
    "valorar": re.compile(r"\b(?:valorar|valor[aeo]s?|valoramos|valoran|valorando)\b"),
    "concientizar": re.compile(r"\b(?:concientizar|concientiz[ao]s?|concientic[e]s?|concientizando)\b"),
    "sensibilizar": re.compile(r"\b(?:sensibilizar|sensibiliz[ao]s?|sensibilic[e]s?|sensibilizando)\b"),
    "familiarizarse": re.compile(r"\b(?:familiarizar(?:se)?|familiariz[ao]s?|familiaric[e]s?|familiarizando)\b"),
    "reflexionar": re.compile(r"\b(?:reflexionar|reflexion[aeo]s?|reflexionamos|reflexionan|reflexionando)\b"),
    "darse cuenta": re.compile(r"\b(?:darse\s+cuenta|se\s+d[ae]\s+cuenta|dar\s+cuenta)\b"),
    "asimilar": re.compile(r"\b(?:asimilar|asimil[aeo]s?|asimilamos|asimilan|asimilando)\b"),
}


def detectar_verbos_prohibidos(texto_norm: str) -> list[str]:
    """Detecta infinitivos y conjugaciones comunes de los 14 verbos prohibidos en texto normalizado."""
    encontrados: list[str] = []
    for verbo in sorted(VERBOS_PROHIBIDOS):
        if _PATRONES_PROHIBIDOS[verbo].search(texto_norm):
            encontrados.append(verbo)
    return encontrados


VERBOS_PERMITIDOS: dict[str, set[str]] = {
    "recordar": {"definir", "identificar", "listar", "nombrar", "reconocer", "enumerar", "senalar"},
    "comprender": {"clasificar", "describir", "explicar", "resumir", "interpretar", "parafrasear", "ejemplificar"},
    "aplicar": {"aplicar", "ejecutar", "demostrar", "operar", "resolver", "implementar", "calcular", "utilizar"},
    "analizar": {"analizar", "comparar", "contrastar", "diagnosticar", "diferenciar", "descomponer", "examinar"},
    "evaluar": {"evaluar", "argumentar", "justificar", "criticar", "dictaminar", "seleccionar", "validar", "priorizar"},
    "crear": {"disenar", "formular", "construir", "elaborar", "proponer", "planificar", "prototipar", "redactar"},
    "procedimental": {
        "calibrar", "ensamblar", "operar", "ejecutar", "configurar", "programar",
        "redactar", "diagramar", "simular", "auditar", "reparar", "presentar", "documentar",
    },
    "actitudinal": {"cumplir", "colaborar", "respetar", "argumentar", "retroalimentar", "autoevaluar"},
}

NIVELES_ORDEN_SUPERIOR: set[str] = {"aplicar", "analizar", "evaluar", "crear"}

METODOLOGIAS_ACTIVAS: dict[str, dict[str, Any]] = {
    "estudio de caso": {
        "nombre": "Estudio de Caso",
        "alcance": "1_sesion",
        "min_sesiones": 1,
        "descripcion_alcance": "Apta para 1 sesión (90-120 min) con caso acotado.",
    },
    "aprendizaje colaborativo": {
        "nombre": "Aprendizaje Colaborativo",
        "alcance": "1_sesion",
        "min_sesiones": 1,
        "descripcion_alcance": "Apta para 1 sesión estructurada con roles claros.",
    },
    "aprendizaje basado en tareas": {
        "nombre": "Aprendizaje Basado en Tareas (TDL)",
        "alcance": "1_sesion",
        "min_sesiones": 1,
        "descripcion_alcance": "Apta para 1 sesión con tarea comunicativa acotada.",
    },
    "tdl": {
        "nombre": "Aprendizaje Basado en Tareas (TDL)",
        "alcance": "1_sesion",
        "min_sesiones": 1,
        "descripcion_alcance": "Apta para 1 sesión con tarea comunicativa acotada.",
    },
    "aprendizaje basado en problemas": {
        "nombre": "Aprendizaje Basado en Problemas (ABP)",
        "alcance": "2_a_4_sesiones",
        "min_sesiones": 2,
        "descripcion_alcance": "Requiere mínimo 2 a 4 sesiones con investigación autónoma intermedia.",
    },
    "abp": {
        "nombre": "Aprendizaje Basado en Problemas (ABP)",
        "alcance": "2_a_4_sesiones",
        "min_sesiones": 2,
        "descripcion_alcance": "Requiere mínimo 2 a 4 sesiones con investigación autónoma intermedia.",
    },
    "aprendizaje basado en tic": {
        "nombre": "Aprendizaje Basado en TIC",
        "alcance": "2_a_4_sesiones",
        "min_sesiones": 2,
        "descripcion_alcance": "Requiere ventana asincrónica de 2 a 4 sesiones más cierre sincrónico.",
    },
    "aprendizaje basado en proyectos": {
        "nombre": "Aprendizaje Basado en Proyectos (ABPro)",
        "alcance": "unidad_o_semestre",
        "min_sesiones": 4,
        "descripcion_alcance": "Apta para unidad extensa o semestre completo (Carta Gantt e hitos).",
    },
    "abpro": {
        "nombre": "Aprendizaje Basado en Proyectos (ABPro)",
        "alcance": "unidad_o_semestre",
        "min_sesiones": 4,
        "descripcion_alcance": "Apta para unidad extensa o semestre completo (Carta Gantt e hitos).",
    },
    "aprendizaje basado en servicio": {
        "nombre": "Aprendizaje Basado en Servicio (A+S)",
        "alcance": "unidad_o_semestre",
        "min_sesiones": 4,
        "descripcion_alcance": "Apta para unidad extensa o semestre completo con socio comunitario.",
    },
    "a+s": {
        "nombre": "Aprendizaje Basado en Servicio (A+S)",
        "alcance": "unidad_o_semestre",
        "min_sesiones": 4,
        "descripcion_alcance": "Apta para unidad extensa o semestre completo con socio comunitario.",
    },
}

LIMITES_ESTRATEGIAS: dict[str, tuple[int, int, str]] = {
    "exposicion": (5, 15, "Prohibido superar 15 minutos continuos sin pausa activa o pregunta detonadora."),
    "modelado docente": (5, 15, "Prohibido superar 15 minutos continuos sin pausa activa o pregunta detonadora."),
    "lluvia de ideas": (5, 15, "Regla del manual: nunca más de 15 min (incluye síntesis escrita)."),
    "preguntas exploratorias": (10, 20, "Requiere 3-5 min de pensamiento individual antes de responder en plenario."),
    "cuadro comparativo": (20, 35, "Debe incluir 5 min finales para redactar la conclusión obligatoria."),
    "diagrama de arbol": (25, 45, "Incluir 5 min de verificación del proceso/simbología."),
    "diagrama de flujo": (25, 45, "Incluir 5 min de verificación de simbología (óvalo, rectángulo, rombo, flechas)."),
    "mapa conceptual": (25, 40, "Si parte de lectura, sumar tiempo real de lectura (~200 palabras/min)."),
    "mapa mental": (25, 40, "Imagen central, mínimo 3 colores, una palabra clave sobre cada línea."),
    "simulacion": (30, 60, "Exige mínimo 10 min de debriefing (evaluación y análisis posterior)."),
    "debate": (45, 90, "Requiere preparación previa (sesión anterior o trabajo autónomo)."),
    "seminario": (60, 90, "Requiere lectura previa obligatoria del estudiante."),
    "ensayo": (45, 180, "En aula solo esquema/borrador o revisión por pares; redacción extensa fuera de aula."),
}

OPERACIONES_AUXILIARES: set[str] = {
    "encuadre", "etapa preliminar", "fase preliminar", "formacion de grupos",
    "presentacion del caso", "trabajo en grupo", "trabajo grupal", "plenario",
    "discusion en plenario", "discusion plenaria", "reflexion individual",
    "ticket de salida", "autoevaluacion", "coevaluacion", "cierre",
    "activacion", "evaluacion", "retroalimentacion", "debriefing",
    "lectura y analisis", "practica aplicada", "sintesis",
}

_PATRON_DATO_REQUERIDO = re.compile(r"\[DATO REQUERIDO:[^\]]+\]", re.IGNORECASE)


def extraer_datos_requeridos(texto: str) -> list[str]:
    """Extrae todas las etiquetas [DATO REQUERIDO: ...] únicas manteniendo el orden."""
    if not texto:
        return []
    vistos: set[str] = set()
    resultado: list[str] = []
    for match in _PATRON_DATO_REQUERIDO.findall(texto):
        limpio = re.sub(r"\s+", " ", match.strip())
        clave = limpio.lower()
        if clave not in vistos:
            vistos.add(clave)
            resultado.append(limpio)
    return resultado


def validar_ra(texto_ra: str, dimension: str) -> dict[str, Any]:
    """Valida un Resultado de Aprendizaje contra Bloom y la lista negra."""
    limpio = (texto_ra or "").strip()
    norm = normalizar_texto(limpio)
    palabras = re.findall(r"[a-z]+", norm)
    if not palabras:
        return {
            "valido": False,
            "verbo_inicial": "",
            "niveles_compatibles": [],
            "errores": ["El resultado de aprendizaje está vacío."],
            "advertencias": [],
        }

    primer_verbo = palabras[0]
    errores: list[str] = []
    advertencias: list[str] = []

    for prohibido in detectar_verbos_prohibidos(norm):
        errores.append(
            f"Verbo prohibido detectado: '{prohibido}'. Reemplazar por verbo observable de 02_taxonomia_bloom_y_competencias.md."
        )

    niveles_encontrados = [
        nivel for nivel, verbos in VERBOS_PERMITIDOS.items() if primer_verbo in verbos
    ]
    if not niveles_encontrados:
        advertencias.append(
            f"El verbo inicial '{primer_verbo}' no figura en la tabla estándar de Bloom/Competencias; verifica que sea directamente observable."
        )

    if len(palabras) < 5:
        advertencias.append(
            "El Resultado de Aprendizaje parece incompleto respecto a la fórmula: Verbo + Objeto + Condición/Contexto."
        )

    if dimension == "saber_ser" and primer_verbo not in VERBOS_PERMITIDOS["actitudinal"]:
        advertencias.append(
            "En 'Saber ser', prioriza conductas observables (cumplir, colaborar, respetar, argumentar, retroalimentar, autoevaluar)."
        )

    return {
        "valido": len(errores) == 0,
        "verbo_inicial": primer_verbo,
        "niveles_compatibles": niveles_encontrados,
        "errores": errores,
        "advertencias": advertencias,
    }


def validar_alcance_metodologia(metodologia: str, total_sesiones: int = 1) -> dict[str, Any]:
    """Verifica si la metodología pertenece al catálogo cerrado y respeta su alcance temporal mínimo."""
    norm = normalizar_texto(metodologia)
    encontrada: dict[str, Any] | None = None
    for clave, meta in METODOLOGIAS_ACTIVAS.items():
        if clave == norm or re.search(rf"\b{re.escape(clave)}\b", norm):
            encontrada = meta
            break

    if not encontrada:
        return {
            "en_catalogo": False,
            "es_externa": True,
            "advertencia_externa": (
                f"ADVERTENCIA CATÁLOGO CERRADO: '{metodologia}' no pertenece a las 7 metodologías activas oficiales; "
                "se incorpora como metodología externa bajo excepción de Regla 3."
            ),
            "errores": [],
        }

    errores: list[str] = []
    min_sesiones = encontrada["min_sesiones"]
    if total_sesiones > 0 and total_sesiones < min_sesiones:
        errores.append(
            f"Alcance temporal incompatible: '{encontrada['nombre']}' requiere mínimo {min_sesiones} sesiones "
            f"({encontrada['descripcion_alcance']}), pero el plan declara {total_sesiones}."
        )

    return {
        "en_catalogo": True,
        "es_externa": False,
        "metodologia_normalizada": encontrada["nombre"],
        "alcance": encontrada["alcance"],
        "min_sesiones": min_sesiones,
        "advertencia_externa": None,
        "errores": errores,
    }


def validar_estrategia_catalogo(estrategia: str) -> tuple[bool, str | None]:
    """Comprueba si la estrategia pertenece al catálogo oficial o etapas auxiliares."""
    norm = normalizar_texto(estrategia)
    for clave in LIMITES_ESTRATEGIAS:
        if clave in norm:
            return True, None
    for aux in OPERACIONES_AUXILIARES:
        if aux in norm:
            return True, None
    for clave_met in METODOLOGIAS_ACTIVAS:
        if clave_met in norm:
            return True, None
    return (
        False,
        f"ADVERTENCIA CATÁLOGO CERRADO: la estrategia '{estrategia}' no figura en el catálogo oficial; "
        "se incorpora como estrategia externa bajo excepción de Regla 3.",
    )


def validar_metodologia_o_estrategia(texto: str, total_sesiones: int = 1) -> dict[str, Any]:
    """Valida metodología/estrategia del Mapa Curricular contra ambos catálogos oficiales."""
    res_met = validar_alcance_metodologia(texto, total_sesiones=total_sesiones)
    if res_met["en_catalogo"]:
        return {**res_met, "tipo": "metodologia"}
    en_est, _ = validar_estrategia_catalogo(texto)
    if en_est:
        return {
            "en_catalogo": True,
            "es_externa": False,
            "tipo": "estrategia",
            "advertencia_externa": None,
            "errores": [],
        }
    return {
        "en_catalogo": False,
        "es_externa": True,
        "tipo": "externa",
        "advertencia_externa": (
            f"ADVERTENCIA CATÁLOGO CERRADO: '{texto}' no pertenece a las metodologías ni estrategias oficiales; "
            "se incorpora como elemento externo bajo excepción de Regla 3."
        ),
        "errores": [],
    }


def validar_cronograma(
    duracion_total_min: int,
    actividades: list[dict[str, Any]],
    cantidad_grupos: int = 0,
    grupos_exponen: int = 0,
) -> dict[str, Any]:
    """Valida suma exacta al minuto, distribución 15-20/60-70/15-20, límites de estrategias y tiempos ocultos."""
    totales = {"inicio": 0, "desarrollo": 0, "cierre": 0}
    errores: list[str] = []
    advertencias: list[str] = []

    for act in actividades:
        momento = str(act.get("momento", "")).lower().strip()
        if momento not in totales:
            errores.append(f"Momento didáctico inválido '{momento}'. Debe ser inicio, desarrollo o cierre.")
            continue
        minutos = int(act.get("minutos", 0))
        nombre = str(act.get("nombre") or act.get("subtitulo") or "Actividad")
        estrategia = str(act.get("estrategia", ""))
        totales[momento] += minutos

        norm_est = normalizar_texto(estrategia)
        en_cat, adv_cat = validar_estrategia_catalogo(estrategia)
        if not en_cat and adv_cat:
            advertencias.append(adv_cat)

        if any(k in norm_est for k in ("ticket de salida", "autoevaluacion")) and minutos < 5:
            errores.append(
                f"'{nombre}' ({estrategia}) dura {minutos} min; el mínimo para Ticket de Salida / Autoevaluación es 5 min."
            )

        for est_key, (min_t, max_t, regla) in LIMITES_ESTRATEGIAS.items():
            if est_key in norm_est:
                if minutos < min_t or minutos > max_t:
                    errores.append(
                        f"'{nombre}' ({estrategia}) dura {minutos} min; rango permitido [{min_t}-{max_t} min]. Regla: {regla}"
                    )

    suma_total = sum(totales.values())
    if suma_total != duracion_total_min:
        errores.append(
            f"La suma exacta de minutos es {suma_total} min, pero la sesión declara {duracion_total_min} min."
        )

    if duracion_total_min > 0:
        pct_inicio = round(totales["inicio"] / duracion_total_min * 100, 1)
        pct_desarrollo = round(totales["desarrollo"] / duracion_total_min * 100, 1)
        pct_cierre = round(totales["cierre"] / duracion_total_min * 100, 1)

        if not (15.0 <= pct_inicio <= 20.0):
            advertencias.append(f"Paso 1 (Inicio) representa {pct_inicio}% (estándar: 15%-20%).")
        if not (60.0 <= pct_desarrollo <= 70.0):
            advertencias.append(f"Paso 2 (Desarrollo) representa {pct_desarrollo}% (estándar: 60%-70%).")
        if not (15.0 <= pct_cierre <= 20.0):
            advertencias.append(f"Paso 3 (Cierre) representa {pct_cierre}% (estándar: 15%-20%).")
    else:
        pct_inicio = pct_desarrollo = pct_cierre = 0.0

    if cantidad_grupos > 0:
        tiene_formacion_ok = any(
            any(
                k in normalizar_texto(str(a.get("estrategia", "")) + " " + str(a.get("nombre") or a.get("subtitulo") or ""))
                for k in ("formacion de grupos", "encuadre", "etapa preliminar", "fase preliminar")
            )
            and int(a.get("minutos", 0)) >= 5
            for a in actividades
        )
        if not tiene_formacion_ok:
            advertencias.append(
                f"Tiempos ocultos ({cantidad_grupos} grupos): no se detecta bloque >= 5 min para formación de grupos y asignación de roles."
            )

        exponen = grupos_exponen if grupos_exponen > 0 else cantidad_grupos
        plenario_mins = sum(
            int(a.get("minutos", 0))
            for a in actividades
            if any(
                k in normalizar_texto(str(a.get("estrategia", "")) + " " + str(a.get("nombre") or a.get("subtitulo") or ""))
                for k in ("plenario", "discusion en plenario", "discusion plenaria")
            )
        )
        if plenario_mins == 0:
            advertencias.append(
                f"Tiempos ocultos ({exponen} grupos): si exponen en plenario, reserva {exponen * 3}-{exponen * 5} min."
            )
        elif plenario_mins < exponen * 3:
            advertencias.append(
                f"Tiempos ocultos ({exponen} grupos): el plenario asigna {plenario_mins} min (< {exponen * 3} min mínimos)."
            )

    return {
        "valido": len(errores) == 0,
        "suma_total": suma_total,
        "desglose_minutos": totales,
        "porcentajes": {"inicio": pct_inicio, "desarrollo": pct_desarrollo, "cierre": pct_cierre},
        "errores": errores,
        "advertencias": advertencias,
    }


def validar_alineamiento_constructivo(
    niveles_bloom: set[str],
    actividades: list[dict[str, Any]],
    tipo_instrumento: str,
    metodologia: str,
) -> dict[str, Any]:
    """Verifica Alineamiento Constructivo entre Bloom, actividades de desarrollo e instrumento."""
    errores: list[str] = []
    advertencias: list[str] = []

    desarrollo = [a for a in actividades if str(a.get("momento", "")).lower() == "desarrollo"]
    if niveles_bloom & NIVELES_ORDEN_SUPERIOR and desarrollo:
        todas_exposicion = all(
            any(k in normalizar_texto(str(a.get("estrategia", ""))) for k in ("exposicion", "modelado docente"))
            for a in desarrollo
        )
        if todas_exposicion:
            errores.append(
                "Alineamiento constructivo violado: los Resultados de Aprendizaje incluyen niveles Aplicar/Analizar/Evaluar/Crear, "
                "pero Desarrollo solo contempla exposición magistral."
            )

    estrategias_norm = " ".join(normalizar_texto(str(a.get("estrategia", ""))) for a in actividades)
    met_norm = normalizar_texto(metodologia)

    if (
        any(k in estrategias_norm for k in ("diagrama de flujo", "mapa conceptual", "mapa mental"))
        and tipo_instrumento == "ticket_salida"
    ):
        advertencias.append(
            "Alineamiento sugerido: para Diagrama de Flujo o Mapas, prioriza 'lista_cotejo' o 'rubrica_analitica'."
        )

    if (
        any(k in met_norm for k in ("estudio de caso", "abp", "problemas", "proyectos"))
        or any(k in estrategias_norm for k in ("simulacion", "debate", "seminario"))
    ) and tipo_instrumento == "lista_cotejo":
        advertencias.append(
            "Alineamiento sugerido: Estudio de Caso, ABP, Simulación o Debate suelen evaluarse con 'rubrica_analitica'."
        )

    return {"valido": len(errores) == 0, "errores": errores, "advertencias": advertencias}


def validar_logica_dominio(
    entidades: list[dict[str, Any]],
    reglas: list[dict[str, Any]],
    procedimientos: list[dict[str, Any]],
    casos_prueba: list[dict[str, Any]],
) -> dict[str, Any]:
    """Valida unicidad de IDs, integridad referencial regla<->procedimiento<->test y cobertura."""
    errores: list[str] = []
    advertencias: list[str] = []

    regla_ids: set[str] = set()
    for r in reglas:
        rid = str(r.get("id", "")).strip()
        if not rid:
            errores.append("Existe una ReglaNegocio sin identificador 'id'.")
        elif rid in regla_ids:
            errores.append(f"ID de regla duplicado: '{rid}'.")
        regla_ids.add(rid)

    proc_ids: set[str] = set()
    for p in procedimientos:
        pid = str(p.get("id", "")).strip()
        if not pid:
            errores.append("Existe un ProcedimientoLogico sin identificador 'id'.")
        elif pid in proc_ids:
            errores.append(f"ID de procedimiento duplicado: '{pid}'.")
        proc_ids.add(pid)
        for rid_ref in p.get("reglas_aplicadas", []):
            if rid_ref not in regla_ids:
                errores.append(
                    f"Procedimiento '{pid}' referencia regla inexistente '{rid_ref}'."
                )

    tc_ids: set[str] = set()
    reglas_cubiertas: set[str] = set()
    for tc in casos_prueba:
        tid = str(tc.get("id", "")).strip()
        if not tid:
            errores.append("Existe un CasoPruebaLogica sin identificador 'id'.")
        elif tid in tc_ids:
            errores.append(f"ID de caso de prueba duplicado: '{tid}'.")
        tc_ids.add(tid)
        rid_ref = tc.get("regla_id")
        if rid_ref:
            if rid_ref not in regla_ids:
                errores.append(
                    f"Caso de prueba '{tid}' referencia regla inexistente '{rid_ref}'."
                )
            else:
                reglas_cubiertas.add(rid_ref)

    reglas_sin_prueba = sorted(regla_ids - reglas_cubiertas)
    if reglas_sin_prueba:
        advertencias.append(
            f"Reglas sin caso de prueba vinculado: {', '.join(reglas_sin_prueba)}."
        )

    cobertura = round(len(reglas_cubiertas) / len(regla_ids), 3) if regla_ids else 1.0
    if not entidades:
        advertencias.append("LogicaDominio no declara entidades en el modelo de datos.")

    return {
        "valido": len(errores) == 0,
        "errores": errores,
        "advertencias": advertencias,
        "reglas_sin_prueba": reglas_sin_prueba,
        "cobertura_reglas_en_pruebas": cobertura,
    }
