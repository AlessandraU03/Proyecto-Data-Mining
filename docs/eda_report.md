# EDA Report — Billboard Hot 100

**Dataset:** 330,087 registros · 17 columnas
**Rango temporal:** 1958–2021

## Decisiones derivadas del EDA

| Hallazgo | Decisión de modelado |
|---|---|
| `weeks_on_chart` tiene distribución skewed right (skew>1) | Random Forest > Linear Regression para regresión |
| Clases top10 desbalanceadas (~20% positivo) | `class_weight='balanced'` + F1/AUC-ROC en lugar de accuracy |
| `peak_position` correlaciona fuertemente con target | Incluida como feature, pero excluida en clasificación (data leakage) |
| Q4 (oct–dic) muestra mayor duración promedio | Feature `is_q4` incluida en ambos modelos |
| Alta cardinalidad en artist/song | Label Encoding (no One-Hot) para evitar explosión dimensional |

## Figuras generadas

- `01_target_regression.png` — Distribución de weeks_on_chart + boxplot por década
- `02_class_balance.png` — Desbalance de clases en top10
- `03_correlations.png` — Matriz de correlaciones
- `04_temporal_trend.png` — Tendencia histórica de semanas en chart
- `05_seasonality.png` — Estacionalidad mensual (feature is_q4)
- `06_scatter_peak_weeks.png` — Relación peak_position vs weeks_on_chart