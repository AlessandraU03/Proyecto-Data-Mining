import { useState, useEffect } from 'react'
import { api } from '../services/api.js'
import styles from './Models.module.css'

function MetricBadge({ label, value, highlight }) {
  return (
    <div className={`${styles.badge} ${highlight ? styles.badgeHighlight : ''}`}>
      <span className={styles.badgeLabel}>{label}</span>
      <span className={styles.badgeValue}>{value ?? '—'}</span>
    </div>
  )
}

function ModelCard({ name, metrics, isBest, type }) {
  const isReg = type === 'regression'
  return (
    <div className={`${styles.modelCard} ${isBest ? styles.modelCardBest : ''}`}>
      {isBest && <div className={styles.bestTag}>MEJOR MODELO</div>}
      <h3 className={styles.modelName}>{name.replace(/_/g, ' ').toUpperCase()}</h3>
      <div className={styles.metricGrid}>
        {isReg ? (
          <>
            <MetricBadge label="RMSE" value={metrics.rmse} highlight />
            <MetricBadge label="MAE" value={metrics.mae} />
            <MetricBadge label="R²" value={metrics.r2} />
          </>
        ) : (
          <>
            <MetricBadge label="F1 WEIGHTED" value={metrics.f1_weighted} highlight />
            <MetricBadge label="AUC-ROC" value={metrics.auc_roc} />
            <MetricBadge label="PRECISION" value={metrics.precision} />
            <MetricBadge label="RECALL" value={metrics.recall} />
          </>
        )}
      </div>
    </div>
  )
}

export default function Models() {
  const [results, setResults] = useState(null)
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([api.trainingResults(), api.status()])
      .then(([r, s]) => { setResults(r); setStatus(s); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [])

  if (loading) return (
    <div className={styles.loading}>
      <span>CARGANDO RESULTADOS DE MODELOS...</span>
    </div>
  )

  if (error || !results) return (
    <div className={styles.error}>
      <span className={styles.errorIcon}>⚠</span>
      <span>{error || 'Modelos no entrenados aún'}</span>
      <code className={styles.code}>python pipeline/03_train.py</code>
    </div>
  )

  return (
    <div className={styles.page}>

      {/* Header */}
      <div className={styles.pageHeader}>
        <h1 className={styles.pageTitle}>RESULTADOS DE MODELOS</h1>
        <p className={styles.pageDesc}>
          Evaluación rigurosa con separación train/test ({(results.methodology?.test_size * 100).toFixed(0)}% test).
          StandardScaler ajustado exclusivamente sobre el conjunto de entrenamiento (sin fuga de datos).
          Clases desbalanceadas tratadas con <code>class_weight='balanced'</code>.
        </p>
      </div>

      {/* System status */}
      {status && (
        <div className={styles.statusRow}>
          <div className={`${styles.statusChip} ${status.warehouse ? styles.ok : styles.fail}`}>
            {status.warehouse ? '✓' : '✗'} WAREHOUSE {status.warehouse ? `${status.warehouse_size_mb} MB` : 'NO CONSTRUIDO'}
          </div>
          <div className={`${styles.statusChip} ${status.regression_model ? styles.ok : styles.fail}`}>
            {status.regression_model ? '✓' : '✗'} MODELO REGRESIÓN
          </div>
          <div className={`${styles.statusChip} ${status.classification_model ? styles.ok : styles.fail}`}>
            {status.classification_model ? '✓' : '✗'} MODELO CLASIFICACIÓN
          </div>
        </div>
      )}

      {/* Regression */}
      <section className={styles.section}>
        <div className={styles.sectionHeader}>
          <div className={styles.sectionTag}>REGRESIÓN</div>
          <h2 className={styles.sectionTitle}>Predicción de semanas en el chart</h2>
        </div>

        <div className={styles.metricNote}>
          <strong>¿Por qué RMSE y no solo R²?</strong> RMSE expresa el error en unidades reales (semanas),
          lo que permite interpretar directamente qué tan útil es el modelo. R² solo dice qué proporción
          de varianza captura, pero un R²=0.7 con RMSE=12 semanas es muy diferente a RMSE=2 semanas.
          MAE complementa al ser más robusto a outliers.
        </div>

        <div className={styles.cardGrid}>
          {Object.entries(results.regression?.models || {}).map(([name, metrics]) => (
            <ModelCard
              key={name} name={name} metrics={metrics}
              isBest={name === results.regression?.best}
              type="regression"
            />
          ))}
        </div>
      </section>

      {/* Classification */}
      <section className={styles.section}>
        <div className={styles.sectionHeader}>
          <div className={`${styles.sectionTag} ${styles.sectionTagRed}`}>CLASIFICACIÓN</div>
          <h2 className={styles.sectionTitle}>Predicción Top 10 (binaria)</h2>
        </div>

        <div className={styles.metricNote}>
          <strong>¿Por qué F1-weighted y AUC-ROC y no accuracy?</strong> Las clases están desbalanceadas —
          hay más canciones que NO llegan al Top 10 que las que sí. Un modelo que siempre prediga
          "No Top 10" tendría alta accuracy pero sería inútil. F1-weighted pondera por soporte de clase;
          AUC-ROC mide el poder discriminativo independiente del umbral de decisión.
        </div>

        <div className={styles.cardGrid}>
          {Object.entries(results.classification?.models || {}).map(([name, metrics]) => (
            <ModelCard
              key={name} name={name} metrics={metrics}
              isBest={name === results.classification?.best}
              type="classification"
            />
          ))}
        </div>
      </section>

      {/* Methodology */}
      <section className={styles.section}>
        <div className={styles.sectionHeader}>
          <div className={styles.sectionTag} style={{background:'#3a6ea5'}}>METODOLOGÍA</div>
          <h2 className={styles.sectionTitle}>Decisiones y limitaciones</h2>
        </div>
        <div className={styles.methodGrid}>
          <div className={styles.methodCard}>
            <h4 className={styles.methodTitle}>ANTI-FUGA DE DATOS</h4>
            <p>{results.methodology?.anti_data_leakage}</p>
          </div>
          <div className={styles.methodCard}>
            <h4 className={styles.methodTitle}>DESBALANCE DE CLASES</h4>
            <p>{results.methodology?.class_imbalance_handling}</p>
          </div>
          <div className={styles.methodCard}>
            <h4 className={styles.methodTitle}>LIMITACIONES</h4>
            <p>
              El Label Encoding de artista/canción no captura semántica. Canciones sin historial previo
              tienen artist_encoded=0 por defecto. El modelo no ve audio features de Spotify, lo que
              limita su capacidad predictiva en escenarios reales.
            </p>
          </div>
          <div className={styles.methodCard}>
            <h4 className={styles.methodTitle}>MEJORAS FUTURAS</h4>
            <p>
              Enriquecer con Spotify Audio Features (danceability, energy, valence).
              Usar embeddings de artista en lugar de Label Encoding.
              Experimentar con XGBoost o LightGBM para regresión.
            </p>
          </div>
        </div>
      </section>

    </div>
  )
}
