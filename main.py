from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
CATALOG_PATH = BASE_DIR / "catalog.json"
INDEX_PATH = BASE_DIR / "index.html"
DASHBOARD_PATH = BASE_DIR / "dashboard.html"
WIDGET_PATH = BASE_DIR / "widget.js"


def get_db_path() -> str:
    return os.getenv("FEEDBACK_DB_PATH", str(BASE_DIR / "fitlogic_feedback.db"))


def init_feedback_db(db_path: str | None = None) -> None:
    path = db_path or get_db_path()
    with sqlite3.connect(path) as conn:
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


def load_catalog() -> dict[str, Any]:
    with CATALOG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


CATALOG = load_catalog()
init_feedback_db()

app = FastAPI(
    title=os.getenv("PROJECT_NAME", "FitLogic Core API"),
    version="2.3.0",
    description=(
        "Open-source European footwear sizing engine with ISO 9407 Mondopoint conversion, "
        "orthopedic insole/sock/width modifiers, A4 foot-length measurement mode, embeddable widget, "
        "and a live return-feedback calibration dashboard."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UserInput(BaseModel):
    reference_brand: str = Field(..., min_length=1, examples=["nike"])
    reference_size: float = Field(..., gt=0, le=60, examples=[42.0])
    size_system: Literal["EU", "CM", "US_M", "US_W", "UK"] = Field(
        default="EU",
        description="Sizing standard (default: EU). Supports half sizes like 41.5 or 42.5.",
    )
    foot_width: Literal["normal", "ancho", "muy_ancho"] = Field(default="normal")
    uses_insole: bool = Field(
        default=False,
        description="Whether the user wears a custom orthopedic insole.",
    )
    sock_thickness: Literal["fino", "normal", "grueso"] = Field(default="normal")
    fit_preference: Literal["ajustado", "estandar", "holgado"] = Field(default="estandar")
    target_model_id: str = Field(default="wallaby", min_length=1)


class BatchPredictRequest(BaseModel):
    items: list[UserInput] = Field(..., min_length=1, max_length=100)


class FitFeedbackInput(BaseModel):
    model_id: str = Field(..., min_length=1, examples=["wallaby"])
    recommended_size_eu: int = Field(..., ge=30, le=55, examples=[42])
    outcome: Literal["too_small", "perfect", "too_large"]
    notes: str | None = Field(default=None, max_length=300)


def to_mondopoint_cm(size: float, system: str) -> float:
    """Convert a footwear size into approximate foot length in cm (Mondopoint)."""
    if system == "CM":
        return size
    if system == "EU":
        return (size - 1.5) * (2.0 / 3.0)
    if system == "US_M":
        return 19.38 + size * 0.8467
    if system == "US_W":
        return 19.38 + (size - 1.5) * 0.8467
    if system == "UK":
        return 19.38 + (size + 1.0) * 0.8467
    raise ValueError(f"Unsupported size_system: {system}")


def match_size_from_chart(
    target_cm: float, sizing_chart: dict[str, list[float]]
) -> tuple[int | None, str, int | None, int | None, list[float] | None]:
    """
    Match target length (cm) against a model's EU sizing chart.
    Returns (recommended_size_eu, confidence, alternative_size_eu, fit_position_pct, size_range_cm).
    """
    sorted_entries = sorted(
        ((int(size_key), float(bounds[0]), float(bounds[1])) for size_key, bounds in sizing_chart.items()),
        key=lambda item: item[0],
    )

    for idx, (size_eu, min_cm, max_cm) in enumerate(sorted_entries):
        is_last = idx == len(sorted_entries) - 1
        in_range = (min_cm <= target_cm <= max_cm) if is_last else (min_cm <= target_cm < max_cm)
        if not in_range:
            continue

        span = max_cm - min_cm
        margin_low = target_cm - min_cm
        margin_high = max_cm - target_cm
        boundary_threshold = span * 0.18
        position_pct = int(round(max(0.0, min(1.0, margin_low / span)) * 100)) if span > 0 else 50

        if margin_high <= boundary_threshold and idx + 1 < len(sorted_entries):
            return size_eu, "medium", sorted_entries[idx + 1][0], position_pct, [min_cm, max_cm]
        if margin_low <= boundary_threshold and idx - 1 >= 0:
            return size_eu, "medium", sorted_entries[idx - 1][0], position_pct, [min_cm, max_cm]
        return size_eu, "high", None, position_pct, [min_cm, max_cm]

    return None, "out_of_range", None, None, None


def compute_prediction(data: UserInput) -> dict[str, Any]:
    brand_key = data.reference_brand.strip().lower()
    model_key = data.target_model_id.strip().lower()

    model = CATALOG["models"].get(model_key)
    if not model:
        raise HTTPException(status_code=404, detail=f"Modelo '{data.target_model_id}' no encontrado en el catálogo")

    base_cm = to_mondopoint_cm(data.reference_size, data.size_system)
    brand_info = CATALOG["brands"].get(brand_key, {"label": brand_key, "offset_cm": 0.0})
    brand_offset = 0.0 if data.size_system == "CM" else float(brand_info["offset_cm"])
    estimated_foot_cm = base_cm + brand_offset

    width_info = CATALOG["width_adjustments_cm"][data.foot_width]
    width_offset = float(width_info["offset_cm"])

    insole_offset = float(CATALOG["insole_adjustment_cm"]) if data.uses_insole else 0.0
    sock_offset = float(CATALOG["sock_adjustments_cm"][data.sock_thickness]["offset_cm"])
    pref_offset = float(CATALOG["fit_preferences_cm"][data.fit_preference]["offset_cm"])
    last_offset = float(model.get("last_offset_cm", 0.0))

    effective_cm = estimated_foot_cm + width_offset + insole_offset + sock_offset + pref_offset + last_offset

    recommended_size, confidence, alternative_size, position_pct, size_range = match_size_from_chart(
        effective_cm, model["sizing_chart"]
    )

    if data.size_system == "CM":
        reasoning = [f"Medida directa del pie (Folio A4 / CM): {base_cm:.2f} cm"]
    else:
        reasoning = [f"Base {data.size_system} {data.reference_size:g} → {base_cm:.2f} cm"]
        if brand_offset != 0.0:
            reasoning.append(f"Ajuste marca ({brand_info['label']}): {brand_offset:+.2f} cm")

    if width_offset != 0.0:
        reasoning.append(f"Ancho de pie ({data.foot_width}): {width_offset:+.2f} cm")
    if insole_offset != 0.0:
        reasoning.append(f"Plantilla ortopédica propia: {insole_offset:+.2f} cm")
    if sock_offset != 0.0:
        reasoning.append(f"Calcetín ({data.sock_thickness}): {sock_offset:+.2f} cm")
    if pref_offset != 0.0:
        reasoning.append(f"Preferencia de calce ({data.fit_preference}): {pref_offset:+.2f} cm")
    if last_offset != 0.0:
        reasoning.append(f"Horma del modelo ({model['name']}): {last_offset:+.2f} cm")

    insole_note = None
    if data.uses_insole:
        insole_note = (
            "Compatible: este modelo incluye plantilla extraíble para alojar tu plantilla ortopédica."
            if model.get("removable_insole")
            else "Aviso: este modelo no tiene plantilla extraíble."
        )

    return {
        "status": "success",
        "algorithm_version": "v2.3-eu-comfort",
        "input_analysis": {
            "brand_detected": brand_key,
            "size_system": data.size_system,
            "estimated_foot_length_cm": round(estimated_foot_cm, 2),
            "effective_fit_length_cm": round(effective_cm, 2),
            "breakdown_cm": {
                "base_cm": round(base_cm, 2),
                "brand_offset_cm": brand_offset,
                "width_offset_cm": width_offset,
                "insole_offset_cm": insole_offset,
                "sock_offset_cm": sock_offset,
                "preference_offset_cm": pref_offset,
                "model_last_offset_cm": last_offset,
            },
        },
        "prediction": {
            "recommended_size_eu": recommended_size if recommended_size is not None else "Consultar Especialista",
            "alternative_size_eu": alternative_size,
            "fit_confidence": confidence,
            "fit_position_pct": position_pct,
            "size_range_cm": size_range,
            "model": model_key,
            "model_name": model["name"],
            "width_fit": width_info["note"],
            "insole_note": insole_note,
            "reasoning": reasoning,
        },
    }


def _compute_stats_from_counts(counts: dict[str, int]) -> dict[str, Any]:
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


@app.get("/", include_in_schema=False)
async def serve_frontend():
    if not INDEX_PATH.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found")
    return FileResponse(INDEX_PATH)


@app.get("/dashboard", include_in_schema=False)
async def serve_dashboard():
    if not DASHBOARD_PATH.exists():
        raise HTTPException(status_code=404, detail="Dashboard dashboard.html not found")
    return FileResponse(DASHBOARD_PATH)


@app.get("/widget.js", include_in_schema=False)
async def serve_widget():
    if not WIDGET_PATH.exists():
        raise HTTPException(status_code=404, detail="Widget widget.js not found")
    return FileResponse(WIDGET_PATH, media_type="application/javascript")


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": app.title,
        "version": app.version,
        "models_loaded": len(CATALOG["models"]),
    }


@app.get("/api/v1/catalog")
async def get_catalog():
    return {
        "version": CATALOG["version"],
        "brands": [
            {"id": bid, "label": info["label"], "offset_cm": info["offset_cm"]}
            for bid, info in CATALOG["brands"].items()
        ],
        "models": [
            {
                "id": mid,
                "name": info["name"],
                "type": info["type"],
                "removable_insole": info.get("removable_insole", False),
                "velcro_closure": info.get("velcro_closure", False),
                "sizes_eu": sorted(int(k) for k in info["sizing_chart"].keys()),
            }
            for mid, info in CATALOG["models"].items()
        ],
        "width_options": list(CATALOG["width_adjustments_cm"].keys()),
        "sock_options": list(CATALOG["sock_adjustments_cm"].keys()),
        "fit_preferences": list(CATALOG["fit_preferences_cm"].keys()),
        "size_systems": ["EU", "CM", "US_M", "US_W", "UK"],
    }


@app.get("/api/v1/size-chart/{model_id}")
async def get_size_chart(model_id: str):
    model_key = model_id.strip().lower()
    model = CATALOG["models"].get(model_key)
    if not model:
        raise HTTPException(status_code=404, detail=f"Modelo '{model_id}' no encontrado en el catálogo")

    rows = [
        {"size_eu": int(size_eu), "min_cm": bounds[0], "max_cm": bounds[1]}
        for size_eu, bounds in sorted(model["sizing_chart"].items(), key=lambda x: int(x[0]))
    ]
    return {
        "model_id": model_key,
        "model_name": model["name"],
        "type": model["type"],
        "removable_insole": model.get("removable_insole", False),
        "velcro_closure": model.get("velcro_closure", False),
        "sizes": rows,
    }


@app.post("/api/v1/predict-size")
async def predict_fit(data: UserInput):
    return compute_prediction(data)


@app.post("/api/v1/predict-batch")
async def predict_batch(payload: BatchPredictRequest):
    results: list[dict[str, Any]] = []
    for idx, item in enumerate(payload.items):
        try:
            pred = compute_prediction(item)
            results.append({"index": idx, "ok": True, "result": pred})
        except HTTPException as exc:
            results.append({"index": idx, "ok": False, "error": exc.detail})
    return {"count": len(results), "results": results}


@app.post("/api/v1/feedback")
async def record_feedback(payload: FitFeedbackInput):
    model_key = payload.model_id.strip().lower()
    if model_key not in CATALOG["models"]:
        raise HTTPException(status_code=404, detail=f"Modelo '{payload.model_id}' no encontrado en el catálogo")

    db_path = get_db_path()
    init_feedback_db(db_path)
    created_at = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO fit_feedback (created_at, model_id, recommended_size_eu, outcome, notes)
            VALUES (?, ?, ?, ?, ?)
            """,
            (created_at, model_key, payload.recommended_size_eu, payload.outcome, payload.notes),
        )
        conn.commit()
        feedback_id = cur.lastrowid

    return {
        "status": "recorded",
        "id": feedback_id,
        "model_id": model_key,
        "outcome": payload.outcome,
    }


@app.get("/api/v1/feedback/stats")
async def get_feedback_stats(model_id: str | None = None):
    db_path = get_db_path()
    init_feedback_db(db_path)

    query = "SELECT outcome, COUNT(*) FROM fit_feedback"
    params: list[Any] = []
    if model_id:
        query += " WHERE model_id = ?"
        params.append(model_id.strip().lower())
    query += " GROUP BY outcome"

    counts = {"too_small": 0, "perfect": 0, "too_large": 0}
    with sqlite3.connect(db_path) as conn:
        for outcome, cnt in conn.execute(query, params).fetchall():
            if outcome in counts:
                counts[outcome] = int(cnt)

    stats = _compute_stats_from_counts(counts)
    return {
        "model_id": model_id.strip().lower() if model_id else "all",
        **stats,
    }


@app.get("/api/v1/feedback/overview")
async def get_feedback_overview():
    db_path = get_db_path()
    init_feedback_db(db_path)

    per_model: dict[str, dict[str, int]] = {
        mid: {"too_small": 0, "perfect": 0, "too_large": 0}
        for mid in CATALOG["models"].keys()
    }
    global_counts = {"too_small": 0, "perfect": 0, "too_large": 0}

    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT model_id, outcome, COUNT(*) FROM fit_feedback GROUP BY model_id, outcome"
        ).fetchall()
        for mid, outcome, cnt in rows:
            if outcome not in global_counts:
                continue
            global_counts[outcome] += int(cnt)
            if mid in per_model:
                per_model[mid][outcome] = int(cnt)

    models_summary = []
    for mid, info in CATALOG["models"].items():
        stats = _compute_stats_from_counts(per_model[mid])
        models_summary.append({"model_id": mid, "model_name": info["name"], **stats})

    return {
        "global": _compute_stats_from_counts(global_counts),
        "models": models_summary,
    }
