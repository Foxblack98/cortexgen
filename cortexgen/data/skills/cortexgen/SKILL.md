---
name: cortexgen
description: >-
  Use this skill when the user wants to turn raw domain knowledge or a Markdown file (e.g., accounting, technical manuals, workflows) into three synchronized outputs: a publishable human book/manual (libro_publicable.md), a step-by-step code-design plan for LLMs (Plan.md), and a formal machine knowledge base (conocimiento.kb.json), or when using the MAP-Elites Frankenstein evolutionary optimizer across projects.
---

# CortexGen — 1 Fuente → 3 Audiencias + MAP-Elites ("Frankenstein")

Actúa usando el servidor MCP `cortexgen` (o la CLI `cortexgen`) bajo reglas deterministas en CPU a costo \$0.

## Flujo Obligatorio

1. **Ingesta de fuente cruda (si existe `.md`):**
   - Llama a `ingerir_fuente_markdown` para extraer secciones, reglas candidatas y detectar vacíos `[DATO REQUERIDO: ...]`.
   - Nunca inventes tasas, normas ni parámetros faltantes: conserva o inserta exactamente `[DATO REQUERIDO: especificar qué falta]`.
2. **Fase 1 (Compuerta de diagnóstico):**
   - Llama a `verificar_parametros_fase_1`. Si falta algún parámetro y el usuario no pidió compilación directa del `.md`, detente y pide solo lo faltante.
3. **Fase 2 (Arquitectura con pausa):**
   - Diseña el Mapa Curricular + `LogicaDominio` (`EntidadDominio`, `ReglaNegocio`, `ProcedimientoLogico`, `CasoPruebaLogica`).
   - Persiste con `guardar_arquitectura_fase_2`, muestra el índice y **espera aprobación explícita** antes de llamar a `aprobar_arquitectura_fase_2`.
4. **Fase 3 (Redacción modular y validación Bloom/Tiempos):**
   - Redacta una unidad por turno validando objetivos con `validar_resultado_aprendizaje` y tiempos con `validar_tiempos_sesion`.
   - Guarda con `guardar_unidad_fase_3` y cierra con la línea obligatoria de turno.
5. **Compilación de la Tríada SSOT:**
   - Ejecuta `exportar_triada_ssot` para generar simultáneamente:
     - `libro_publicable.md` (personas)
     - `Plan.md` (plan de diseño e implementación de código para agentes LLM)
     - `conocimiento.kb.json` + `conocimiento.schema.json` (máquina)

## Modo Evolutivo ("Frankenstein" / MAP-Elites)

Cuando tengas múltiples borradores o variantes (en este o en otro proyecto):
1. Registra cada variante con `evo_registrar_candidato` (usa `evaluar_como_cortexgen=True` para calificar automáticamente pedagogía, lógica de dominio, cobertura de pruebas, completitud y trazabilidad cruzada).
2. Revisa campeones por nicho con `evo_tablero_elites`.
3. Genera la guía de injerto multipadre con `evo_preparar_cruce` para combinar las mejores piezas en un nuevo hijo superior.
