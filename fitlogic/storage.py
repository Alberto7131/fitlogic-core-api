"""Lightweight SQLite storage for customer fit feedback and auto-calibration stats."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "fitlogic_feedback.db"


def compute_stats_from_counts(counts: dict[str, int]) -> dict[str, Any]:
    total = sum(counts.values())
    perfect_pct = round((counts["perfect"] / total) * 100, 1) if total > 0 else None
    bias = (counts["too_small"] - counts["too_large"]) / total if total > 0 else 0.0
    suggested_offset_cm = 0.0
    if total >= 5:
        if bias >= 0.25:
            suggested_offset_cm = 0.15
        elif bias <= -0.25:
            suggested_offset_cm = -0.15
    return {
        "total_responses": total,
        "counts": counts,
        "perfect_fit_pct": perfect_pct,
        "suggested_last_offset_delta_cm": suggested_offset_cm,
    }


class FeedbackStore:
    """SQLite-backed store for recording and aggregating fit outcomes."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self._explicit_path = str(db_path) if db_path else None

    @property
    def db_path(self) -> str:
        if self._explicit_path:
            return self._explicit_path
        return os.getenv("FEEDBACK_DB_PATH", str(DEFAULT_DB_PATH))

    def init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fit_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    recommended_size_eu INTEGER NOT NULL,
                    outcome TEXT NOT NULL,
                    notes TEXT
                )
                """
            )
            conn.commit()

    def record(
        self,
        model_id: str,
        recommended_size_eu: int,
        outcome: str,
        notes: str | None = None,
    ) -> int:
        self.init_db()
        created_at = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO fit_feedback (created_at, model_id, recommended_size_eu, outcome, notes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (created_at, model_id, recommended_size_eu, outcome, notes),
            )
            conn.commit()
            return int(cur.lastrowid)

    def get_stats(self, model_id: str | None = None) -> dict[str, Any]:
        self.init_db()
        query = "SELECT outcome, COUNT(*) FROM fit_feedback"
        params: list[Any] = []
        if model_id:
            query += " WHERE model_id = ?"
            params.append(model_id.strip().lower())
        query += " GROUP BY outcome"

        counts = {"too_small": 0, "perfect": 0, "too_large": 0}
        with sqlite3.connect(self.db_path) as conn:
            for outcome, cnt in conn.execute(query, params).fetchall():
                if outcome in counts:
                    counts[outcome] = int(cnt)

        return {
            "model_id": model_id.strip().lower() if model_id else "all",
            **compute_stats_from_counts(counts),
        }

    def get_overview(self, catalog_models: dict[str, Any]) -> dict[str, Any]:
        self.init_db()
        per_model: dict[str, dict[str, int]] = {
            mid: {"too_small": 0, "perfect": 0, "too_large": 0}
            for mid in catalog_models.keys()
        }
        global_counts = {"too_small": 0, "perfect": 0, "too_large": 0}

        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT model_id, outcome, COUNT(*) FROM fit_feedback GROUP BY model_id, outcome"
            ).fetchall()
            for mid, outcome, cnt in rows:
                if outcome not in global_counts:
                    continue
                global_counts[outcome] += int(cnt)
                if mid in per_model:
                    per_model[mid][outcome] = int(cnt)

        models_summary = [
            {"model_id": mid, "model_name": info["name"], **compute_stats_from_counts(per_model[mid])}
            for mid, info in catalog_models.items()
        ]
        return {
            "global": compute_stats_from_counts(global_counts),
            "models": models_summary,
        }
