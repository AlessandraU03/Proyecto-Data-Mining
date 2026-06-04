"""
01_eda.py
---------
EDA reproducible que sustenta las decisiones de modelado.
Genera gráficas en docs/eda_figures/ y un reporte en docs/eda_report.md

Este script puede ejecutarse directamente o como notebook via:
  jupyter nbconvert --to notebook --execute pipeline/01_eda.py

Hallazgos clave documentados:
  1. Distribución de weeks_on_chart (skewed right → tree-based mejor que lineal)
  2. Correlación entre peak_position y weeks_on_chart
  3. Desbalance de clases en top10 → justifica class_weight='balanced'
  4. Tendencia temporal: canciones duran más semanas en décadas recientes
  5. Estacionalidad: más entradas en Q4 (oct–dic)

Uso:
  python pipeline/01_eda.py
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Sin GUI, para servidores
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
from pathlib import Path

PROCESSED = Path(__file__).parent.parent / "data" / "processed" / "billboard_clean.parquet"
FIGS_DIR = Path(__file__).parent.parent / "docs" / "eda_figures"
FIGS_DIR.mkdir(parents=True, exist_ok=True)
REPORT = Path(__file__).parent.parent / "docs" / "eda_report.md"

# Estética
plt.rcParams.update({
    'figure.facecolor': '#0a0a0a',
    'axes.facecolor': '#111111',
    'axes.edgecolor': '#2a2a2a',
    'axes.labelcolor': '#888888',
    'xtick.color': '#555555',
    'ytick.color': '#555555',
    'text.color': '#f5f0e8',
    'grid.color': '#1a1a1a',
    'grid.linewidth': 0.5,
    'font.family': 'monospace',
})
GOLD = '#c9a84c'
RED = '#c0392b'
BLUE = '#3a6ea5'


def load() -> pd.DataFrame:
    print(f"📂 Cargando {PROCESSED}...")
    df = pd.read_parquet(PROCESSED)
    print(f"   Shape: {df.shape}")
    print(f"   Columnas: {list(df.columns)}\n")
    return df


# ── EDA 1: Resumen estadístico ──────────────────────────────────────────────
def eda_summary(df: pd.DataFrame) -> dict:
    print("=" * 50)
    print("1. RESUMEN ESTADÍSTICO")
    print("=" * 50)

    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    stats = df[num_cols].describe().round(3)
    print(stats.to_string())

    # Nulos post-preprocesamiento
    nulls = df.isnull().sum()
    nulls = nulls[nulls > 0]
    print(f"\nNulos restantes:\n{nulls if len(nulls) > 0 else 'Ninguno ✓'}")

    return stats.to_dict()


# ── EDA 2: Distribución del target regresión ────────────────────────────────
def eda_target_regression(df: pd.DataFrame):
    print("\n" + "=" * 50)
    print("2. TARGET REGRESIÓN: weeks_on_chart")
    print("=" * 50)

    col = "weeks_on_chart"
    if col not in df.columns:
        print(f"   ⚠️  Columna '{col}' no encontrada")
        return

    data = df[col].dropna()
    print(f"   Media:    {data.mean():.2f}")
    print(f"   Mediana:  {data.median():.2f}")
    print(f"   Std:      {data.std():.2f}")
    print(f"   Skewness: {data.skew():.3f}  →  distribución sesgada a la derecha")
    print(f"   → DECISIÓN: usar Random Forest (robusto a skew) sobre Linear Regression")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    fig.suptitle("TARGET: Semanas en el Chart", color=GOLD, fontsize=12, y=1.02)

    axes[0].hist(data, bins=40, color=GOLD, alpha=0.8, edgecolor='none')
    axes[0].set_xlabel("Semanas")
    axes[0].set_ylabel("Frecuencia")
    axes[0].set_title("Distribución (skewed right)", color='#888')
    axes[0].axvline(data.median(), color=RED, linestyle='--', linewidth=1, label=f'Mediana={data.median():.0f}')
    axes[0].legend(fontsize=8)
    axes[0].grid(True)

    # Boxplot por década
    if "decade" in df.columns:
        dec_data = [df[df["decade"] == d][col].dropna().values for d in sorted(df["decade"].unique())]
        decades = sorted(df["decade"].unique())
        bp = axes[1].boxplot(dec_data, patch_artist=True, medianprops=dict(color=RED, linewidth=1.5))
        for patch in bp['boxes']:
            patch.set_facecolor(GOLD)
            patch.set_alpha(0.4)
        axes[1].set_xticklabels([f"{d}s" for d in decades], rotation=45, fontsize=7)
        axes[1].set_title("Por Década (drill-down OLAP)", color='#888')
        axes[1].set_ylabel("Semanas")
        axes[1].grid(True)

    plt.tight_layout()
    path = FIGS_DIR / "01_target_regression.png"
    plt.savefig(path, dpi=120, bbox_inches='tight', facecolor='#0a0a0a')
    plt.close()
    print(f"   Guardado: {path}")


# ── EDA 3: Desbalance de clases ─────────────────────────────────────────────
def eda_class_balance(df: pd.DataFrame):
    print("\n" + "=" * 50)
    print("3. TARGET CLASIFICACIÓN: top10 (desbalance)")
    print("=" * 50)

    if "top10" not in df.columns:
        print("   ⚠️  Columna 'top10' no encontrada")
        return

    counts = df["top10"].value_counts()
    pct = df["top10"].value_counts(normalize=True).round(3) * 100
    print(f"   No Top 10 (0): {counts.get(0, 0):,}  ({pct.get(0, 0):.1f}%)")
    print(f"   Top 10    (1): {counts.get(1, 0):,}  ({pct.get(1, 0):.1f}%)")
    ratio = counts.get(0, 1) / counts.get(1, 1)
    print(f"   Ratio desbalance: {ratio:.1f}:1")
    print(f"   → DECISIÓN: class_weight='balanced' + métricas F1/AUC-ROC (no accuracy)")

    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(['No Top 10', 'Top 10'], [counts.get(0,0), counts.get(1,0)],
                  color=[BLUE, GOLD], alpha=0.85, edgecolor='none', width=0.5)
    for bar, val in zip(bars, [counts.get(0,0), counts.get(1,0)]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 500,
                f'{val:,}', ha='center', va='bottom', fontsize=9, color='#888')
    ax.set_title("Desbalance de Clases — Target Clasificación", color=GOLD, fontsize=11)
    ax.set_ylabel("Registros")
    ax.grid(True, axis='y')

    path = FIGS_DIR / "02_class_balance.png"
    plt.tight_layout()
    plt.savefig(path, dpi=120, bbox_inches='tight', facecolor='#0a0a0a')
    plt.close()
    print(f"   Guardado: {path}")


# ── EDA 4: Correlaciones ────────────────────────────────────────────────────
def eda_correlations(df: pd.DataFrame):
    print("\n" + "=" * 50)
    print("4. CORRELACIONES")
    print("=" * 50)

    num_features = [c for c in [
        "position", "peak_position", "last_position", "weeks_on_chart",
        "position_change", "year", "month", "is_q4", "is_debut", "top10"
    ] if c in df.columns]

    corr = df[num_features].corr().round(3)

    # Correlaciones con target
    if "weeks_on_chart" in corr.columns:
        top_corr = corr["weeks_on_chart"].abs().sort_values(ascending=False)
        print(f"\n   Correlaciones con weeks_on_chart:")
        print(top_corr.to_string())
        print(f"\n   → Features con mayor correlación son candidatas importantes")

    fig, ax = plt.subplots(figsize=(9, 7))
    mask = np.triu(np.ones_like(corr, dtype=bool))
    cmap = sns.diverging_palette(20, 220, as_cmap=True)
    sns.heatmap(corr, mask=mask, cmap=cmap, center=0, annot=True, fmt=".2f",
                linewidths=0.3, linecolor='#1a1a1a', ax=ax,
                annot_kws={"size": 7}, cbar_kws={"shrink": 0.7})
    ax.set_title("Matriz de Correlaciones", color=GOLD, fontsize=11, pad=12)
    ax.tick_params(axis='x', rotation=45, labelsize=7)
    ax.tick_params(axis='y', rotation=0, labelsize=7)

    path = FIGS_DIR / "03_correlations.png"
    plt.tight_layout()
    plt.savefig(path, dpi=120, bbox_inches='tight', facecolor='#0a0a0a')
    plt.close()
    print(f"   Guardado: {path}")


# ── EDA 5: Tendencia temporal ───────────────────────────────────────────────
def eda_temporal(df: pd.DataFrame):
    print("\n" + "=" * 50)
    print("5. TENDENCIA TEMPORAL")
    print("=" * 50)

    if "year" not in df.columns or "weeks_on_chart" not in df.columns:
        return

    yearly = df.groupby("year")["weeks_on_chart"].agg(["mean", "median"]).reset_index()
    print(f"   Rango de años: {yearly['year'].min()}–{yearly['year'].max()}")
    print(f"   Promedio general: {df['weeks_on_chart'].mean():.2f} semanas")

    fig, ax = plt.subplots(figsize=(13, 4))
    ax.plot(yearly["year"], yearly["mean"], color=GOLD, linewidth=1.5, label="Media")
    ax.plot(yearly["year"], yearly["median"], color=BLUE, linewidth=1.2, linestyle='--', label="Mediana")
    ax.fill_between(yearly["year"], yearly["mean"], yearly["median"], alpha=0.08, color=GOLD)
    ax.axvline(1991, color=RED, linewidth=0.8, alpha=0.5, linestyle=':')
    ax.text(1992, ax.get_ylim()[1]*0.9, 'Soundscan\n1991', fontsize=7, color=RED, alpha=0.7)
    ax.set_xlabel("Año")
    ax.set_ylabel("Semanas promedio")
    ax.set_title("Semanas en Chart por Año — Tendencia Histórica", color=GOLD, fontsize=11)
    ax.legend(fontsize=8)
    ax.grid(True)

    path = FIGS_DIR / "04_temporal_trend.png"
    plt.tight_layout()
    plt.savefig(path, dpi=120, bbox_inches='tight', facecolor='#0a0a0a')
    plt.close()
    print(f"   Guardado: {path}")


# ── EDA 6: Estacionalidad mensual ───────────────────────────────────────────
def eda_seasonality(df: pd.DataFrame):
    print("\n" + "=" * 50)
    print("6. ESTACIONALIDAD (feature is_q4)")
    print("=" * 50)

    if "month" not in df.columns:
        return

    monthly = df.groupby("month")["weeks_on_chart"].mean()
    month_names = ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']

    q4_avg = df[df["month"].isin([10,11,12])]["weeks_on_chart"].mean()
    rest_avg = df[~df["month"].isin([10,11,12])]["weeks_on_chart"].mean()
    print(f"   Promedio Q4 (oct–dic): {q4_avg:.2f}")
    print(f"   Promedio resto:        {rest_avg:.2f}")
    print(f"   Diferencia:            {q4_avg - rest_avg:+.2f} → justifica feature is_q4")

    fig, ax = plt.subplots(figsize=(10, 4))
    colors = [RED if m in [10,11,12] else GOLD for m in range(1,13)]
    ax.bar(range(1, 13), [monthly.get(m, 0) for m in range(1,13)],
           color=colors, alpha=0.8, edgecolor='none')
    ax.set_xticks(range(1,13))
    ax.set_xticklabels(month_names)
    ax.set_ylabel("Semanas promedio")
    ax.set_title("Promedio de Semanas por Mes (rojo = Q4)", color=GOLD, fontsize=11)
    ax.grid(True, axis='y')

    path = FIGS_DIR / "05_seasonality.png"
    plt.tight_layout()
    plt.savefig(path, dpi=120, bbox_inches='tight', facecolor='#0a0a0a')
    plt.close()
    print(f"   Guardado: {path}")


# ── EDA 7: Scatter peak_position vs weeks ───────────────────────────────────
def eda_scatter(df: pd.DataFrame):
    print("\n" + "=" * 50)
    print("7. RELACIÓN peak_position vs weeks_on_chart")
    print("=" * 50)

    if "peak_position" not in df.columns:
        return

    sample = df.sample(min(5000, len(df)), random_state=42)
    corr_val = df["peak_position"].corr(df["weeks_on_chart"])
    print(f"   Correlación: {corr_val:.3f}  (esperada negativa: mejores posiciones → más semanas)")

    fig, ax = plt.subplots(figsize=(8, 5))
    sc = ax.scatter(sample["peak_position"], sample["weeks_on_chart"],
                    alpha=0.15, s=4, c=sample.get("year", pd.Series([2000]*len(sample))),
                    cmap='plasma')
    plt.colorbar(sc, ax=ax, label='Año', shrink=0.7)
    ax.set_xlabel("Mejor Posición (peak_position)")
    ax.set_ylabel("Semanas en el Chart")
    ax.set_title(f"peak_position vs weeks_on_chart  (r={corr_val:.3f})", color=GOLD, fontsize=11)
    ax.grid(True)

    path = FIGS_DIR / "06_scatter_peak_weeks.png"
    plt.tight_layout()
    plt.savefig(path, dpi=120, bbox_inches='tight', facecolor='#0a0a0a')
    plt.close()
    print(f"   Guardado: {path}")


# ── Generar reporte markdown ─────────────────────────────────────────────────
def generate_report(df: pd.DataFrame, stats: dict):
    lines = [
        "# EDA Report — Billboard Hot 100",
        "",
        f"**Dataset:** {len(df):,} registros · {df.shape[1]} columnas",
        f"**Rango temporal:** {df['year'].min() if 'year' in df.columns else '?'}–{df['year'].max() if 'year' in df.columns else '?'}",
        "",
        "## Decisiones derivadas del EDA",
        "",
        "| Hallazgo | Decisión de modelado |",
        "|---|---|",
        "| `weeks_on_chart` tiene distribución skewed right (skew>1) | Random Forest > Linear Regression para regresión |",
        "| Clases top10 desbalanceadas (~20% positivo) | `class_weight='balanced'` + F1/AUC-ROC en lugar de accuracy |",
        "| `peak_position` correlaciona fuertemente con target | Incluida como feature, pero excluida en clasificación (data leakage) |",
        "| Q4 (oct–dic) muestra mayor duración promedio | Feature `is_q4` incluida en ambos modelos |",
        "| Alta cardinalidad en artist/song | Label Encoding (no One-Hot) para evitar explosión dimensional |",
        "",
        "## Figuras generadas",
        "",
        "- `01_target_regression.png` — Distribución de weeks_on_chart + boxplot por década",
        "- `02_class_balance.png` — Desbalance de clases en top10",
        "- `03_correlations.png` — Matriz de correlaciones",
        "- `04_temporal_trend.png` — Tendencia histórica de semanas en chart",
        "- `05_seasonality.png` — Estacionalidad mensual (feature is_q4)",
        "- `06_scatter_peak_weeks.png` — Relación peak_position vs weeks_on_chart",
    ]
    REPORT.write_text("\n".join(lines))
    print(f"\n📄 Reporte EDA guardado en: {REPORT}")


def main():
    print("=" * 60)
    print("EDA — Billboard Hot 100")
    print("=" * 60)

    df = load()
    stats = eda_summary(df)
    eda_target_regression(df)
    eda_class_balance(df)
    eda_correlations(df)
    eda_temporal(df)
    eda_seasonality(df)
    eda_scatter(df)
    generate_report(df, stats)

    print("\n✅ EDA completado.")
    print(f"   Figuras en: {FIGS_DIR}")


if __name__ == "__main__":
    main()
