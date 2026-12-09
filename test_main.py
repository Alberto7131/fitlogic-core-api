from fastapi.testclient import TestClient

from fitlogic import FootProfile, SizingEngine, to_mondopoint_cm
from fitlogic.cli import main as cli_main
from main import app

client = TestClient(app)


# --- Pure Python Library Tests (no FastAPI required) ---


def test_standalone_engine_import_and_predict():
    engine = SizingEngine()
    profile = FootProfile(reference_brand="nike", reference_size=42.0, foot_width="normal")
    res = engine.predict(profile, "wallaby")
    assert res["algorithm_version"] == "v3.0-eu-modular"
    assert res["prediction"]["recommended_size_eu"] == 42
    assert res["prediction"]["fit_position_pct"] == 50


def test_standalone_engine_recommends_velcro_model_for_wide_foot():
    engine = SizingEngine()
    profile = FootProfile(reference_brand="nike", reference_size=42.0, foot_width="muy_ancho", uses_insole=True)
    ranked = engine.recommend_best_models(profile)
    assert len(ranked) == 3
    assert ranked[0]["fit_score"] >= ranked[1]["fit_score"] >= ranked[2]["fit_score"]
    assert ranked[0]["velcro_closure"] is True


def test_mondopoint_conversion_units():
    assert round(to_mondopoint_cm(42.0, "EU"), 2) == 27.0
    assert round(to_mondopoint_cm(27.0, "CM"), 2) == 27.0
    assert round(to_mondopoint_cm(9.0, "US_M"), 2) == 27.0


def test_cli_single_and_rank_all(capsys):
    exit_code = cli_main(["--brand", "nike", "--size", "42", "--model", "wallaby"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "EU Size: 42" in out

    exit_code_rank = cli_main(["--brand", "nike", "--size", "42", "--rank-all"])
    assert exit_code_rank == 0
    out_rank = capsys.readouterr().out
    assert "Wallaby Sanit" in out_rank


# --- FastAPI Web & API Tests ---


def test_serves_frontend_html():
    response = client.get("/")
    assert response.status_code == 200
    assert "FitLogic AI" in response.text
    assert "Folio A4" in response.text


def test_serves_dashboard_html():
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "FitLogic Analytics" in response.text


def test_serves_embeddable_widget_js():
    response = client.get("/widget.js")
    assert response.status_code == 200
    assert "FitLogic" in response.text
    assert "/api/v1/predict-size" in response.text


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "3.0.0"
    assert body["models_loaded"] >= 3


def test_catalog_endpoint():
    response = client.get("/api/v1/catalog")
    assert response.status_code == 200
    body = response.json()
    assert {"wallaby", "sanit_pro", "comfort_walk"}.issubset({m["id"] for m in body["models"]})
    assert {"nike", "adidas", "dress_shoe"}.issubset({b["id"] for b in body["brands"]})
    assert body["sock_options"] == ["fino", "normal", "grueso"]


def test_size_chart_endpoint():
    response = client.get("/api/v1/size-chart/wallaby")
    assert response.status_code == 200
    body = response.json()
    assert body["model_id"] == "wallaby"
    assert len(body["sizes"]) == 12
    assert body["sizes"][0]["size_eu"] == 36
    assert body["sizes"][-1]["size_eu"] == 47


def test_size_chart_unknown_model_returns_404():
    response = client.get("/api/v1/size-chart/unknown_shoe")
    assert response.status_code == 404


def test_cors_headers_present():
    response = client.options(
        "/api/v1/predict-size",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "*"


def test_predict_size_eu_nike_42_exact_center():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "foot_width": "normal",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["algorithm_version"] == "v3.0-eu-modular"
    assert body["input_analysis"]["estimated_foot_length_cm"] == 27.0
    assert body["prediction"]["recommended_size_eu"] == 42
    assert body["prediction"]["fit_confidence"] == "high"
    assert body["prediction"]["fit_position_pct"] == 50


def test_recommend_models_endpoint():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "foot_width": "muy_ancho",
        "uses_insole": True,
    }
    response = client.post("/api/v1/recommend-models", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    recs = body["recommendations"]
    assert recs[0]["fit_score"] >= recs[1]["fit_score"] >= recs[2]["fit_score"]


def test_predict_size_a4_cm_ignores_brand_offset():
    payload = {
        "reference_brand": "adidas",
        "reference_size": 27.0,
        "size_system": "CM",
        "foot_width": "normal",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["input_analysis"]["breakdown_cm"]["brand_offset_cm"] == 0.0
    assert body["prediction"]["recommended_size_eu"] == 42


def test_predict_size_eu_half_size_flags_boundary():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.5,
        "foot_width": "normal",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["recommended_size_eu"] == 43
    assert body["prediction"]["fit_confidence"] == "medium"
    assert body["prediction"]["alternative_size_eu"] == 42


def test_predict_size_with_orthopedic_insole_upsizes():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "uses_insole": True,
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["recommended_size_eu"] == 43
    assert "plantilla extraíble" in body["prediction"]["insole_note"].lower()
    assert body["input_analysis"]["breakdown_cm"]["insole_offset_cm"] == 0.35


def test_predict_size_with_thick_socks_and_roomy_preference():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "sock_thickness": "grueso",
        "fit_preference": "holgado",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["recommended_size_eu"] == 43
    assert body["input_analysis"]["effective_fit_length_cm"] == 27.45


def test_predict_size_wide_foot_adjustment():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "foot_width": "muy_ancho",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["recommended_size_eu"] == 43
    assert "velcro" in body["prediction"]["width_fit"].lower()


def test_predict_size_out_of_range():
    payload = {
        "reference_brand": "nike",
        "reference_size": 55.0,
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["recommended_size_eu"] == "Consultar Especialista"
    assert body["prediction"]["fit_confidence"] == "out_of_range"
    assert body["prediction"]["fit_position_pct"] is None


def test_predict_batch_endpoint():
    payload = {
        "items": [
            {"reference_brand": "nike", "reference_size": 42.0, "target_model_id": "wallaby"},
            {"reference_brand": "adidas", "reference_size": 40.0, "uses_insole": True, "target_model_id": "comfort_walk"},
            {"reference_brand": "nike", "reference_size": 42.0, "target_model_id": "missing_model"},
        ]
    }
    response = client.post("/api/v1/predict-batch", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert body["results"][0]["ok"] is True
    assert body["results"][0]["result"]["prediction"]["recommended_size_eu"] == 42
    assert body["results"][1]["ok"] is True
    assert body["results"][2]["ok"] is False


def test_feedback_record_stats_and_overview(monkeypatch, tmp_path):
    db_file = tmp_path / "test_feedback.db"
    monkeypatch.setenv("FEEDBACK_DB_PATH", str(db_file))

    for outcome in ["too_small", "too_small", "too_small", "perfect", "perfect"]:
        res = client.post(
            "/api/v1/feedback",
            json={"model_id": "wallaby", "recommended_size_eu": 42, "outcome": outcome},
        )
        assert res.status_code == 200
        assert res.json()["status"] == "recorded"

    stats = client.get("/api/v1/feedback/stats?model_id=wallaby")
    assert stats.status_code == 200
    body = stats.json()
    assert body["total_responses"] == 5
    assert body["counts"]["too_small"] == 3
    assert body["perfect_fit_pct"] == 40.0
    assert body["suggested_last_offset_delta_cm"] == 0.15

    overview = client.get("/api/v1/feedback/overview")
    assert overview.status_code == 200
    ov = overview.json()
    assert ov["global"]["total_responses"] == 5
    assert len(ov["models"]) == 3


def test_feedback_invalid_outcome_returns_422():
    res = client.post(
        "/api/v1/feedback",
        json={"model_id": "wallaby", "recommended_size_eu": 42, "outcome": "invalid"},
    )
    assert res.status_code == 422


def test_predict_size_invalid_width_returns_422():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "foot_width": "extra_gigante",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 422


def test_predict_size_unknown_model_returns_404():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "target_model_id": "nonexistent_model",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 404
