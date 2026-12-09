# FitLogic Core API

An open-source, lightweight **FastAPI** sizing engine for footwear retail that translates standard brand sizes (e.g., Nike, Adidas, dress shoes) and foot-width profiles into anatomical foot-length estimates and catalog size recommendations.

## Features

- **Brand Offset Normalization:** Adjusts user-reported EU sizes across reference brands (`nike`, `adidas`, `dress_shoe`).
- **Width-Aware Fit Logic:** Accounts for foot width (`normal`, `ancho`, `muy_ancho`) when matching against catalog lasts.
- **Typed REST API:** Built with FastAPI + Pydantic v2 with automatic OpenAPI docs at `/docs`.
- **Zero-Dependency Demo UI:** Includes a standalone `index.html` prototype for quick testing.

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/Alberto7131/fitlogic-core-api.git
cd fitlogic-core-api

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Configure local environment variables
cp .env.example .env

# 4. Run the API server
uvicorn main:app --reload
```

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs`.

## API Usage

### `POST /api/v1/predict-size`

**Request:**

```json
{
  "reference_brand": "nike",
  "reference_size": 42.0,
  "foot_width": "normal",
  "target_model_id": "wallaby"
}
```

**Response:**

```json
{
  "status": "success",
  "algorithm_version": "v1.2-inference",
  "input_analysis": {
    "brand_detected": "nike",
    "estimated_foot_length_cm": 28.0
  },
  "prediction": {
    "recommended_size_eu": 44,
    "model": "wallaby",
    "width_fit": "Perfecto"
  }
}
```

## Running Tests

```bash
pip install pytest httpx
pytest -v
```

## Contributing

Contributions are welcome! Please open an issue to discuss major changes or submit a pull request with tests covering your changes.

## License

This project is licensed under the [MIT License](LICENSE).
