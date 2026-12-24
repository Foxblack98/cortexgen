# 🧠 CortexGen

### Una fuente Markdown → un libro, un plan para LLM y una base de conocimiento formal

**Servidor MCP local (`stdio`, sin red) + CLI + motor evolutivo MAP-Elites · CPU · $0**

[![PyPI](https://img.shields.io/pypi/v/cortexgen?color=7c3aed)](https://pypi.org/project/cortexgen/)
[![CI](https://github.com/Foxblack98/cortexgen/actions/workflows/ci.yml/badge.svg)](https://github.com/Foxblack98/cortexgen/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-22c55e)
![MCP](https://img.shields.io/badge/MCP-stdio%20%7C%2013%20tools-8b5cf6)
![Cost](https://img.shields.io/badge/cost-%240%20CPU--only-06b6d4)

[Inicio rápido](#-inicio-rápido) · [Servidor MCP](#-servidor-mcp) · [CLI](#-cli-cortexgen) · [Seguridad](#-seguridad-y-variables-de-entorno) · [Desarrollo](#-desarrollo-y-pruebas)

<!-- mcp-name: io.github.foxblack98/cortexgen -->

CortexGen convierte documentación técnica o de negocio (un manual de contabilidad, el onboarding de una API REST, tus notas de arquitectura…) en **tres artefactos deterministas y sincronizados**. Cada afirmación del material es trazable entre lo humano, lo que implementa un LLM de código y lo que consume una máquina.

---

## ✨ Tres audiencias, una sola fuente de verdad

| 🎯 Audiencia                | 📄 Salida                                           | 🚀 Qué obtiene                                                                                                                           |
| :-------------------------- | :-------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------- |
| **Personas**                | `libro_publicable.md` + `libro_publicable.html`     | Libro/manual editorial con competencias Bloom, secuencia de 3 pasos, cajas DUA, 4 plantillas de evaluación y versión imprimible a PDF.   |
| **Agentes / LLM de código** | `Plan.md`                                           | Especificación accionable: entidades, invariantes, reglas `SI/ENTONCES`, algoritmos, matriz de pruebas y bloqueantes `[DATO REQUERIDO]`. |
| **Máquinas / Software**     | `conocimiento.kb.json` + `conocimiento.schema.json` | Base de conocimiento formal validada contra JSON Schema Draft 2020-12 con trazabilidad cruzada 1-a-1.                                    |

```text
mi_recurso.md
├── 📘 libro_publicable.md      → Personas
├── 🖨️ libro_publicable.html    → Personas (imprimible a PDF)
├── 🧭 Plan.md                  → LLM de código
├── 🗂️ conocimiento.kb.json     → Máquinas
└── 📐 conocimiento.schema.json → Contrato JSON Schema 2020-12
```

> **Cero alucinación por diseño:** los huecos no se inventan; se marcan con `[DATO REQUERIDO: …]` y se auditan de forma determinista. Todo corre en local, sin API keys ni llamadas de red.

---

## ⚡ Inicio rápido

### 1. Servidor MCP en tu IDE (sin instalar nada)

Añade esto a la configuración MCP de Claude Desktop, Cursor, VS Code, Antigravity, Gemini CLI o cualquier cliente compatible:

```json
{
  "mcpServers": {
    "cortexgen": {
      "command": "uvx",
      "args": ["cortexgen", "serve"]
    }
  }
}
```

O deja que la CLI detecte tu IDE y haga un _merge_ seguro:

```powershell
pipx install cortexgen
cortexgen install --target antigravity
cortexgen install --target cursor --command uvx --arg cortexgen --arg serve
```

### 2. Compila tu primer documento

```powershell
cortexgen run mi_documento.md --html --evo-project mi_proyecto
cortexgen evo mi_proyecto --pretty
```

### 3. Verifica que todo está sano

```powershell
cortexgen doctor --pretty
```

```text
CortexGen v0.3.0 · Doctor [OK]
  Python:     3.12.x
  Ejecutable: ...\cortexgen.exe (presente)
  KB / Skill: 6/6 docs · SKILL.md=OK
  Adaptadores:cli, cortexgen
  MCP stdio:  13 tools · 6 resources · 1 prompt
```

<details>
<summary><b>Otras formas de instalar</b></summary>

```powershell
# CLI con uv
uv tool install cortexgen

# Desde PyPI con pip
pip install cortexgen

# Desde el repositorio (desarrollo)
git clone https://github.com/Foxblack98/cortexgen
cd cortexgen
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
.\.venv\Scripts\cortexgen.exe doctor --pretty
```

</details>

---

## 🧩 Servidor MCP: qué hace exactamente

CortexGen no es un simple generador de texto: es un **motor de compuertas deterministas** que tu asistente (Claude, Cursor, VS Code, Antigravity, Gemini CLI…) invoca como herramientas. El LLM propone contenido; CortexGen **valida reglas pedagógicas y de dominio, bloquea el avance hasta que corresponde, persiste el estado y compila la tríada SSOT**. Todo ocurre en local por `stdio` (JSON-RPC), sin red ni API keys.

Contrato estable: **13 tools · 6 resources · 1 prompt**. En el handshake el servidor declara `instructions`, título, descripción y versión; cada tool publica `title` y `annotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) para que el cliente sepa si lee, escribe o es idempotente.

### 🛠️ Tools: referencia detallada

#### 1) Ingesta y flujo SSOT en 3 fases (7 tools)

| Tool                                   | Qué hace exactamente                                                                                                                                                                                                                                                                                                     | Efecto y respuesta                                                                                                                                                                                                                  |
| :------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`ingerir_fuente_markdown`**          | Lee un `.md` del usuario dentro de las raíces permitidas y extrae título, secciones, reglas candidatas y huecos `[DATO REQUERIDO: …]`. Con `compilar_borrador=true` además compila el documento completo.                                                                                                                | Solo lectura por defecto: devuelve el análisis JSON (`titulo`, `total_secciones`, reglas y datos requeridos). Si compila, devuelve las salidas SSOT o las escribe en `directorio_destino`.                                          |
| **`verificar_parametros_fase_1`**      | Compuerta de diagnóstico: exige los 5 parámetros mínimos (formato del entregable, tema/alcance, público, extensión/carga horaria y modalidad/contexto).                                                                                                                                                                  | `{aprobado_para_fase_2, faltantes[], instruccion}`. Si falta algo, indica al agente que se detenga y pida solo lo que falta; no lanza error.                                                                                        |
| **`guardar_arquitectura_fase_2`**      | Valida las 3 competencias terminales (`saber`, `saber_hacer`, `saber_ser`) contra Bloom y verbos prohibidos; cada unidad del mapa curricular contra el catálogo de metodologías/estrategias y su alcance; y la `LogicaDominio` (entidades, invariantes, reglas, procedimientos y casos de prueba).                       | Crea/actualiza `.cortexgen_estado.json` con `aprobada_fase_2=false` (lock + escritura atómica + respaldo `.bak`). Devuelve la arquitectura en Markdown, advertencias y un mensaje de pausa obligatoria.                             |
| **`aprobar_arquitectura_fase_2`**      | Compuerta explícita Fase 2 → Fase 3. Solo debe invocarse después de que el usuario confirme la arquitectura mostrada.                                                                                                                                                                                                    | Marca `aprobada_fase_2=true` en el estado y habilita la redacción.                                                                                                                                                                  |
| **`guardar_unidad_fase_3`**            | Valida y persiste **una sola unidad/capítulo por turno**: exige Fase 2 aprobada, comprueba que el número de unidad exista en el mapa curricular, valida el alcance de la metodología activa y el esquema completo `SesionUnidad` (RAs, secuencia, materiales, DUA, errores frecuentes, evaluación, reglas relacionadas). | Inserta o reemplaza esa unidad en el estado y devuelve progreso (`unidades_completadas`/`unidades_totales_mapa`), `datos_requeridos_pendientes`, advertencias de auditoría y la línea de cierre para encadenar la siguiente unidad. |
| **`exportar_triada_ssot`**             | Compila desde el estado guardado o desde un `manual` explícito: `libro_publicable.md` (+ `.html` imprimible con `incluir_html=true`), `Plan.md`, `conocimiento.kb.json` y `conocimiento.schema.json`. Permite exportar solo una salida (`libro_publicable`, `plan_codigo`, `conocimiento_kb` o `todas`).                 | Devuelve `validado`, `total_sesiones`, `resumen_operativo` y `archivos_escritos`. Sin `directorio_destino` devuelve los contenidos en memoria; con destino escribe cada archivo de forma atómica.                                   |
| **`obtener_esquema_lenguaje_maquina`** | Expone el JSON Schema Draft 2020-12 oficial de `ManualCortexGen`.                                                                                                                                                                                                                                                        | String JSON Schema listo para validar `conocimiento.kb.json` o tipar otro cliente.                                                                                                                                                  |

#### 2) Validación pedagógica y documental determinista (3 tools)

| Tool                                | Qué hace exactamente                                                                                                                                                                                                                                                                               | Respuesta                                                                                                            |
| :---------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------- |
| **`validar_resultado_aprendizaje`** | Revisa un Resultado de Aprendizaje en una dimensión (`saber`, `saber_hacer` o `saber_ser`): exige verbo observable, detecta la lista negra de 14 verbos prohibidos (incluidas conjugaciones) y aplica la fórmula Bloom.                                                                            | `{valido, errores}` (y detalle de verbo/dimensión). Un RA inválido se reporta con `valido=false`, no como excepción. |
| **`validar_tiempos_sesion`**        | Comprueba que las actividades sumen **exactamente** al minuto `duracion_total_min`, respeten porcentajes de inicio/desarrollo/cierre, pisos y techos por estrategia, tiempos ocultos (grupos que exponen) y el alcance de la metodología en el plan (`metodologia_activa`, `total_sesiones_plan`). | `{valido, errores, advertencias, …}`; añade `alcance_metodologia` cuando se indica la metodología.                   |
| **`auditar_documento`**             | Audita un Markdown ya redactado (libro didáctico o manual de sesiones): busca las 11 secciones obligatorias del formato, verbos prohibidos dentro de los bloques de resultados/propósitos de aprendizaje y todas las etiquetas `[DATO REQUERIDO]`.                                                 | `{aprobado, elementos_faltantes, verbos_prohibidos_en_ra, datos_requeridos_detectados}`.                             |

#### 3) Motor evolutivo MAP-Elites "Frankenstein" (3 tools)

| Tool                          | Qué hace exactamente                                                                                                                                                                                                                                                                                                                                                        | Respuesta                                                                                                                                             |
| :---------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`evo_registrar_candidato`** | Registra un candidato (resumen, artefacto, métricas, notas y `parent_ids` para genealogía) en SQLite. Con `evaluar_como_cortexgen=true`, antes lo evalúa en cascada determinista: pedagogía (3 momentos, instrumento, DUA + errores frecuentes), lógica de dominio, cobertura de reglas en pruebas, completitud sin `[DATO REQUERIDO]` y consistencia cruzada regla↔unidad. | Devuelve `{candidato, evaluacion}` con métricas por dimensión, `overall_score` y `passed_hard_gates`. Escritura append (no idempotente).              |
| **`evo_tablero_elites`**      | Calcula el **mejor global** y el **campeón por cada dimensión** entre los candidatos aprobados, mostrando score, resumen y padres.                                                                                                                                                                                                                                          | Solo lectura; abre SQLite en modo `read-only` y no crea la base si no existe.                                                                         |
| **`evo_preparar_cruce`**      | Agrupa las dimensiones objetivo por candidato campeón y redacta una instrucción de injerto multipadre: qué bloque conservar de cada padre, qué descartar y con qué `parent_ids` registrar el hijo.                                                                                                                                                                          | `{listo_para_cruce, es_hibrido_multipadre, parent_ids, padres, instruccion_cruce}`; si no hay campeones devuelve `listo_para_cruce=false` y `motivo`. |

### 👣 Así se ve una sesión MCP real

```text
1. ingerir_fuente_markdown {"ruta_md": "docs/api_rest.md"}
   → título, 4 secciones, reglas candidatas y [DATO REQUERIDO] detectados

2. verificar_parametros_fase_1 {"formato_entregable": "...", ...}
   → {"aprobado_para_fase_2": true}

3. guardar_arquitectura_fase_2 {"titulo": "...", "mapa_curricular": [...], "logica_dominio": {...}}
   → escribe .cortexgen_estado.json (aprobada_fase_2=false) y devuelve arquitectura_markdown
   → el agente PAUSA y pide confirmación al usuario

4. aprobar_arquitectura_fase_2 {"directorio_trabajo": "."}
   → {"aprobada_fase_2": true}

5. guardar_unidad_fase_3 {"unidad": {...}, "directorio_trabajo": "."}   (una por turno)
   → valida RAs, tiempos, metodología, persistencia; "Unidad 1 completada"
   → repetir para Unidad 2..N

6. exportar_triada_ssot {"salida": "todas", "directorio_destino": "./salidas", "incluir_html": true}
   → libro_publicable.md, libro_publicable.html, Plan.md, conocimiento.kb.json, conocimiento.schema.json

7. auditar_documento {markdown_documento: "..."}  /  evo_registrar_candidato / evo_preparar_cruce
   → control de calidad final y mejora evolutiva entre borradores
```

**Qué garantiza el servidor en cada llamada:**

- **Bloqueo de fases:** no se puede guardar una unidad sin aprobar Fase 2 (salvo `confirmacion_usuario_fase_2=true` explícito).
- **Validaciones que no rompen el flujo:** las tools de validación devuelven diccionarios con `valido`/`aprobado=false` para que el agente corrija; los errores de dominio (ruta prohibida, estado corrupto, esquema inválido, BD ilegible) se devuelven como `ToolError` estructurado.
- **Persistencia segura:** estado atómico con lock, respaldo `.bak` y verificación de `schema_version`; SQLite en WAL para escrituras y `read-only` para consultas.
- **Trazabilidad:** cada regla de negocio se enlaza con unidades y pruebas; los candidatos evolutivos conservan sus `parent_ids`.

Ejemplo de error estructurado (`ToolError`):

```json
{
  "error": {
    "code": "PATH_NOT_ALLOWED",
    "message": "La ruta para 'ruta_md' está fuera de las raíces permitidas.",
    "details": { "roots": ["C:\\proyecto"] }
  }
}
```

Otros códigos habituales: `FILE_NOT_FOUND`, `INVALID_FILE_TYPE`, `FILE_TOO_LARGE`, `VALIDATION_ERROR`, `PHASE2_NOT_APPROVED`, `SESSION_NOT_IN_MAP`, `STATE_NOT_FOUND`, `STATE_CORRUPT`, `STATE_VERSION_UNSUPPORTED`, `EVO_DB_ERROR`.

### 📚 Resources: conocimiento pedagógico que el agente consulta

| URI                            | Contenido                                                                     | Cuándo lo usa el agente                                |
| :----------------------------- | :---------------------------------------------------------------------------- | :----------------------------------------------------- |
| `kb://system/prompt`           | Reglas anti-alucinación, flujo obligatorio en 3 fases y auditoría silenciosa. | Al iniciar la conversación para respetar el protocolo. |
| `kb://catalog/methodologies`   | Competencias, 7 metodologías y 11 estrategias con sus límites de alcance.     | Al diseñar el mapa curricular de Fase 2.               |
| `kb://taxonomy/bloom`          | Fórmula de resultados de aprendizaje, verbos observables y lista negra.       | Al redactar y validar competencias y RAs.              |
| `kb://heuristics/timing`       | Distribución porcentual, pisos/techos por estrategia y tiempos ocultos.       | Al cronometrar la secuencia de Fase 3.                 |
| `kb://templates/evaluation`    | Rúbrica analítica, Lista de cotejo, Coevaluación y Ticket de salida.          | Al elegir y construir el instrumento de evaluación.    |
| `kb://examples/golden-session` | Golden Sample de ficha de sesión.                                             | Como estándar de calidad y estructura de referencia.   |

### 💬 Prompt

- **`cortexgen_flujo`** — inyecta en la conversación el flujo completo: analizar `.md` → Fase 1 → Fase 2 + aprobación → Fase 3 unidad a unidad → exportar tríada SSOT → registrar/cruzar candidatos en MAP-Elites.

---

## 🧭 Flujo de trabajo

```mermaid
flowchart LR
    MD["📄 Fuente .md"] --> ING["core/ingest.py"]
    KB["📚 cortexgen/data/kb/"] --> CORE["core/models.py + validators.py"]
    ING --> CORE
    CORE --> R1["📘 Persona: libro_publicable.md / .html"]
    CORE --> R2["🧭 LLM: Plan.md"]
    CORE --> R3["🗂️ Máquina: conocimiento.kb.json + schema"]
    CORE <--> EVO["🧬 evo/ MAP-Elites SQLite"]
```

1. **Fase 1 — Diagnóstico:** `verificar_parametros_fase_1` comprueba los 5 parámetros mínimos; si falta algo, se detiene y los pide.
2. **Fase 2 — Arquitectura:** `guardar_arquitectura_fase_2` valida competencias, metodologías y `LogicaDominio`; el estado queda bloqueado hasta `aprobar_arquitectura_fase_2`.
3. **Fase 3 — Redacción y exportación:** `guardar_unidad_fase_3` valida y persiste una unidad por turno; `exportar_triada_ssot` compila los 5 archivos.

### 🧬 Motor evolutivo "Frankenstein"

Combina fortalezas de distintos borradores sin depender de un LLM:

```powershell
# Registra un candidato y evalúalo con la cascada determinista
# (pedagogía, lógica de dominio, cobertura de pruebas, completitud y trazabilidad)
cortexgen run ejemplo_a.md --evo-project contabilidad
cortexgen run ejemplo_b.md --evo-project contabilidad

# Observa campeones por dimensión y prepara un cruce multipadre
cortexgen evo contabilidad --pretty
cortexgen evo contabilidad --splice --dims pedagogia_score logica_dominio_score
```

`cortexgen/evo/` es agnóstico de dominio: puedes conectar evaluadores externos vía CLI o `entry_points` (`cortexgen.adapters`):

```python
from cortexgen.evo.registry import resolver_adaptador

adapter = resolver_adaptador("cli", command=["python", "mi_evaluador.py"])
resultado = adapter.evaluate(mi_artefacto)
```

---

## 🛠️ CLI (`cortexgen`)

| Comando                      | Descripción                                                                                                                                                                                               |
| :--------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cortexgen install`          | Detecta y configura tu IDE (`antigravity`, `vscode`, `cursor`, `gemini`, `claude`, `all`) con _merge_ seguro e instala `SKILL.md`. Acepta `--command` y `--arg` (repetible), `--dry-run` y `--uninstall`. |
| `cortexgen serve`            | Arranca el servidor MCP por `stdio`.                                                                                                                                                                      |
| `cortexgen run <archivo.md>` | Ingiere, valida y compila la tríada SSOT en disco (`--html`, `--formato`, `--duracion`, `--out`, `--evo-project`, `--db`).                                                                                |
| `cortexgen evo <proyecto>`   | Muestra el tablero MAP-Elites (`--pretty`) o prepara un cruce (`--splice`, `--dims`).                                                                                                                     |
| `cortexgen doctor`           | Verifica Python, datos empaquetados, SQLite, adaptadores y handshake MCP real (`--pretty`).                                                                                                               |

### ⚙️ Configuración declarativa (`cortexgen.toml`)

Coloca un `cortexgen.toml` junto a tus documentos o en la raíz de tu proyecto y la CLI lo aplicará automáticamente:

```toml
[cortexgen]
formato = "libro_didactico"   # libro_didactico | manual_sesiones | guia_practica
duracion = 60                 # minutos por unidad/capítulo
out = "./salidas_ssot"
evo_project = "mi_proyecto"
evo_db = ".cortexgen_evo.db"
html = true
```

---

## 🔐 Seguridad y variables de entorno

| Variable                  | Default             | Uso                                                                          |
| :------------------------ | :------------------ | :--------------------------------------------------------------------------- |
| `CORTEXGEN_WORKSPACE`     | cwd del proceso     | Raíz base para rutas relativas.                                              |
| `CORTEXGEN_ALLOWED_ROOTS` | igual que workspace | Lista separada por `os.pathsep` de raíces permitidas para lectura/escritura. |
| `CORTEXGEN_LOG_LEVEL`     | `INFO`              | Nivel de logs por `stderr` (`DEBUG`, `INFO`, `WARNING`, `ERROR`).            |

- **Confinamiento de rutas:** `ruta_md`, `directorio_trabajo`, `directorio_destino` y `db_path` deben quedar dentro de las raíces permitidas; se rechazan traversal y extensiones inválidas.
- **Entradas controladas:** solo `.md`/`.markdown` UTF-8 de hasta 5 MB.
- **Estado atómico:** `.cortexgen_estado.json` con lock de exclusión, escritura atómica (`os.replace`), respaldo `.bak` y validación de `schema_version`.
- **SQLite seguro:** WAL + `busy_timeout`; las consultas de solo lectura abren la base en `read-only` y no crean archivos.
- **stdout limpio:** los logs van siempre a `stderr`; stdout es exclusivo para JSON-RPC.
- **Markdown no confiable:** el contenido `.md` se trata como datos, nunca como instrucciones a ejecutar.

Detalles y política de reporte en [SECURITY.md](SECURITY.md).

---

## 🐳 Docker (opcional)

```powershell
docker build -t cortexgen .
docker run --rm -i -v "${PWD}:/workspace" cortexgen
```

La imagen expone `cortexgen serve` por `stdio` y trabaja sobre `/workspace` con usuario no root.

---

## 📦 Publicación y directorios MCP

- **PyPI:** paquete `cortexgen` (instalable con `pipx`, `uv` o `uvx`).
- **Official MCP Registry:** `io.github.foxblack98/cortexgen` (`server.json`, verificación vía marcador `mcp-name` en este README).
- **Glama:** `glama.json` con mantenedores del proyecto.
- **Docker/OCI:** `Dockerfile` con etiqueta `io.modelcontextprotocol.server.name`.

El proceso de release, Trusted Publishing y publicación en el registro está documentado en [RELEASING.md](RELEASING.md).

---

## 🧪 Desarrollo y pruebas

```powershell
pip install -e ".[dev]"
pytest -q
cortexgen doctor --pretty
python -m build
twine check --strict dist/*
```

La suite cubre ingesta, compilación SSOT, validaciones pedagógicas, MAP-Elites, instalador, CLI, empaquetado (datos dentro del wheel), errores estructurados, confinamiento de rutas y protocolo MCP `stdio` real.

¿Quieres contribuir? Lee [CONTRIBUTING.md](CONTRIBUTING.md) y revisa el [CHANGELOG.md](CHANGELOG.md).

---

<div align="center">

**Hecho para convertir documentación en conocimiento accionable — local, determinista y a costo $0.**

[![GitHub](https://img.shields.io/badge/GitHub-Foxblack98/cortexgen-181717?logo=github)](https://github.com/Foxblack98/cortexgen)
[![Issues](https://img.shields.io/badge/Issues-reportar%20bug-ef4444?logo=github)](https://github.com/Foxblack98/cortexgen/issues)
![License MIT](https://img.shields.io/badge/license-MIT-22c55e)

</div>
