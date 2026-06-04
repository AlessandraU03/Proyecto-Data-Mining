"""
02_preprocess.py
----------------
Pipeline de preprocesamiento parametrizado y reproducible.

Decisiones documentadas:
  - Imputación: mediana para numéricos (robusta a outliers), moda para categóricos
  - Encoding: Label Encoding para artist/song (alta cardinalidad → evitamos one-hot explosion)
  - Escalado: StandardScaler solo en pipeline de ML, no en warehouse
  - Outliers: clips en weeks_on_chart > 87 (máximo histórico real: "Old Town Road")
  - Target regresión: weeks_on_chart (numérico continuo)
  - Target clasificación: top10 = 1 si peak_position <= 10, 0 si no

Fuga de datos evitada:
  - El scaler se ajusta SOLO sobre el train set dentro de 03_train.py
  - Este script solo genera features, no escala

Uso:
  python pipeline/02_preprocess.py
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json

RAW = Path(__file__).parent.parent / "data" / "raw" / "charts.csv"
OUT_DIR = Path(__file__).parent.parent / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT = OUT_DIR / "billboard_clean.parquet"
STATS = OUT_DIR / "preprocessing_stats.json"


def load_raw(path: Path) -> pd.DataFrame:
    print(f"📂 Cargando {path}...")
    df = pd.read_csv(path, parse_dates=["date"])
    print(f"   Shape original: {df.shape}")
    print(f"   Columnas: {list(df.columns)}")
    return df


def report_missing(df: pd.DataFrame) -> dict:
    missing = df.isnull().sum()
    missing_pct = (missing / len(df) * 100).round(2)
    report = missing_pct[missing_pct > 0].to_dict()
    print(f"\n🔍 Valores faltantes (%):\n{missing_pct[missing_pct > 0]}")
    return report


def clean_and_engineer(df: pd.DataFrame) -> pd.DataFrame:
    print("\n🔧 Limpieza y feature engineering...")

    # ── 1. Normalizar nombres de columnas ──────────────────────────────────
    df.columns = df.columns.str.lower().str.replace(" ", "_").str.replace("-", "_")

    # Renombrar columnas según el dataset real de Kaggle (dhruvildave/billboard-the-hot-100-songs)
    # Columnas originales: date, rank, song, artist, last-week, peak-rank, weeks-on-board
    rename_map = {
        "rank": "position",
        "last-week": "last_position",
        "peak-rank": "peak_position",
        "weeks-on-board": "weeks_on_chart",
        # variantes alternativas por si acaso
        "last_week": "last_position",
        "peak_rank": "peak_position",
        "weeks_on_board": "weeks_on_chart",
        "this_week": "position",
        "peak.position": "peak_position",
        "wks.on.chart": "weeks_on_chart",
    }
    # Solo renombrar las que existen
    rename_map = {k: v for k, v in rename_map.items() if k in df.columns}
    df = df.rename(columns=rename_map)
    print(f"   Columnas tras renombrado: {list(df.columns)}")

    # ── 2. Eliminar duplicados exactos ─────────────────────────────────────
    n_before = len(df)
    df = df.drop_duplicates()
    print(f"   Duplicados eliminados: {n_before - len(df)}")

    # ── 3. Filtrar fechas válidas ──────────────────────────────────────────
    df = df.dropna(subset=["date"])
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    # ── 4. Imputación de numéricos con mediana ─────────────────────────────
    # Decisión: mediana es robusta a outliers (mejor que media en datos skewed)
    for col in ["last_position", "peak_position", "weeks_on_chart"]:
        if col in df.columns:
            median_val = df[col].median()
            n_imputed = df[col].isnull().sum()
            df[col] = df[col].fillna(median_val)
            print(f"   Imputados {n_imputed} valores en '{col}' con mediana={median_val:.0f}")

    # ── 5. Clip de outliers en weeks_on_chart ─────────────────────────────
    # El máximo histórico real es ~87 semanas (Old Town Road, 2019)
    # Valores mayores son errores de entrada
    if "weeks_on_chart" in df.columns:
        n_clipped = (df["weeks_on_chart"] > 90).sum()
        df["weeks_on_chart"] = df["weeks_on_chart"].clip(upper=90)
        print(f"   Clipeados {n_clipped} valores extremos en weeks_on_chart")

    # ── 6. Feature engineering temporal ───────────────────────────────────
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["week_of_year"] = df["date"].dt.isocalendar().week.astype(int)
    df["decade"] = (df["year"] // 10) * 10
    df["is_q4"] = df["month"].isin([10, 11, 12]).astype(int)  # temporada navideña

    # ── 7. Features de posición ────────────────────────────────────────────
    if "position" in df.columns and "last_position" in df.columns:
        # Movimiento respecto a la semana anterior (positivo = subió)
        df["position_change"] = df["last_position"] - df["position"]
        df["position_change"] = df["position_change"].fillna(0)

        # ¿Es la primera semana en el chart?
        df["is_debut"] = (df["last_position"].isna() | (df["weeks_on_chart"] == 1)).astype(int)

    # ── 8. Target: regresión ───────────────────────────────────────────────
    # weeks_on_chart ya existe como columna, es nuestro target de regresión

    # ── 9. Target: clasificación ───────────────────────────────────────────
    # top10 = 1 si la canción alguna vez estuvo en el top 10
    if "peak_position" in df.columns:
        df["top10"] = (df["peak_position"] <= 10).astype(int)
        balance = df["top10"].value_counts(normalize=True).round(3)
        print(f"\n   Balance de clases (top10):\n{balance}")
        print("   ⚠️  Clases desbalanceadas → usaremos F1, AUC-ROC (no solo accuracy)")

    # ── 10. Encoding de variables categóricas ─────────────────────────────
    # Decisión: Label Encoding (no One-Hot) por alta cardinalidad en song/artist
    # One-hot con miles de artistas generaría una matriz inmanejable
    for col in ["song", "artist"]:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")
            df[f"{col}_encoded"] = df[col].astype("category").cat.codes

    # ── 11. Limpiar filas con targets nulos ───────────────────────────────
    df = df.dropna(subset=["weeks_on_chart"])

    print(f"\n✅ Shape final: {df.shape}")
    return df


def save_outputs(df: pd.DataFrame, stats: dict):
    df.to_parquet(OUT, index=False)
    print(f"\n💾 Datos limpios guardados en: {OUT}")

    with open(STATS, "w") as f:
        json.dump(stats, f, indent=2, default=str)
    print(f"📊 Estadísticas guardadas en: {STATS}")


def main():
    print("=" * 60)
    print("PIPELINE DE PREPROCESAMIENTO — Billboard Hot 100")
    print("=" * 60)

    df = load_raw(RAW)
    missing_before = report_missing(df)
    df = clean_and_engineer(df)
    missing_after = report_missing(df)

    stats = {
        "n_rows_original": int(df.shape[0]),
        "n_columns_final": int(df.shape[1]),
        "missing_before": missing_before,
        "missing_after": missing_after,
        "year_range": [int(df["year"].min()), int(df["year"].max())],
        "top10_balance": df["top10"].value_counts(normalize=True).round(3).to_dict() if "top10" in df.columns else {},
        "weeks_on_chart_stats": df["weeks_on_chart"].describe().round(2).to_dict() if "weeks_on_chart" in df.columns else {},
    }

    save_outputs(df, stats)
    print("\n✅ Preprocesamiento completado.")


if __name__ == "__main__":
    main()