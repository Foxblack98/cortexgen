# Changelog

## [0.3.0] - 2026-12-24
### Added
- Endurecimiento del servidor MCP: `instructions`, `title`, `version` y `website_url` en el handshake; `ToolAnnotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) y títulos en las 13 tools; resources con `title` y `mimeType: text/markdown`.
- Errores de dominio estructurados (`ToolError` con `{"error": {"code", "message", "details"}}`) en ingesta, fases 2/3, exportación y MAP-Elites.
- Confinamiento de rutas mediante `CORTEXGEN_ALLOWED_ROOTS` / `CORTEXGEN_WORKSPACE` (por defecto el cwd) con validación de extensión, tamaño máximo (5 MB) y UTF-8 de Markdown.
- Estado `.cortexgen_estado.json` con lock de exclusión, escritura atómica (`os.replace`), respaldo `.bak` y validación de `schema_version`.
- SQLite MAP-Elites en modo WAL con `busy_timeout`; lecturas en modo `read-only` sin crear archivos; validación de `parent_ids`, proyecto y métricas finitas.
- Logging exclusivamente por `stderr` configurable con `CORTEXGEN_LOG_LEVEL`.
- `cortexgen/core/exporter.py`: compilación y escritura atómica compartida de la tríada SSOT.
- Metadatos de publicación: `server.json` para Official MCP Registry (`io.github.foxblack98/cortexgen`, PyPI vía `uvx cortexgen serve`), `glama.json`, `Dockerfile` con `stdio` y marcador `mcp-name` en el README.
- CI (Python 3.10–3.13 en Linux/Windows): job `package` que construye sdist/wheel, valida con `twine`, comprueba el contenido del sdist e instala el wheel en un entorno limpio; job `docker` que construye la imagen y ejecuta `cortexgen doctor` dentro del contenedor; Dependabot agrupado para GitHub Actions y pip.
- Workflow `release.yml` con tag `v*`: tests, Trusted Publishing a PyPI con `skip-existing`, publicación verificada en Official MCP Registry con `mcp-publisher validate`/`publish`, GitHub Release idempotente y GitHub Actions fijadas por SHA.
- Documentación de release (`RELEASING.md`) y README reestructurado para PyPI y clientes MCP.

### Changed
- `kb/` y `skills/cortexgen/SKILL.md` se empaquetan dentro de `cortexgen/data/`, de modo que los resources MCP, `install` y `doctor` funcionan en instalaciones desde wheel/PyPI.
- `pyproject.toml`: versión dinámica desde `cortexgen.__version__` (`0.3.0`), licencia PEP 639, URLs del repositorio, `mcp>=2.3,<3`, package-data y `MANIFEST.in` para sdist.
- `cortexgen install` acepta `--command` y `--arg` para registrar servidores como `uvx cortexgen serve`.
- Tests portables con `shutil.which`/`-m cortexgen.cli`, cobertura de recursos empaquetados, errores estructurados, anotaciones MCP y protocolo `stdio`.

## [0.2.0] - 2026-11-25
### Added
- `cortexgen/evo/registry.py`: Registro extensible de adaptadores con soporte de `entry_points` (`cortexgen.adapters`).
- `cortexgen/config.py`: Configuración declarativa opcional por proyecto mediante `cortexgen.toml`.
- `render_libro_html` (`--html` en `cortexgen run` e `incluir_html` en `exportar_triada_ssot`): HTML5 autónomo imprimible a PDF sin Pandoc/LaTeX.
- Modo `--pretty` en `cortexgen evo` y `cortexgen doctor`.
- Segundo ejemplo completo de dominio técnico: `examples/onboarding_api_rest.md`.
- Gobernanza open source (`.gitattributes`, `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, templates y GitHub Actions CI).

## [0.1.0] - 2026-11-25
### Added
- CLI unificada (`install`, `serve`, `run`, `evo`, `doctor`), servidor MCP (`stdio`, 13 tools, 6 resources, 1 prompt), tríada SSOT y motor MAP-Elites en SQLite.
