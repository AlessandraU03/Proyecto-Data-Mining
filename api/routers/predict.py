"""
routers/predict.py
------------------
Endpoints de inferencia en vivo sobre los modelos entrenados.
Los modelos se cargan una sola vez al arrancar la API (lifespan pattern).
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import joblib
import numpy as np
import pandas as pd
from pathlib import Path

router = APIRouter()
MODELS_DIR = Path(__file__).parent.parent / "models"

# ── Carga lazy de modelos ─────────────────────────────────────
_reg_model = None
_clf_model = None
_reg_features = None
_clf_features = None


def load_models():
    global _reg_model, _clf_model, _reg_features, _clf_features
    try:
        _reg_model = joblib.load(MODELS_DIR / "regression_model.pkl")
        _clf_model = joblib.load(MODELS_DIR / "classification_model.pkl")
        _reg_features = joblib.load(MODELS_DIR / "regression_features.pkl")
        _clf_features = joblib.load(MODELS_DIR / "classification_features.pkl")
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Modelos no entrenados. Ejecuta: python pipeline/03_train.py"
        )


# ── Schemas de entrada ────────────────────────────────────────

class RegressionInput(BaseModel):
    position: int = Field(..., ge=1, le=100, description="Posición actual en el chart (1–100)")
    peak_position: int = Field(..., ge=1, le=100, description="Mejor posición histórica")
    last_position: float = Field(default=50.0, description="Posición la semana anterior")
    year: int = Field(..., ge=1958, le=2030)
    month: int = Field(..., ge=1, le=12)
    week_of_year: int = Field(default=26, ge=1, le=53)
    decade: int = Field(default=2020, description="Década (ej: 2020, 2010, ...)")
    is_q4: int = Field(default=0, ge=0, le=1, description="¿Temporada oct–dic? (0/1)")
    position_change: float = Field(default=0.0, description="Cambio respecto semana anterior")
    is_debut: int = Field(default=0, ge=0, le=1, description="¿Primera semana en chart? (0/1)")
    artist_encoded: int = Field(default=0, description="ID numérico del artista")
    song_encoded: int = Field(default=0, description="ID numérico de la canción")

    class Config:
        json_schema_extra = {
            "example": {
                "position": 5,
                "peak_position": 3,
                "last_position": 8.0,
                "year": 2023,
                "month": 7,
                "week_of_year": 28,
                "decade": 2020,
                "is_q4": 0,
                "position_change": 3.0,
                "is_debut": 0,
                "artist_encoded": 42,
                "song_encoded": 101,
            }
        }


class ClassificationInput(BaseModel):
    position: int = Field(..., ge=1, le=100)
    weeks_on_chart: int = Field(..., ge=1, le=90)
    last_position: float = Field(default=50.0)
    year: int = Field(..., ge=1958, le=2030)
    month: int = Field(..., ge=1, le=12)
    week_of_year: int = Field(default=26, ge=1, le=53)
    decade: int = Field(default=2020)
    is_q4: int = Field(default=0, ge=0, le=1)
    position_change: float = Field(default=0.0)
    is_debut: int = Field(default=0, ge=0, le=1)
    artist_encoded: int = Field(default=0)
    song_encoded: int = Field(default=0)

    class Config:
        json_schema_extra = {
            "example": {
                "position": 5,
                "weeks_on_chart": 12,
                "last_position": 8.0,
                "year": 2023,
                "month": 7,
                "week_of_year": 28,
                "decade": 2020,
                "is_q4": 0,
                "position_change": 3.0,
                "is_debut": 0,
                "artist_encoded": 42,
                "song_encoded": 101,
            }
        }


# ── Endpoints ─────────────────────────────────────────────────

@router.post("/weeks-on-chart")
def predict_weeks(data: RegressionInput):
    """
    Predice cuántas semanas permanecerá una canción en el chart.
    Modelo: Random Forest Regressor (mejor RMSE en evaluación).
    """
    if _reg_model is None:
        load_models()

    row = pd.DataFrame([data.dict()])[_reg_features]
    prediction = float(_reg_model.predict(row)[0])
    prediction = max(1.0, round(prediction, 1))

    return {
        "prediction": prediction,
        "unit": "semanas",
        "model": "Random Forest Regressor",
        "input": data.dict(),
    }


@router.post("/top10")
def predict_top10(data: ClassificationInput):
    """
    Clasifica si una canción alcanzará el Top 10.
    Compara Decision Tree, Logistic Regression, K-NN y Naive Bayes.
    Reporta probabilidad y clase predicha.
    """
    if _clf_model is None:
        load_models()

    row = pd.DataFrame([data.dict()])[_clf_features]
    pred_class = int(_clf_model.predict(row)[0])
    pred_proba = float(_clf_model.predict_proba(row)[0][1])

    return {
        "prediction": pred_class,
        "label": "Top 10" if pred_class == 1 else "No Top 10",
        "probability_top10": round(pred_proba, 4),
        "confidence": "Alta" if pred_proba > 0.75 or pred_proba < 0.25 else "Media",
        "model": "Best classifier (ver training_results.json)",
        "input": data.dict(),
    }


@router.get("/model-results")
def get_model_results():
    """Retorna las métricas de todos los modelos entrenados."""
    results_path = MODELS_DIR / "training_results.json"
    if not results_path.exists():
        raise HTTPException(status_code=404, detail="Resultados no encontrados. Entrena primero.")
    import json
    with open(results_path) as f:
        return json.load(f)