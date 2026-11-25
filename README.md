# CortexGen

**1 fuente `.md` cruda → 3 salidas sincronizadas (SSOT) + motor evolutivo MAP-Elites ("Frankenstein") — 100% CPU, \$0.**

1. **Para Personas (`libro_publicable.md`):** libro o manual pedagógico editorial con enfoque por competencias, Bloom, DUA y 4 plantillas de evaluación.
2. **Para Agentes / LLM (`Plan.md`):** plan técnico paso a paso de arquitectura, entidades, reglas de negocio, procedimientos y matriz de pruebas para diseñar e implementar código.
3. **Para Máquinas (`conocimiento.kb.json` + `conocimiento.schema.json`):** base de conocimiento formal Draft 2020-12 con trazabilidad cruzada sin ambigüedades.
4. **Motor evolutivo transversal (`cortexgen/evo/`):** archivo MAP-Elites en SQLite para conservar campeones por dimensión y combinar lo mejor de varios borradores en este y otros proyectos.

## Instalación y comandos

```powershell
cd C:\Users\jruiz\.proyectos\cortexgen
.venv\Scripts\pip.exe install -e ".[dev]"
.venv\Scripts\cortexgen.exe install --target antigravity
.venv\Scripts\cortexgen.exe doctor
```

Comandos disponibles en `cortexgen`:
- `cortexgen install` — configura el servidor MCP y la skill en Antigravity, Cursor, VS Code, Gemini CLI o Claude Code sin sobrescribir configuraciones existentes.
- `cortexgen serve` — inicia el servidor MCP (`stdio`).
- `cortexgen run <archivo.md>` — ingiere un `.md`, valida y compila las 3 salidas SSOT.
- `cortexgen evo <proyecto>` — consulta el tablero MAP-Elites y prepara cruces híbridos.
- `cortexgen doctor` — verifica entorno, `kb/`, SQLite y handshake real por `stdio`.
