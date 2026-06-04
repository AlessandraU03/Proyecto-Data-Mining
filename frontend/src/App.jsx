import { useState } from 'react'
import Dashboard from './pages/Dashboard.jsx'
import Predictor from './pages/Predictor.jsx'
import Models from './pages/Models.jsx'
import styles from './App.module.css'

const TABS = [
  { id: 'dashboard', label: 'ANÁLISIS OLAP' },
  { id: 'predictor', label: 'PREDICTOR' },
  { id: 'models', label: 'MODELOS' },
]

export default function App() {
  const [tab, setTab] = useState('dashboard')

  return (
    <div className={styles.app}>
      {/* Header */}
      <header className={styles.header}>
        <div className={styles.headerInner}>
          <div className={styles.logo}>
            <span className={styles.logoNum}>100</span>
            <div className={styles.logoText}>
              <span className={styles.logoBig}>BILLBOARD</span>
              <span className={styles.logoSub}>DATA MINING · UPCh · 2026A</span>
            </div>
          </div>
          <nav className={styles.nav}>
            {TABS.map(t => (
              <button
                key={t.id}
                className={`${styles.navBtn} ${tab === t.id ? styles.active : ''}`}
                onClick={() => setTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </nav>
        </div>
        <div className={styles.ticker}>
          <span>HOT 100 · 1958–2024 · MINERÍA DE DATOS · REGRESIÓN · CLASIFICACIÓN · DUCKDB · FASTAPI · REACT ·&nbsp;</span>
          <span>HOT 100 · 1958–2024 · MINERÍA DE DATOS · REGRESIÓN · CLASIFICACIÓN · DUCKDB · FASTAPI · REACT ·&nbsp;</span>
        </div>
      </header>

      {/* Content */}
      <main className={styles.main}>
        {tab === 'dashboard' && <Dashboard />}
        {tab === 'predictor' && <Predictor />}
        {tab === 'models' && <Models />}
      </main>

      <footer className={styles.footer}>
        <span>Pipeline Full Stack — Minería de Datos · Corte 1</span>
        <span>DuckDB · scikit-learn · FastAPI · React</span>
      </footer>
    </div>
  )
}
