# FitLogic Core API

[![CI](https://github.com/Alberto7131/fitlogic-core-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Alberto7131/fitlogic-core-api/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An open-source **FastAPI** European footwear sizing engine built for comfort and retail e-commerce. It converts EU sizes (including half sizes like `41.5` or `42.5`, plus optional CM/US/UK) into ISO 9407 Mondopoint centimeters, applies real-world fit modifiers, serves a **1-line embeddable e-commerce widget**, and collects **return feedback** to auto-calibrate footwear lasts.

## Features

- **EU-First Sizing Engine (ISO 9407 Mondopoint):** Full & half EU sizes (`36–47`) + optional `CM`, `US_M`, `US_W`, `UK`.
- **Real-World Fit Modifiers:** Brand offsets, foot width (`normal`, `ancho`, `muy_ancho`), orthopedic insoles (`uses_insole`), sock thickness (`fino`, `normal`, `grueso`), and fit preference (`ajustado`, `estandar`, `holgado`).
- **1-Line E-Commerce Widget (`/widget.js`):** Drop-in modal for Shopify, WooCommerce, or PrestaShop product pages.
- **Return Feedback & Auto-Calibration:** `POST /api/v1/feedback` and `GET /api/v1/feedback/stats` (SQLite-backed, zero external DB needed) suggest last-offset adjustments from real customer fit outcomes.
- **Docker & Render Ready:** Includes `Dockerfile` and `render.yaml` for 1-click cloud deployment.
- **18 Automated Tests & CI:** Runs `pytest` on Python 3.11 and 3.12 via GitHub Actions.

## 1-Line E-Commerce Widget

Paste this into any Shopify, WooCommerce, or PrestaShop product template:

```html
<script src="https://YOUR-FITLOGIC-URL/widget.js" data-model="wallaby" data-api="https://YOUR-FITLOGIC-URL"></script>
```

## Quick Start (Local)

```bash
git clone https://github.com/Alberto7131/fitlogic-core-api.git
cd fitlogic-core-api
pip install -r requirements.txt
uvicorn main:app --reload
```

- **Web UI:** `http://127.0.0.1:8000/`
- **Swagger / OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Embeddable Widget:** `http://127.0.0.1:8000/widget.js`
- **Feedback Stats:** `http://127.0.0.1:8000/api/v1/feedback/stats`

## Quick Start (Docker)

```bash
docker build -t fitlogic-core-api .
docker run -p 8000:8000 fitlogic-core-api
```

## Running Tests

```bash
pip install pytest "httpx<0.28"
pytest -v
```

## License

This project is licensed under the [MIT License](LICENSE).
