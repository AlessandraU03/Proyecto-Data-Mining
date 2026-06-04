"""
main.py — FastAPI
-----------------
API REST que expone:
  1. Endpoints OLAP sobre el warehouse DuckDB
  2. Inferencia en vivo de modelos ML (regresión + clasificación)

Uso:
  uvicorn api.main:app --reload --port 8000
  Docs: http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import olap, predict, meta, spotify

app = FastAPI(
    title="Billboard Data Mining API",
    description="Pipeline full stack de minería de datos sobre Billboard Hot 100",
    version="1.0.0",
)

# CORS para el frontend React en localhost:5173
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(olap.router, prefix="/olap", tags=["OLAP"])
app.include_router(predict.router, prefix="/predict", tags=["Predicción"])
app.include_router(meta.router, prefix="/meta", tags=["Metadata"])
app.include_router(spotify.router, prefix="/spotify", tags=["Spotify"])


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "project": "Billboard Data Mining", "version": "1.0.0"}