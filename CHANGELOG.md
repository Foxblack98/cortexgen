# Changelog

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
