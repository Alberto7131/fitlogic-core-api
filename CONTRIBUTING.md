# Contributing to FitLogic Core API

Thank you for considering contributing to **FitLogic Core**! Whether you want to add new footwear brands/models, refine Mondopoint conversion curves, improve the embeddable widget, or add storage backends, all contributions are welcome.

## Architecture Overview

- `fitlogic/engine.py` — Pure, zero-dependency Python sizing engine (`SizingEngine`, `FootProfile`, `to_mondopoint_cm`). Keep this module free of web-framework imports so it can be embedded anywhere.
- `fitlogic/storage.py` — SQLite feedback & auto-calibration store (`FeedbackStore`).
- `fitlogic/cli.py` — Command-line interface (`python -m fitlogic.cli`).
- `catalog.json` — Extensible footwear brands, offsets, width/sock/insole modifiers, and EU sizing charts.
- `main.py` — Thin FastAPI layer exposing REST endpoints, `/dashboard`, and `/widget.js`.

## Easy First Contributions

1. **Add a brand or footwear model to `catalog.json`:** Include realistic EU-to-cm intervals and add a unit test in `test_main.py`.
2. **Add a new storage adapter:** Implement a PostgreSQL or Redis alternative matching `FeedbackStore`.
3. **Improve the e-commerce widget (`widget.js`):** Add i18n (English/French/German) or custom theme attributes.

## Local Development Setup

```bash
git clone https://github.com/Alberto7131/fitlogic-core-api.git
cd fitlogic-core-api
pip install -e ".[api,dev]"
pytest -v
ruff check .
```

## Pull Request Checklist

- Keep PRs focused on a single improvement or fix.
- Add or update unit tests in `test_main.py` for any behavior change.
- Ensure `pytest -v` passes before opening the PR.
