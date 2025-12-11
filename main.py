import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

# --- 1. CAPA DE SEGURIDAD (Carga de Secretos) ---
# Cargamos el archivo .env
load_dotenv()

# Verificamos que el entorno es seguro
if not os.getenv("OPENAI_API_KEY"):
    print("⚠️ ADVERTENCIA: No se detectó API KEY en el archivo .env")

app = FastAPI(title=os.getenv("PROJECT_NAME", "FitLogic AI"))

# --- 2. MODELOS DE DATOS (Lo que el usuario envía) ---
class UserInput(BaseModel):
    reference_brand: str   # Ej: "Nike", "Adidas"
    reference_size: float  # Ej: 42.5
    foot_width: str        # "normal", "ancho", "muy_ancho"
    target_model_id: str   # El zapato de Celia Ruiz (Ej: "wallaby")

# --- 3. BASE DE DATOS DE CONOCIMIENTO (SIMULADA) ---
# Equivalencias de mercado (Market Intelligence)
MARKET_DATA = {
    "nike": {"offset": 0.0},        # Estándar deportivo
    "adidas": {"offset": -0.3},     # Tallan un poco justo
    "dress_shoe": {"offset": +0.5}  # Zapatos de vestir suelen ser grandes
}

# Hormas Técnicas de Celia Ruiz (Propiedad Intelectual)
CELIA_CATALOG = {
    "wallaby": {
        "type": "medical_comfort",
        # Mapeo: Talla -> (cm min, cm max)
        "sizing_chart": {
            41: (25.8, 26.4),
            42: (26.5, 27.1),
            43: (27.2, 27.8),
            44: (27.9, 28.5)
        }
    }
}

# --- 4. EL NÚCLEO DE LA IA (Algoritmo de Inferencia) ---
@app.post("/api/v1/predict-size")
async def predict_fit(data: UserInput):
    # Paso A: Normalizar entrada
    brand = data.reference_brand.lower()
    
    # Paso B: Calcular longitud base estimada del pie
    # Usamos una fórmula base: (Talla / 1.5) = cm aprox (simplificado para MVP)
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
    fit_confidence = "high"
    
    # Si tiene pie muy ancho, simulamos que necesita más espacio
    width_penalty = 0.4 if data.foot_width == "muy_ancho" else 0.0
    final_cm_check = estimated_foot_cm + width_penalty

    for size, (min_cm, max_cm) in shoe["sizing_chart"].items():
        if min_cm <= final_cm_check <= max_cm:
            recommended_size = size
            break
    
    # Respuesta JSON estructurada para Frontend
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

# ⚠️ Recuerda configurar tus claves en un archivo .env local