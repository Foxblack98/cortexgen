# Releasing CortexGen

CortexGen se publica en **PyPI** (`cortexgen`) y luego en el **Official MCP Registry** (`io.github.foxblack98/cortexgen`) mediante el workflow [`.github/workflows/release.yml`](.github/workflows/release.yml). Glama indexa el repositorio a partir de `glama.json`.

## 1. Preparación del release

1. Verifica que `main` esté limpio y con CI en verde.
2. Actualiza la versión en un solo lugar: `cortexgen/__init__.py` (`__version__`).
3. Actualiza `version` en `server.json` y en su entrada `packages[0].version` para que coincidan con `__version__` (la suite de tests lo comprueba).
4. Mueve las notas de `[Unreleased]` a `[X.Y.Z] - YYYY-MM-DD` en `CHANGELOG.md`.
5. Confirma que el README conserva la línea:

   ```markdown
   <!-- mcp-name: io.github.foxblack98/cortexgen -->
   ```

   El registro la exige para verificar la propiedad del paquete PyPI. Debe ir en su propia línea (o dentro del comentario) y coincidir exactamente con `name` en `server.json`.

6. Verificación local:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   .\.venv\Scripts\python.exe -m build
   .\.venv\Scripts\twine.exe check --strict dist\*
   ```

7. Commit y tag semver:

   ```powershell
   git commit -am "release: vX.Y.Z"
   git tag vX.Y.Z
   git push origin main --follow-tags
   ```

## 2. Configuración única en PyPI (Trusted Publishing)

El workflow publica sin token usando OIDC. Antes del primer release:

- Entra a <https://pypi.org/manage/account/publishing/> y añade un **pending trusted publisher** (el proyecto aún no existe) con:
  - PyPI Project Name: `cortexgen`
  - Owner: `Foxblack98`
  - Repository name: `cortexgen`
  - Workflow filename: `release.yml`
  - Environment name: `pypi`
- En GitHub, crea el Environment `pypi` en **Settings → Environments** (opcionalmente con required reviewers para aprobar cada publicación).
- Para releases posteriores, configura el trusted publisher directamente en la página del proyecto en PyPI.

## 3. Qué hace el workflow `Release`

Al empujar un tag `v*`:

1. **verify:** comprueba que el tag coincide con `cortexgen.__version__`, ejecuta `pytest`, construye sdist/wheel y pasa `twine check --strict`.
2. **publish-pypi:** publica `dist/` en PyPI con `pypa/gh-action-pypi-publish` (OIDC, environment `pypi`).
3. **publish-mcp-registry:** espera a que la versión aparezca en PyPI, comprueba que `server.json` y el marcador `mcp-name` coinciden con el tag, descarga y verifica `mcp-publisher` (`v1.8.28` con Sigstore/cosign), valida `server.json` contra el registro, autentica con `github-oidc` y publica con `--skip-existing`.
4. **github-release:** crea el GitHub Release adjuntando sdist y wheel.

## 4. Verificación posterior

- PyPI: <https://pypi.org/project/cortexgen/>
- MCP Registry:

  ```bash
  curl "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.foxblack98/cortexgen"
  ```

- Instalación limpia:

  ```powershell
  uvx cortexgen doctor --pretty
  ```

- Glama: confirma que el repositorio aparece y reclama el servidor con la cuenta GitHub `Foxblack98` (usa `glama.json`).

## 5. Si falla la publicación en el MCP Registry

- Vuelve a ejecutar los jobs fallidos: `skip-existing: true` en PyPI, `--skip-existing` en el registro y el GitHub Release idempotente permiten reintentar sin duplicar artefactos. También puedes reautenticar y publicar manualmente con `mcp-publisher`.
- Si el error es de validación del paquete, comprueba que la versión existe en PyPI y que el README publicado contiene `mcp-name: io.github.foxblack98/cortexgen`.
- Si cambia el contenido de `server.json`, publica una versión nueva en lugar de reutilizar la existente.
- `mcp-publisher validate` valida `server.json` localmente antes de publicar.
