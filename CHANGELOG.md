# Changelog

All notable changes to **FitLogic Core API** are documented in this file.

## [3.0.0] - 2026-12-09
- Extracted zero-dependency `fitlogic` Python package (`SizingEngine`, `FootProfile`, `FeedbackStore`).
- Added `POST /api/v1/recommend-models` to rank all catalog models by fit score and comfort compatibility.
- Added CLI (`python -m fitlogic.cli` / `fitlogic`) and PEP 621 `pyproject.toml`.
- Added `CONTRIBUTING.md`, `CHANGELOG.md`, and expanded test suite to 24 automated tests.

## [2.3.0] - 2026-12-09
- Added live calibration dashboard (`/dashboard`) and `GET /api/v1/feedback/overview`.
- Added guided A4 paper foot-length measurement mode (`CM`) and in-app feedback buttons.

## [2.2.0] - 2026-12-09
- Added 1-line embeddable e-commerce widget (`/widget.js`).
- Added SQLite return-feedback endpoints (`/api/v1/feedback`, `/api/v1/feedback/stats`).
- Added `Dockerfile` and `render.yaml` for 1-click cloud deployment.

## [2.1.0] - 2026-12-09
- Focused UX on European sizing (EU) with half sizes, orthopedic insoles, sock thickness, and fit preference.
- Added visual fit gauge, `GET /api/v1/size-chart/{model_id}`, and `POST /api/v1/predict-batch`.

## [2.0.0] - 2026-12-09
- Replaced linear MVP formula with ISO 9407 Mondopoint conversion and externalized `catalog.json`.
- Added CORS, built-in frontend serving (`GET /`), and GitHub Actions CI.
