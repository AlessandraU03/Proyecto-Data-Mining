"""
03_train.py
-----------
Entrenamiento de modelos de ML con metodología rigurosa.

MODELOS:
  Regresión:
    - Baseline: Linear Regression
    - Principal: Random Forest Regressor
    Métricas: RMSE, MAE, R² (no solo R² porque no comunica el error en unidades reales)

  Clasificación:
    - Comparados: Decision Tree, Logistic Regression, K-NN, Naive Bayes
    Métricas: F1 (weighted), AUC-ROC, Precision, Recall
    IMPORTANTE: las clases están desbalanceadas (más canciones top10 que no)
    → usamos class_weight='balanced' y NO reportamos accuracy sola

ANTI-FUGA DE DATOS:
  - train_test_split antes de cualquier ajuste
  - El StandardScaler se ajusta SOLO en X_train
  - El pipeline de scikit-learn encapsula esto para garantizarlo

Uso:
  python pipeline/03_train.py
"""

import pandas as pd
import numpy as np
import joblib
import json
from pathlib import Path

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import (
    mean_squared_error, mean_absolute_error, r2_score,
    f1_score, roc_auc_score, precision_score, recall_score,
    classification_report
)

PROCESSED = Path(__file__).parent.parent / "data" / "processed" / "billboard_clean.parquet"
MODELS_DIR = Path(__file__).parent.parent / "api" / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_PATH = MODELS_DIR / "training_results.json"

RANDOM_STATE = 42
TEST_SIZE = 0.2

# Features para regresión
REGRESSION_FEATURES = [
    "position", "peak_position", "last_position",
    "year", "month", "week_of_year", "decade",
    "is_q4", "position_change", "is_debut",
    "artist_encoded", "song_encoded",
]

# Features para clasificación
# - NO incluir peak_position: leak directo con top10 (peak_position<=10 ES el target)
# - NO incluir weeks_on_chart: en prediccion real no sabemos cuantas semanas durara
# - SI incluir position: posicion actual es la señal mas fuerte
CLASSIFICATION_FEATURES = [
    "position", "last_position", "position_change",
    "year", "month", "week_of_year", "decade",
    "is_q4", "is_debut",
    "artist_encoded", "song_encoded",
]

TARGET_REGRESSION = "weeks_on_chart"
TARGET_CLASSIFICATION = "top10"


def load_data() -> pd.DataFrame:
    print(f"📂 Cargando {PROCESSED}...")
    df = pd.read_parquet(PROCESSED)
    print(f"   Shape: {df.shape}")
    return df


def prepare_regression(df: pd.DataFrame):
    available = [f for f in REGRESSION_FEATURES if f in df.columns]
    X = df[available].fillna(0)
    y = df[TARGET_REGRESSION]
    print(f"\n📈 REGRESIÓN")
    print(f"   Features: {available}")
    print(f"   Target: {TARGET_REGRESSION} | mean={y.mean():.1f} | std={y.std():.1f}")
    return train_test_split(X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE)


def prepare_classification(df: pd.DataFrame):
    available = [f for f in CLASSIFICATION_FEATURES if f in df.columns]
    X = df[available].fillna(0)
    y = df[TARGET_CLASSIFICATION].astype(int)
    balance = y.value_counts(normalize=True).round(3)
    print(f"\n🏷️  CLASIFICACIÓN")
    print(f"   Features: {available}")
    print(f"   Balance de clases:\n{balance}")
    print(f"   ⚠️  Desbalance detectado → class_weight='balanced' + métricas F1/AUC")
    return train_test_split(X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y)


def train_regression(X_train, X_test, y_train, y_test) -> dict:
    results = {}

    models = {
        "linear_regression_baseline": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LinearRegression()),
        ]),
        "random_forest_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", RandomForestRegressor(
                n_estimators=100,
                max_depth=12,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            )),
        ]),
    }

    best_rmse = float("inf")
    best_name = None

    for name, pipeline in models.items():
        print(f"\n   Entrenando {name}...")
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)

        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)

        print(f"   RMSE={rmse:.3f} | MAE={mae:.3f} | R²={r2:.3f}")

        results[name] = {"rmse": round(rmse, 4), "mae": round(mae, 4), "r2": round(r2, 4)}

        if rmse < best_rmse:
            best_rmse = rmse
            best_name = name
            best_pipeline = pipeline

    # Guardar el mejor modelo
    joblib.dump(best_pipeline, MODELS_DIR / "regression_model.pkl")
    joblib.dump(list(X_train.columns), MODELS_DIR / "regression_features.pkl")
    print(f"\n   ✅ Mejor modelo de regresión: {best_name} (RMSE={best_rmse:.3f})")
    print(f"   Justificación de RMSE: mide el error en unidades reales (semanas)")
    print(f"   Justificación de MAE: más interpretable que RMSE cuando hay outliers")
    print(f"   Justificación de R²: proporción de varianza explicada (contexto relativo)")

    return {"models": results, "best": best_name}


def train_classification(X_train, X_test, y_train, y_test) -> dict:
    results = {}

    # class_weight='balanced' compensa el desbalance automáticamente
    # Decisión documentada: evita que el modelo trivialmente prediga la clase mayoritaria
    models = {
        "decision_tree": Pipeline([
            ("scaler", StandardScaler()),
            ("model", DecisionTreeClassifier(
                max_depth=8,
                class_weight="balanced",
                random_state=RANDOM_STATE,
            )),
        ]),
        "logistic_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                class_weight="balanced",
                max_iter=500,
                random_state=RANDOM_STATE,
            )),
        ]),
        "knn": Pipeline([
            ("scaler", StandardScaler()),  # CRÍTICO: KNN es sensible a escala
            ("model", KNeighborsClassifier(n_neighbors=11, n_jobs=-1)),
        ]),
        "naive_bayes": Pipeline([
            ("scaler", StandardScaler()),
            ("model", GaussianNB()),
        ]),
    }

    best_f1 = -1
    best_name = None

    for name, pipeline in models.items():
        print(f"\n   Entrenando {name}...")
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)
        y_proba = pipeline.predict_proba(X_test)[:, 1] if hasattr(pipeline.named_steps["model"], "predict_proba") else None

        f1 = f1_score(y_test, y_pred, average="weighted")
        prec = precision_score(y_test, y_pred, average="weighted", zero_division=0)
        rec = recall_score(y_test, y_pred, average="weighted", zero_division=0)
        auc = roc_auc_score(y_test, y_proba) if y_proba is not None else None

        auc_str = f"{auc:.3f}" if auc is not None else "N/A"
        print(f"   F1={f1:.3f} | Precision={prec:.3f} | Recall={rec:.3f} | AUC={auc_str}")

        results[name] = {
            "f1_weighted": round(f1, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "auc_roc": round(auc, 4) if auc else None,
        }

        if f1 > best_f1:
            best_f1 = f1
            best_name = name
            best_pipeline = pipeline

    # Guardar el mejor
    joblib.dump(best_pipeline, MODELS_DIR / "classification_model.pkl")
    joblib.dump(list(X_train.columns), MODELS_DIR / "classification_features.pkl")

    print(f"\n   ✅ Mejor modelo de clasificación: {best_name} (F1={best_f1:.3f})")
    print(f"   Justificación de F1 weighted: pondera por soporte de clase → mejor que accuracy con desbalance")
    print(f"   Justificación de AUC-ROC: mide discriminación independiente del umbral de decisión")

    # Reporte completo del mejor
    y_pred_best = best_pipeline.predict(X_test)
    print(f"\n   Reporte detallado ({best_name}):")
    print(classification_report(y_test, y_pred_best, target_names=["No Top10", "Top10"]))

    return {"models": results, "best": best_name}


def save_results(reg_results: dict, clf_results: dict):
    output = {
        "regression": reg_results,
        "classification": clf_results,
        "methodology": {
            "test_size": TEST_SIZE,
            "random_state": RANDOM_STATE,
            "anti_data_leakage": "StandardScaler ajustado solo en train set via sklearn Pipeline",
            "class_imbalance_handling": "class_weight='balanced' + métricas F1/AUC-ROC",
        }
    }
    with open(RESULTS_PATH, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\n📊 Resultados guardados en: {RESULTS_PATH}")


def main():
    print("=" * 60)
    print("ENTRENAMIENTO DE MODELOS — Billboard Hot 100")
    print("=" * 60)

    df = load_data()

    # ── Regresión ──────────────────────────────────────────────
    X_train_r, X_test_r, y_train_r, y_test_r = prepare_regression(df)
    reg_results = train_regression(X_train_r, X_test_r, y_train_r, y_test_r)

    # ── Clasificación ──────────────────────────────────────────
    X_train_c, X_test_c, y_train_c, y_test_c = prepare_classification(df)
    clf_results = train_classification(X_train_c, X_test_c, y_train_c, y_test_c)

    save_results(reg_results, clf_results)

    print("\n" + "=" * 60)
    print("✅ Entrenamiento completado.")
    print(f"   Modelos guardados en: {MODELS_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()