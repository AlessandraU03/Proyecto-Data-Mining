"""routers/meta.py — Metadata y health check."""

from fastapi import APIRouter
from pathlib import Path
import json

router = APIRouter()
MODELS_DIR = Path(__file__).parent.parent / "models"
DB_PATH = Path(__file__).parent.parent.parent / "warehouse" / "billboard.duckdb"


@router.get("/status")
def status():
    """Estado del sistema: warehouse, modelos."""
    return {
        "warehouse": DB_PATH.exists(),
        "warehouse_size_mb": round(DB_PATH.stat().st_size / 1_048_576, 1) if DB_PATH.exists() else 0,
        "regression_model": (MODELS_DIR / "regression_model.pkl").exists(),
        "classification_model": (MODELS_DIR / "classification_model.pkl").exists(),
        "training_results": (MODELS_DIR / "training_results.json").exists(),
    }


@router.get("/training-results")
def training_results():
    path = MODELS_DIR / "training_results.json"
    if not path.exists():
        return {"error": "No entrenado aún"}
    with open(path) as f:
        return json.load(f)
