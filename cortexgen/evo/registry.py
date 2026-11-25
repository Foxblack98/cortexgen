"""Registro extensible de adaptadores de evaluación para el motor MAP-Elites ('Frankenstein')."""

from __future__ import annotations

from importlib import metadata
from typing import Any, Callable

from cortexgen.evo.evaluator import CortexGenAdapter, GenericCLIAdapter, ProjectAdapter

AdapterFactory = Callable[..., ProjectAdapter]


class AdapterRegistry:
    """Registro central de adaptadores por nombre o mediante entry_points `cortexgen.adapters`."""

    def __init__(self) -> None:
        self._factories: dict[str, AdapterFactory] = {}
        self.register("cortexgen", lambda **_: CortexGenAdapter())
        self.register("cli", lambda command, cwd=None, **_: GenericCLIAdapter(command=command, cwd=cwd))
        self._discover_entry_points()

    def register(self, name: str, factory: AdapterFactory) -> None:
        clave = name.strip().lower()
        if not clave:
            raise ValueError("El nombre del adaptador no puede estar vacío.")
        self._factories[clave] = factory

    def _discover_entry_points(self) -> None:
        try:
            eps = metadata.entry_points(group="cortexgen.adapters")
        except Exception:
            return
        for ep in eps:
            try:
                loaded = ep.load()
                if isinstance(loaded, type) and issubclass(loaded, ProjectAdapter):
                    self.register(ep.name, lambda cls=loaded, **kw: cls(**kw))
                elif callable(loaded):
                    self.register(ep.name, loaded)
            except Exception:
                continue

    def list_adapters(self) -> list[str]:
        return sorted(self._factories.keys())

    def resolve(self, name: str, **kwargs: Any) -> ProjectAdapter:
        clave = name.strip().lower()
        if clave not in self._factories:
            disponibles = ", ".join(self.list_adapters())
            raise KeyError(f"Adaptador '{name}' no registrado. Disponibles: {disponibles}")
        return self._factories[clave](**kwargs)


default_registry = AdapterRegistry()


def resolver_adaptador(nombre: str, **kwargs: Any) -> ProjectAdapter:
    """Resuelve un adaptador del registro global por defecto."""
    return default_registry.resolve(nombre, **kwargs)
