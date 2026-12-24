"""Almacén SQLite MAP-Elites ('Frankenstein') con genealogía multipadre."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
from typing import Any, Iterator


class EvoStore:
    """Persistencia local en SQLite (CPU, $0) para candidatos evolutivos y campeones por dimensión."""

    def __init__(self, db_path: str | Path = ".cortexgen_evo.db", *, create: bool = True) -> None:
        self.db_path = Path(db_path)
        self.create = create
        if create:
            if self.db_path.exists() and not self.db_path.is_file():
                raise ValueError(f"La ruta de base de datos no es un archivo regular: {self.db_path}")
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._init_schema()

    @contextmanager
    def _connect(self, *, read_only: bool = False) -> Iterator[sqlite3.Connection]:
        if read_only:
            if not self.db_path.is_file():
                raise FileNotFoundError(str(self.db_path))
            uri = self.db_path.resolve().as_uri() + "?mode=ro"
            conn = sqlite3.connect(uri, uri=True, timeout=5.0)
        else:
            if not self.create:
                raise sqlite3.OperationalError("EvoStore fue abierto en modo solo lectura")
            conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA busy_timeout = 5000")
            if not read_only:
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("PRAGMA synchronous = NORMAL")
            yield conn
            if read_only:
                conn.rollback()
            else:
                conn.commit()
        except Exception:
            try:
                conn.rollback()
            except sqlite3.Error:
                pass
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            try:
                conn.execute("PRAGMA journal_mode = WAL")
            except sqlite3.OperationalError:
                # Algunos sistemas de archivos (p.ej. ciertos montajes de red) no soportan WAL.
                pass
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS candidates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    artifact_text TEXT NOT NULL,
                    metrics_json TEXT NOT NULL,
                    overall_score REAL NOT NULL,
                    passed_hard_gates INTEGER NOT NULL,
                    parent_ids_json TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_candidates_project ON candidates(project, passed_hard_gates)"
            )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "project": row["project"],
            "created_at": row["created_at"],
            "summary": row["summary"],
            "artifact_text": row["artifact_text"],
            "metrics": json.loads(row["metrics_json"]),
            "overall_score": row["overall_score"],
            "passed_hard_gates": bool(row["passed_hard_gates"]),
            "parent_ids": json.loads(row["parent_ids_json"]),
            "notes": row["notes"],
        }

    def register_candidate(
        self,
        project: str,
        summary: str,
        artifact_text: str,
        metrics: dict[str, float],
        passed_hard_gates: bool = True,
        parent_ids: list[int] | None = None,
        notes: str = "",
    ) -> dict[str, Any]:
        proyecto_limpio = str(project).strip()
        resumen_limpio = str(summary).strip()
        if not proyecto_limpio:
            raise ValueError("El nombre del proyecto no puede estar vacío.")
        if not resumen_limpio:
            raise ValueError("El resumen del candidato no puede estar vacío.")

        limpios: dict[str, float] = {}
        for k, v in metrics.items():
            try:
                valor = float(v)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Métrica no numérica para '{k}': {v!r}") from exc
            if not math.isfinite(valor):
                raise ValueError(f"Métrica no finita para '{k}': {v!r}")
            limpios[str(k)] = valor
        overall = round(sum(limpios.values()) / len(limpios), 4) if limpios else 0.0

        padres: list[int] = []
        for pid in parent_ids or []:
            if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
                raise ValueError(f"parent_id inválido: {pid!r}")
            if pid not in padres:
                padres.append(pid)
        if padres:
            with self._connect(read_only=True) as conn:
                existentes = {
                    int(row["id"])
                    for row in conn.execute(
                        f"SELECT id FROM candidates WHERE id IN ({','.join('?' for _ in padres)})",
                        padres,
                    ).fetchall()
                }
            faltantes = [pid for pid in padres if pid not in existentes]
            if faltantes:
                raise ValueError(f"parent_ids inexistentes: {faltantes}")

        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO candidates (
                    project, created_at, summary, artifact_text,
                    metrics_json, overall_score, passed_hard_gates, parent_ids_json, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    proyecto_limpio,
                    now,
                    resumen_limpio,
                    artifact_text,
                    json.dumps(limpios, ensure_ascii=False),
                    overall,
                    1 if passed_hard_gates else 0,
                    json.dumps(padres),
                    notes,
                ),
            )
            cid = int(cur.lastrowid)
        return self.get_candidate(cid)  # type: ignore[return-value]

    def get_candidate(self, candidate_id: int) -> dict[str, Any] | None:
        if not self.db_path.is_file():
            return None
        with self._connect(read_only=True) as conn:
            row = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        return self._row_to_dict(row) if row else None

    def list_candidates(self, project: str, limit: int = 20) -> list[dict[str, Any]]:
        if not self.db_path.is_file():
            return []
        limite = max(1, min(int(limit), 500))
        with self._connect(read_only=True) as conn:
            rows = conn.execute(
                "SELECT * FROM candidates WHERE project = ? ORDER BY id DESC LIMIT ?",
                (str(project).strip(), limite),
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_elites_board(self, project: str) -> dict[str, Any]:
        """Devuelve el tablero MAP-Elites: campeón por cada dimensión + mejor global."""
        todos = self.list_candidates(project, limit=500)
        aprobados = [c for c in todos if c["passed_hard_gates"]]
        champions: dict[str, dict[str, Any]] = {}

        for cand in aprobados:
            for dim, val in cand["metrics"].items():
                actual = champions.get(dim)
                if actual is None or val > actual["score"] or (
                    val == actual["score"] and cand["overall_score"] > actual["overall_score"]
                ):
                    champions[dim] = {
                        "candidate_id": cand["id"],
                        "score": val,
                        "overall_score": cand["overall_score"],
                        "summary": cand["summary"],
                        "parent_ids": cand["parent_ids"],
                    }

        best_overall = max(aprobados, key=lambda c: c["overall_score"], default=None)
        return {
            "project": project,
            "total_candidates": len(todos),
            "passed_candidates": len(aprobados),
            "best_overall": (
                {
                    "candidate_id": best_overall["id"],
                    "overall_score": best_overall["overall_score"],
                    "summary": best_overall["summary"],
                    "metrics": best_overall["metrics"],
                }
                if best_overall
                else None
            ),
            "champions_by_dimension": champions,
        }
