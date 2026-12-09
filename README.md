# FitLogic Core (`fitlogic-core`)

[![CI](https://github.com/Alberto7131/fitlogic-core-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Alberto7131/fitlogic-core-api/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An open-source **Python library, CLI, and FastAPI service** for European footwear sizing (ISO 9407 Mondopoint). Use the zero-dependency `fitlogic` package directly in Python, run it from the CLI, or deploy the REST API + 1-line e-commerce widget + live calibration dashboard.

## Features

- **Zero-Dependency Python Library (`fitlogic`):** Import `SizingEngine` and `FootProfile` in Django, Flask, notebooks, or return-analytics pipelines without FastAPI.
- **Multi-Model Fit Ranking (`POST /api/v1/recommend-models`):** Ranks all catalog models by fit centering + velcro/insole compatibility for a given foot profile.
- **EU-First Sizing + A4 Paper Measurement Mode:** Full & half EU sizes (`36–47`), direct `CM` foot measurement, and optional `US/UK`.
- **Real-World Fit Modifiers:** Brand offsets, foot width, custom orthopedic insoles, sock thickness, and fit preference.
- **Live Calibration Dashboard (`/dashboard`) & 1-Line Widget (`/widget.js`):** Drop into Shopify/WooCommerce/PrestaShop and monitor real fit accuracy & last-offset recalibration alerts.
- **25 Automated Tests & CI:** Runs `pytest` on Python 3.11 and 3.12 via GitHub Actions.

## 1. Use as a Python Library (Zero Dependencies)

```python
from fitlogic import FootProfile, SizingEngine

engine = SizingEngine()
profile = FootProfile(
    reference_brand="nike",
    reference_size=42.0,
    foot_width="muy_ancho",
    uses_insole=True,
)

# Predict size for one model
print(engine.predict(profile, "wallaby")["prediction"])

# Rank all models in catalog.json for this foot profile
print(engine.recommend_best_models(profile))
```

## 2. Use from the CLI

```bash
python -m fitlogic.cli --brand nike --size 42 --width muy_ancho --insole --model wallaby
python -m fitlogic.cli --brand nike --size 42 --rank-all
```

## 3. Run the FastAPI Service & Web UI

```bash
git clone https://github.com/Alberto7131/fitlogic-core-api.git
cd fitlogic-core-api
pip install -e ".[api]"
uvicorn main:app --reload
```

- **Sizing Web UI (EU + A4 Mode):** `http://127.0.0.1:8000/`
- **Calibration Dashboard:** `http://127.0.0.1:8000/dashboard`
- **Swagger / OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Embeddable Widget:** `http://127.0.0.1:8000/widget.js`

## 1-Line E-Commerce Widget

```html
<script src="https://YOUR-FITLOGIC-URL/widget.js" data-model="wallaby" data-api="https://YOUR-FITLOGIC-URL"></script>
```

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for architecture details and easy first PRs (such as adding brands or models to `catalog.json`).

## License

This project is licensed under the [MIT License](LICENSE).
