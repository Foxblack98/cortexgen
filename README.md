# CortexGen

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![License MIT](https://img.shields.io/badge/license-MIT-green)
![Cost $0 CPU](https://img.shields.io/badge/cost-%240%20CPU--only-brightgreen)
![MCP Ready](https://img.shields.io/badge/MCP-stdio%20%7C%2013%20tools-purple)

**1 fuente Markdown cruda → 3 salidas sincronizadas (SSOT) + motor evolutivo MAP-Elites ("Frankenstein") en CPU a costo \$0.**

CortexGen convierte documentación técnica o de negocio (ej. un manual de contabilidad o el onboarding de una API REST) en tres artefactos deterministas sincronizados entre sí:

| Audiencia | Archivo generado | Qué entrega exactamente |
| :--- | :--- | :--- |
| **Personas** | `libro_publicable.md` + `libro_publicable.html` (`--html`) | Libro/manual editorial con competencias (Bloom), 3 pasos, DUA, 4 plantillas de evaluación e impresión limpia a PDF desde navegador. |
| **Agentes / LLM de código** | `Plan.md` | Especificación técnica paso a paso: entidades, invariantes, reglas `SI/ENTONCES`, algoritmos, matriz de pruebas y bloqueantes `[DATO REQUERIDO]`. |
| **Máquinas / Software** | `conocimiento.kb.json` + `conocimiento.schema.json` | Base de conocimiento formal validada contra JSON Schema Draft 2020-12 con trazabilidad cruzada 1-a-1. |

---

## Arquitectura

```mermaid
flowchart LR
    MD["Fuente .md cruda"] --> ING["core/ingest.py"]
    KB["kb/ (6 guías pedagógicas)"] --> CORE["core/models.py + validators.py"]
    ING --> CORE
    CORE --> R1["Persona: libro_publicable.md / .html"]
    CORE --> R2["LLM Código: Plan.md"]
    CORE --> R3["Máquina: conocimiento.kb.json + schema"]
    CORE <--> EVO["evo/ MAP-Elites SQLite + AdapterRegistry"]
```

---

## Quickstart (3 comandos)

```powershell
git clone <TU_REPO_URL> cortexgen
cd cortexgen
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
.\.venv\Scripts\cortexgen.exe install --target antigravity
.\.venv\Scripts\cortexgen.exe doctor --pretty
```

Prueba inmediata con un dominio real (`--html` genera además versión imprimible a PDF):

```powershell
.\.venv\Scripts\cortexgen.exe run examples\contabilidad_partida_doble.md --html --evo-project contabilidad
.\.venv\Scripts\cortexgen.exe evo contabilidad --pretty
```

---

## Comandos de la CLI (`cortexgen`)

| Comando | Propósito |
| :--- | :--- |
| `cortexgen install` | Detecta tu IDE (`antigravity`, `vscode`, `cursor`, `gemini`, `claude`, `all`), hace *merge* seguro de `mcpServers.cortexgen` e instala `SKILL.md`. |
| `cortexgen serve` | Ejecuta el servidor MCP (`stdio`) con `core/`, `evo/` y `kb/`. |
| `cortexgen run <archivo.md>` | Ingiere un `.md`, valida reglas y compila las salidas SSOT (acepta `--html`, `--formato`, `--duracion`, `--evo-project`). |
| `cortexgen evo <proyecto>` | Consulta campeones MAP-Elites (`--pretty`) o arma cruce multipadre "Frankenstein" (`--splice`). |
| `cortexgen doctor` | Verifica Python, `kb/`, SQLite, adaptadores registrados y handshake real MCP por `stdio`. |

---

## Configuración declarativa (`cortexgen.toml`)

Opcionalmente coloca un archivo `cortexgen.toml` junto a tus documentos o en la raíz de tu proyecto:

```toml
[cortexgen]
formato = "libro_didactico"
duracion = 60
out = "./salidas_ssot"
evo_project = "mi_proyecto"
evo_db = ".cortexgen_evo.db"
html = true
```

---

## Herramientas MCP incluidas (13 tools · 6 resources · 1 prompt)

- **Ingesta y Compilación SSOT:** `ingerir_fuente_markdown`, `verificar_parametros_fase_1`, `guardar_arquitectura_fase_2`, `aprobar_arquitectura_fase_2`, `guardar_unidad_fase_3`, `exportar_triada_ssot`, `obtener_esquema_lenguaje_maquina`.
- **Validación determinista:** `validar_resultado_aprendizaje`, `validar_tiempos_sesion`, `auditar_documento`.
- **Motor evolutivo transversal ("Frankenstein"):** `evo_registrar_candidato`, `evo_tablero_elites`, `evo_preparar_cruce`.

---

## Conectar otro proyecto al motor `evo/` (`AdapterRegistry`)

`cortexgen/evo/` es agnóstico de dominio: puedes registrar un adaptador CLI externo (por ejemplo, linters o suites de tests en otro repositorio) sin modificar CortexGen:

```python
from cortexgen.evo.registry import resolver_adaptador

adapter = resolver_adaptador("cli", command=["python", "mi_evaluador.py"])
resultado = adapter.evaluate(mi_artefacto)
```

O exponerlo automáticamente vía `entry_points` (`cortexgen.adapters`) en tu `pyproject.toml`. Consulta [CONTRIBUTING.md](CONTRIBUTING.md) y [CHANGELOG.md](CHANGELOG.md).
