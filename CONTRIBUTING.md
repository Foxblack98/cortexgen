# Contribuir a CortexGen

¡Gracias por tu interés en mejorar **CortexGen**!

## Entorno de desarrollo

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\cortexgen.exe doctor --pretty
```

## Cómo agregar un adaptador externo (`cortexgen.adapters`)

Cualquier paquete Python externo puede exponer su propio evaluador para el motor MAP-Elites (`evo/`) declarando un `entry_point` en su `pyproject.toml`:

```toml
[project.entry-points."cortexgen.adapters"]
mi_proyecto = "mi_paquete.evaluador:MiAdaptador"
```

Tu clase debe heredar de `cortexgen.evo.evaluator.ProjectAdapter` e implementar `evaluate(artifact) -> EvaluationResult`.

## Reglas del repositorio
- Todas las validaciones deterministas corren en CPU a costo \$0 sin requerir claves API ni GPU.
- Todo bugfix o nueva funcionalidad debe incluir pruebas en `tests/`.
