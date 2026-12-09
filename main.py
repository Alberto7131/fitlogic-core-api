import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# --- 1. CAPA DE SEGURIDAD (Carga de Secretos) ---
load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    print("⚠️ ADVERTENCIA: No se detectó API KEY en el archivo .env")

app = FastAPI(title=os.getenv("PROJECT_NAME", "FitLogic AI"))

# Permitir peticiones desde el frontend local (index.html en file:// o localhost)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- 2. MODELOS DE DATOS (Lo que el usuario envía) ---
class UserInput(BaseModel):
    reference_brand: str   # Ej: "Nike", "Adidas"
    reference_size: float  # Ej: 42.5
    foot_width: str        # "normal", "ancho", "muy_ancho"
    target_model_id: str   # El zapato de Celia Ruiz (Ej: "wallaby")


# --- 3. BASE DE DATOS DE CONOCIMIENTO (SIMULADA) ---
MARKET_DATA = {
    "nike": {"offset": 0.0},        # Estándar deportivo
    "adidas": {"offset": -0.3},     # Tallan un poco justo
    "dress_shoe": {"offset": +0.5}  # Zapatos de vestir suelen ser grandes
}

CELIA_CATALOG = {
    "wallaby": {
        "type": "medical_comfort",
        "sizing_chart": {
            41: (25.8, 26.4),
            42: (26.5, 27.1),
            43: (27.2, 27.8),
            44: (27.9, 28.5)
        }
    }
}


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": app.title}


# --- 4. EL NÚCLEO DE LA IA (Algoritmo de Inferencia) ---
@app.post("/api/v1/predict-size")
async def predict_fit(data: UserInput):
    brand = data.reference_brand.lower()

    # Paso B: Calcular longitud base estimada del pie
    base_cm = data.reference_size / 1.5

    # Aplicar corrección por marca
    correction = MARKET_DATA.get(brand, {"offset": 0.0})["offset"]
    estimated_foot_cm = base_cm + correction

    # Paso C: Buscar en catálogo Celia Ruiz
    shoe = CELIA_CATALOG.get(data.target_model_id.lower())
    if not shoe:
        raise HTTPException(status_code=404, detail="Modelo Celia Ruiz no encontrado")

    # Paso D: Matching Algorítmico
    recommended_size = None
    width_penalty = 0.4 if data.foot_width == "muy_ancho" else 0.0
    final_cm_check = estimated_foot_cm + width_penalty

    for size, (min_cm, max_cm) in shoe["sizing_chart"].items():
        if min_cm <= final_cm_check <= max_cm:
            recommended_size = size
            break

    return {
        "status": "success",
        "algorithm_version": "v1.2-inference",
        "input_analysis": {
            "brand_detected": brand,
            "estimated_foot_length_cm": round(estimated_foot_cm, 2)
        },
        "prediction": {
            "recommended_size_eu": recommended_size if recommended_size else "Consultar Especialista",
            "model": data.target_model_id,
            "width_fit": "Perfecto" if data.foot_width != "muy_ancho" else "Ajustado (Recomendamos velcro)"
        }
    }
