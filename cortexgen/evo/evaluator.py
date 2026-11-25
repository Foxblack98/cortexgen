"""Evaluadores en cascada agnósticos de dominio + adaptador nativo para CortexGen."""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
import subprocess
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from cortexgen.core.models import ManualCortexGen


class EvaluationResult(BaseModel):
    passed_hard_gates: bool
    metrics: dict[str, float] = Field(default_factory=dict)
    overall_score: float = 0.0
    feedback: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class ProjectAdapter(ABC):
    """Contrato mínimo (adaptador) para conectar cualquier proyecto al motor MAP-Elites."""

    @abstractmethod
    def evaluate(self, artifact: Any) -> EvaluationResult:
        """Evalúa un artefacto candidato en cascada: filtros duros + métricas multi-eje."""


class CortexGenAdapter(ProjectAdapter):
    """Adaptador en cascada para evaluar ManualCortexGen (pedagogía + lógica de dominio + trazabilidad)."""

    def evaluate(self, artifact: Any) -> EvaluationResult:
        try:
            if isinstance(artifact, ManualCortexGen):
                manual = artifact
            elif isinstance(artifact, str):
                manual = ManualCortexGen.model_validate_json(artifact)
            elif isinstance(artifact, dict):
                manual = ManualCortexGen.model_validate(artifact)
            else:
                return EvaluationResult(
                    passed_hard_gates=False,
                    errors=["Tipo de artefacto no soportado por CortexGenAdapter."],
                )
        except ValidationError as exc:
            return EvaluationResult(
                passed_hard_gates=False,
                errors=[err["msg"] for err in exc.errors()],
                feedback=["Corregir incumplimientos duros de esquema, Bloom, tiempos o referencias."],
            )

        # Nivel 2: métricas continuas (0.0 - 1.0)
        ses_scores: list[float] = []
        for s in manual.sesiones:
            pts = 0.0
            momentos = {a.momento for a in s.secuencia}
            if momentos == {"inicio", "desarrollo", "cierre"}:
                pts += 0.4
            if (
                (s.tipo_instrumento == "rubrica_analitica" and len(s.criterios_rubrica) >= 2)
                or (s.tipo_instrumento == "lista_cotejo" and len(s.items_cotejo) >= 3)
                or (s.tipo_instrumento == "coevaluacion" and len(s.indicadores_coevaluacion) >= 2)
                or (s.tipo_instrumento == "ticket_salida" and len(s.preguntas_ticket) >= 2)
            ):
                pts += 0.3
            if len(s.adaptacion_dua) >= 1 and len(s.errores_frecuentes) >= 1:
                pts += 0.3
            ses_scores.append(pts)
        pedagogia = round(sum(ses_scores) / len(ses_scores), 3) if ses_scores else 0.0

        ld = manual.logica_dominio
        if ld:
            has_inv = any(bool(e.invariantes) for e in ld.entidades)
            logica_score = round(
                min(1.0, (0.25 if ld.entidades else 0.0) + (0.25 if len(ld.reglas_negocio) >= 2 else 0.15)
                    + (0.25 if ld.procedimientos else 0.0) + (0.25 if has_inv else 0.1)),
                3,
            )
            cobertura_pruebas = round(ld.cobertura_reglas_en_pruebas, 3)
            reglas_ids = {r.id for r in ld.reglas_negocio}
            cubiertas_en_ses = {r for s in manual.sesiones for r in s.reglas_relacionadas if r in reglas_ids}
            consistencia_cruzada = round(len(cubiertas_en_ses) / len(reglas_ids), 3) if reglas_ids else 1.0
        else:
            logica_score = 0.0
            cobertura_pruebas = 0.0
            consistencia_cruzada = 0.0

        pendientes = len(manual.recolectar_todos_datos_requeridos())
        completitud = round(1.0 / (1.0 + 0.25 * pendientes), 3)

        metrics = {
            "pedagogia_score": pedagogia,
            "logica_dominio_score": logica_score,
            "cobertura_pruebas_score": cobertura_pruebas,
            "completitud_sin_vacios_score": completitud,
            "consistencia_cruzada_score": consistencia_cruzada,
        }
        overall = round(sum(metrics.values()) / len(metrics), 4)
        feedback: list[str] = []
        if pendientes > 0:
            feedback.append(f"Quedan {pendientes} etiquetas [DATO REQUERIDO] por resolver.")
        if ld and consistencia_cruzada < 1.0:
            feedback.append("Vincula todas las reglas de negocio en `reglas_relacionadas` de las unidades.")

        return EvaluationResult(
            passed_hard_gates=True,
            metrics=metrics,
            overall_score=overall,
            feedback=feedback,
        )


class GenericCLIAdapter(ProjectAdapter):
    """Adaptador genérico para enchufar cualquier proyecto externo (ej. AutoDesign) vía CLI JSON."""

    def __init__(self, command: list[str], cwd: str | None = None) -> None:
        self.command = command
        self.cwd = cwd

    def evaluate(self, artifact: Any) -> EvaluationResult:
        entrada = artifact if isinstance(artifact, str) else json.dumps(artifact, ensure_ascii=False)
        proc = subprocess.run(
            self.command,
            input=entrada,
            text=True,
            capture_output=True,
            cwd=self.cwd,
            check=False,
        )
        if proc.returncode != 0:
            return EvaluationResult(
                passed_hard_gates=False,
                errors=[proc.stderr.strip() or f"Comando falló con código {proc.returncode}"],
            )
        data = json.loads(proc.stdout)
        metrics = {str(k): float(v) for k, v in data.get("metrics", {}).items()}
        overall = round(sum(metrics.values()) / len(metrics), 4) if metrics else 0.0
        return EvaluationResult(
            passed_hard_gates=bool(data.get("passed", True)),
            metrics=metrics,
            overall_score=overall,
            feedback=list(data.get("feedback", [])),
            errors=list(data.get("errors", [])),
        )
