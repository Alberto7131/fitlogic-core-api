from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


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


def test_predict_size_valid_request():
    payload = {
        "reference_brand": "nike",
        "reference_size": 41.0,
        "foot_width": "normal",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["prediction"]["model"] == "wallaby"
    assert body["prediction"]["recommended_size_eu"] == 43


def test_predict_size_wide_foot_adjustment():
    payload = {
        "reference_brand": "adidas",
        "reference_size": 41.0,
        "foot_width": "muy_ancho",
        "target_model_id": "wallaby",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert "velcro" in body["prediction"]["width_fit"].lower()


def test_predict_size_unknown_model_returns_404():
    payload = {
        "reference_brand": "nike",
        "reference_size": 42.0,
        "foot_width": "normal",
        "target_model_id": "nonexistent_model",
    }
    response = client.post("/api/v1/predict-size", json=payload)
    assert response.status_code == 404
