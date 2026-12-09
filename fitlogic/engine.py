"""Pure, zero-dependency footwear sizing engine (ISO 9407 Mondopoint)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog.json"


@dataclass(frozen=True)
class FootProfile:
    """Normalized user foot and sizing preferences."""

    reference_brand: str = "nike"
    reference_size: float = 42.0
    size_system: str = "EU"  # EU, CM, US_M, US_W, UK
    foot_width: str = "normal"  # normal, ancho, muy_ancho
    uses_insole: bool = False
    sock_thickness: str = "normal"  # fino, normal, grueso
    fit_preference: str = "estandar"  # ajustado, estandar, holgado


def to_mondopoint_cm(size: float, system: str = "EU") -> float:
    """Convert a footwear size into approximate foot length in cm (Mondopoint)."""
    sys_upper = system.strip().upper()
    if sys_upper == "CM":
        return float(size)
    if sys_upper == "EU":
        return (float(size) - 1.5) * (2.0 / 3.0)
    if sys_upper == "US_M":
        return 19.38 + float(size) * 0.8467
    if sys_upper == "US_W":
        return 19.38 + (float(size) - 1.5) * 0.8467
    if sys_upper == "UK":
        return 19.38 + (float(size) + 1.0) * 0.8467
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


class SizingEngine:
    """Extensible footwear sizing engine usable standalone or behind an API."""

    ALGORITHM_VERSION = "v3.0-eu-modular"

    def __init__(self, catalog: dict[str, Any] | None = None, catalog_path: str | Path | None = None) -> None:
        if catalog is not None:
            self.catalog = catalog
        else:
            path = Path(catalog_path) if catalog_path else DEFAULT_CATALOG_PATH
            with path.open("r", encoding="utf-8") as fh:
                self.catalog = json.load(fh)

    @property
    def models(self) -> dict[str, Any]:
        return self.catalog["models"]

    @property
    def brands(self) -> dict[str, Any]:
        return self.catalog["brands"]

    def get_model(self, model_id: str) -> dict[str, Any]:
        model_key = model_id.strip().lower()
        model = self.models.get(model_key)
        if not model:
            raise KeyError(f"Modelo '{model_id}' no encontrado en el catálogo")
        return model

    def predict(self, profile: FootProfile, target_model_id: str) -> dict[str, Any]:
        model_key = target_model_id.strip().lower()
        model = self.get_model(model_key)

        brand_key = profile.reference_brand.strip().lower()
        base_cm = to_mondopoint_cm(profile.reference_size, profile.size_system)
        brand_info = self.brands.get(brand_key, {"label": brand_key, "offset_cm": 0.0})
        brand_offset = 0.0 if profile.size_system.upper() == "CM" else float(brand_info["offset_cm"])
        estimated_foot_cm = base_cm + brand_offset

        width_info = self.catalog["width_adjustments_cm"][profile.foot_width]
        width_offset = float(width_info["offset_cm"])

        insole_offset = float(self.catalog["insole_adjustment_cm"]) if profile.uses_insole else 0.0
        sock_offset = float(self.catalog["sock_adjustments_cm"][profile.sock_thickness]["offset_cm"])
        pref_offset = float(self.catalog["fit_preferences_cm"][profile.fit_preference]["offset_cm"])
        last_offset = float(model.get("last_offset_cm", 0.0))

        effective_cm = estimated_foot_cm + width_offset + insole_offset + sock_offset + pref_offset + last_offset

        recommended_size, confidence, alternative_size, position_pct, size_range = match_size_from_chart(
            effective_cm, model["sizing_chart"]
        )

        if profile.size_system.upper() == "CM":
            reasoning = [f"Medida directa del pie (Folio A4 / CM): {base_cm:.2f} cm"]
        else:
            reasoning = [f"Base {profile.size_system} {profile.reference_size:g} → {base_cm:.2f} cm"]
            if brand_offset != 0.0:
                reasoning.append(f"Ajuste marca ({brand_info['label']}): {brand_offset:+.2f} cm")

        if width_offset != 0.0:
            reasoning.append(f"Ancho de pie ({profile.foot_width}): {width_offset:+.2f} cm")
        if insole_offset != 0.0:
            reasoning.append(f"Plantilla ortopédica propia: {insole_offset:+.2f} cm")
        if sock_offset != 0.0:
            reasoning.append(f"Calcetín ({profile.sock_thickness}): {sock_offset:+.2f} cm")
        if pref_offset != 0.0:
            reasoning.append(f"Preferencia de calce ({profile.fit_preference}): {pref_offset:+.2f} cm")
        if last_offset != 0.0:
            reasoning.append(f"Horma del modelo ({model['name']}): {last_offset:+.2f} cm")

        insole_note = None
        if profile.uses_insole:
            insole_note = (
                "Compatible: este modelo incluye plantilla extraíble para alojar tu plantilla ortopédica."
                if model.get("removable_insole")
                else "Aviso: este modelo no tiene plantilla extraíble."
            )

        return {
            "status": "success",
            "algorithm_version": self.ALGORITHM_VERSION,
            "input_analysis": {
                "brand_detected": brand_key,
                "size_system": profile.size_system,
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

    def recommend_best_models(self, profile: FootProfile) -> list[dict[str, Any]]:
        """Rank all catalog models for a given foot profile by fit centering and feature compatibility."""
        ranked: list[dict[str, Any]] = []
        for model_id, model in self.models.items():
            res = self.predict(profile, model_id)
            pred = res["prediction"]
            pos = pred["fit_position_pct"]

            if pos is None:
                score = 0
            else:
                # 100 points when perfectly centered (50%), decreasing toward edges
                centering_score = 100 - abs(pos - 50) * 1.2
                bonus = 0.0
                if profile.foot_width == "muy_ancho" and model.get("velcro_closure"):
                    bonus += 10.0
                if profile.uses_insole and model.get("removable_insole"):
                    bonus += 8.0
                score = int(round(max(0.0, min(100.0, centering_score + bonus))))

            ranked.append(
                {
                    "model_id": model_id,
                    "model_name": model["name"],
                    "type": model["type"],
                    "fit_score": score,
                    "recommended_size_eu": pred["recommended_size_eu"],
                    "fit_confidence": pred["fit_confidence"],
                    "fit_position_pct": pos,
                    "velcro_closure": bool(model.get("velcro_closure", False)),
                    "removable_insole": bool(model.get("removable_insole", False)),
                }
            )

        ranked.sort(key=lambda item: item["fit_score"], reverse=True)
        return ranked
