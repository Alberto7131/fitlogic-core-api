# FitLogic Core API

[![CI](https://github.com/Alberto7131/fitlogic-core-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Alberto7131/fitlogic-core-api/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An open-source **FastAPI** European footwear sizing engine built for comfort and retail e-commerce. It converts EU sizes (including half sizes like `41.5` or `42.5`) or direct **A4-paper foot measurements (cm)** into ISO 9407 Mondopoint recommendations, serves a **1-line embeddable widget**, and includes a live **return-feedback & auto-calibration dashboard**.

## Features

- **EU-First Sizing + A4 Paper Measurement Mode:** Calculate by reference brand/EU size (`36–47`) or via the built-in 3-step A4 paper foot-length guide (`CM`).
- **Real-World Fit Modifiers:** Brand offsets, foot width (`normal`, `ancho`, `muy_ancho`), orthopedic insoles (`uses_insole`), sock thickness (`fino`, `normal`, `grueso`), and fit preference (`ajustado`, `estandar`, `holgado`).
- **Live Calibration Dashboard (`/dashboard`):** Visual KPIs, per-model fit distribution (`too_small / perfect / too_large`), and automatic last-offset recalibration alerts powered by `/api/v1/feedback/overview`.
- **1-Line E-Commerce Widget (`/widget.js`):** Drop-in modal for Shopify, WooCommerce, or PrestaShop product pages.
- **Docker & Render Ready:** Includes `Dockerfile` and `render.yaml` for 1-click cloud deployment.
- **20 Automated Tests & CI:** Runs `pytest` on Python 3.11 and 3.12 via GitHub Actions.

## 1-Line E-Commerce Widget

```html
<script src="https://YOUR-FITLOGIC-URL/widget.js" data-model="wallaby" data-api="https://YOUR-FITLOGIC-URL"></script>
```

## Quick Start

```bash
git clone https://github.com/Alberto7131/fitlogic-core-api.git
cd fitlogic-core-api
pip install -r requirements.txt
uvicorn main:app --reload
```

- **Sizing Web UI (EU + A4 Mode):** `http://127.0.0.1:8000/`
- **Calibration Dashboard:** `http://127.0.0.1:8000/dashboard`
- **Swagger / OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Embeddable Widget:** `http://127.0.0.1:8000/widget.js`

## Running Tests

```bash
pip install pytest "httpx<0.28"
pytest -v
```

## License

This project is licensed under the [MIT License](LICENSE).
