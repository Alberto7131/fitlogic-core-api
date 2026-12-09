from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from fitlogic import FeedbackStore, FootProfile, SizingEngine, __version__

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
INDEX_PATH = BASE_DIR / "index.html"
DASHBOARD_PATH = BASE_DIR / "dashboard.html"
WIDGET_PATH = BASE_DIR / "widget.js"

engine = SizingEngine()
feedback_store = FeedbackStore()
feedback_store.init_db()

app = FastAPI(
    title=os.getenv("PROJECT_NAME", "FitLogic Core API"),
    version=__version__,
    description=(
        "Modular open-source European footwear sizing engine (ISO 9407 Mondopoint) with "
        "multi-model fit ranking, A4 foot measurement, embeddable widget, and calibration dashboard."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class FootProfileInput(BaseModel):
    reference_brand: str = Field(default="nike", min_length=1, examples=["nike"])
    reference_size: float = Field(..., gt=0, le=60, examples=[42.0])
    size_system: Literal["EU", "CM", "US_M", "US_W", "UK"] = Field(
        default="EU",
        description="Sizing standard (default: EU). Supports half sizes like 41.5 or 42.5.",
    )
    foot_width: Literal["normal", "ancho", "muy_ancho"] = Field(default="normal")
    uses_insole: bool = Field(default=False, description="Whether the user wears a custom orthopedic insole.")
    sock_thickness: Literal["fino", "normal", "grueso"] = Field(default="normal")
    fit_preference: Literal["ajustado", "estandar", "holgado"] = Field(default="estandar")

    def to_domain(self) -> FootProfile:
        return FootProfile(
            reference_brand=self.reference_brand,
            reference_size=self.reference_size,
            size_system=self.size_system,
            foot_width=self.foot_width,
            uses_insole=self.uses_insole,
            sock_thickness=self.sock_thickness,
            fit_preference=self.fit_preference,
        )


class UserInput(FootProfileInput):
    target_model_id: str = Field(default="wallaby", min_length=1)


class BatchPredictRequest(BaseModel):
    items: list[UserInput] = Field(..., min_length=1, max_length=100)


class FitFeedbackInput(BaseModel):
    model_id: str = Field(..., min_length=1, examples=["wallaby"])
    recommended_size_eu: int = Field(..., ge=30, le=55, examples=[42])
    outcome: Literal["too_small", "perfect", "too_large"]
    notes: str | None = Field(default=None, max_length=300)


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
        "models_loaded": len(engine.models),
    }


@app.get("/api/v1/catalog")
async def get_catalog():
    return {
        "version": engine.catalog["version"],
        "brands": [
            {"id": bid, "label": info["label"], "offset_cm": info["offset_cm"]}
            for bid, info in engine.brands.items()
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
            for mid, info in engine.models.items()
        ],
        "width_options": list(engine.catalog["width_adjustments_cm"].keys()),
        "sock_options": list(engine.catalog["sock_adjustments_cm"].keys()),
        "fit_preferences": list(engine.catalog["fit_preferences_cm"].keys()),
        "size_systems": ["EU", "CM", "US_M", "US_W", "UK"],
    }


@app.get("/api/v1/size-chart/{model_id}")
async def get_size_chart(model_id: str):
    try:
        model = engine.get_model(model_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    rows = [
        {"size_eu": int(size_eu), "min_cm": bounds[0], "max_cm": bounds[1]}
        for size_eu, bounds in sorted(model["sizing_chart"].items(), key=lambda x: int(x[0]))
    ]
    return {
        "model_id": model_id.strip().lower(),
        "model_name": model["name"],
        "type": model["type"],
        "removable_insole": model.get("removable_insole", False),
        "velcro_closure": model.get("velcro_closure", False),
        "sizes": rows,
    }


@app.post("/api/v1/predict-size")
async def predict_fit(data: UserInput):
    try:
        return engine.predict(data.to_domain(), data.target_model_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/v1/recommend-models")
async def recommend_models(data: FootProfileInput):
    ranked = engine.recommend_best_models(data.to_domain())
    return {
        "status": "success",
        "algorithm_version": engine.ALGORITHM_VERSION,
        "count": len(ranked),
        "recommendations": ranked,
    }


@app.post("/api/v1/predict-batch")
async def predict_batch(payload: BatchPredictRequest):
    results: list[dict[str, Any]] = []
    for idx, item in enumerate(payload.items):
        try:
            pred = engine.predict(item.to_domain(), item.target_model_id)
            results.append({"index": idx, "ok": True, "result": pred})
        except KeyError as exc:
            results.append({"index": idx, "ok": False, "error": str(exc)})
    return {"count": len(results), "results": results}


@app.post("/api/v1/feedback")
async def record_feedback(payload: FitFeedbackInput):
    model_key = payload.model_id.strip().lower()
    if model_key not in engine.models:
        raise HTTPException(status_code=404, detail=f"Modelo '{payload.model_id}' no encontrado en el catálogo")

    feedback_id = feedback_store.record(
        model_id=model_key,
        recommended_size_eu=payload.recommended_size_eu,
        outcome=payload.outcome,
        notes=payload.notes,
    )
    return {
        "status": "recorded",
        "id": feedback_id,
        "model_id": model_key,
        "outcome": payload.outcome,
    }


@app.get("/api/v1/feedback/stats")
async def get_feedback_stats(model_id: str | None = None):
    return feedback_store.get_stats(model_id=model_id)


@app.get("/api/v1/feedback/overview")
async def get_feedback_overview():
    return feedback_store.get_overview(engine.models)
