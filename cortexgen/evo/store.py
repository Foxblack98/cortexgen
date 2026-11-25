"""Almacén SQLite MAP-Elites ('Frankenstein') con genealogía multipadre."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any


class EvoStore:
    """Persistencia local en SQLite (CPU, $0) para candidatos evolutivos y campeones por dimensión."""

    def __init__(self, db_path: str | Path = ".cortexgen_evo.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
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
        limpios = {str(k): float(v) for k, v in metrics.items()}
        overall = round(sum(limpios.values()) / len(limpios), 4) if limpios else 0.0
        now = datetime.now(timezone.utc).isoformat()
        padres = [int(pid) for pid in (parent_ids or [])]

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO candidates (
                    project, created_at, summary, artifact_text,
                    metrics_json, overall_score, passed_hard_gates, parent_ids_json, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project.strip(),
                    now,
                    summary.strip(),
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
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        return self._row_to_dict(row) if row else None

    def list_candidates(self, project: str, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM candidates WHERE project = ? ORDER BY id DESC LIMIT ?",
                (project.strip(), limit),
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
