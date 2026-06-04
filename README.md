# 🎵 Billboard Hot 100 — Data Mining Pipeline

**Curso:** Minería de Datos · UPCh · 2026A  
**Proyecto:** Corte 1 — Pipeline Full Stack  

## Descripción

Pipeline completo de minería de datos sobre el dataset **Billboard Hot 100 (1958–2024)** enriquecido con audio features de Spotify. El sistema predice:

- 📈 **Regresión**: cuántas semanas permanecerá una canción en el chart (`weeks_on_chart`)
- 🏷️ **Clasificación**: si una canción alcanzará el Top 10 (`peak_position <= 10`)

## Arquitectura

```
Raw CSV (Billboard + Spotify)
       ↓
  EDA + Preprocesamiento (Python / pandas / scikit-learn)
       ↓
  DuckDB Warehouse (esquema estrella)
       ↓
  Modelos ML (Random Forest + Árbol / Logistic / K-NN)
       ↓
  API REST (FastAPI)
       ↓
  Frontend (React + Recharts)
```

## Requisitos

- Python 3.10+
- Node.js 18+
- pip

## Reproducción paso a paso

### 1. Clonar el repositorio

```bash
git clone <repo-url>
cd billboard-datamining
```

### 2. Instalar dependencias Python

```bash
pip install -r requirements.txt
```

### 3. Descargar el dataset

```bash
python pipeline/00_download.py
```

Esto descarga `charts.csv` de Kaggle en `data/raw/`. Si prefieres descargarlo manualmente:
- https://www.kaggle.com/datasets/dhruvildave/billboard-the-hot-100-songs
- Coloca el archivo en `data/raw/charts.csv`

### 4. Preprocesar los datos

```bash
python pipeline/02_preprocess.py
```

Genera `data/processed/billboard_clean.parquet`

### 5. Ejecutar el EDA

```bash
python pipeline/01_eda.py
```

Genera figuras en `docs/eda_figures/` y reporte en `docs/eda_report.md`

### 6. Construir el warehouse DuckDB

```bash
python warehouse/build_warehouse.py
```

Genera `warehouse/billboard.duckdb`

### 7. Entrenar los modelos

```bash
python pipeline/03_train.py
```

Serializa modelos en `api/models/`

### 8. Levantar la API

```bash
cd api
uvicorn main:app --reload --port 8000
```

API disponible en http://localhost:8000  
Documentación en http://localhost:8000/docs

### 9. Levantar el frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend disponible en http://localhost:5173

## Estructura del repositorio

```
billboard-datamining/
├── data/
│   ├── raw/                  # Dataset original
│   └── processed/            # Datos limpios
├── warehouse/
│   ├── schema.sql            # DDL del esquema estrella
│   └── build_warehouse.py    # Script de construcción
├── pipeline/
│   ├── 00_download.py        # Descarga del dataset
│   ├── 01_eda.py             # EDA reproducible
│   ├── 02_preprocess.py      # Pipeline de preprocesamiento
│   └── 03_train.py           # Entrenamiento de modelos
├── api/
│   ├── main.py               # FastAPI
│   ├── routers/              # Endpoints organizados
│   └── models/               # Modelos serializados (.pkl)
├── frontend/                 # React app
├── AI_USAGE.md
├── requirements.txt
└── README.md
```