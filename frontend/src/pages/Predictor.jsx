import { useState, useRef } from 'react'
import { api } from '../services/api.js'
import { searchWithFeatures, searchTracks } from '../services/spotifyClient.js'
import styles from './Predictor.module.css'

function StatBar({ label, value, max = 1, color = '#c9a84c', format }) {
  const pct = Math.min((value / max) * 100, 100)
  const display = format ? format(value) : `${Math.round(pct)}%`
  return (
    <div className={styles.featureRow}>
      <span className={styles.featureLabel}>{label}</span>
      <div className={styles.featureBarWrap}>
        <div className={styles.featureBarFill} style={{ width: `${pct}%`, background: color }} />
      </div>
      <span className={styles.featureVal}>{display}</span>
    </div>
  )
}

const MONTHS = ['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']

export default function Predictor() {
  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [track, setTrack] = useState(null)
  const [searchResults, setSearchResults] = useState([])
  const [searchError, setSearchError] = useState(null)

  const [year, setYear] = useState(new Date().getFullYear())
  const [month, setMonth] = useState(new Date().getMonth() + 1)
  const [position, setPosition] = useState(10)
  const [isDebut, setIsDebut] = useState(true)

  const [regResult, setRegResult] = useState(null)
  const [clfResult, setClfResult] = useState(null)
  const [predicting, setPredicting] = useState(false)
  const [predError, setPredError] = useState(null)

  const debounceRef = useRef(null)

  function handleQueryChange(e) {
    const val = e.target.value
    setQuery(val)
    setTrack(null)
    setRegResult(null)
    setClfResult(null)
    setPredError(null)
    if (debounceRef.current) clearTimeout(debounceRef.current)
    if (val.trim().length < 2) { setSearchResults([]); return }
    debounceRef.current = setTimeout(() => doSearch(val), 500)
  }

  async function doSearch(q) {
    setSearching(true)
    setSearchError(null)
    try {
      const results = await searchTracks(q)
      setSearchResults(results)
    } catch (err) {
      setSearchError(err.message)
      setSearchResults([])
    } finally {
      setSearching(false)
    }
  }

  async function selectTrack(result) {
    setSearchResults([])
    setQuery(`${result.name} — ${result.artist}`)
    setSearching(true)
    try {
      const data = await searchWithFeatures(`${result.name} ${result.artist}`)
      setTrack(data)
      // Pre-llenar año/mes con el release date de la canción
      if (data.release_year) setYear(Math.min(data.release_year, 2024))
      if (data.release_month) setMonth(data.release_month)
    } catch (err) {
      setSearchError(err.message)
    } finally {
      setSearching(false)
    }
  }

  async function predict() {
    if (!track) return
    setPredicting(true)
    setPredError(null)
    setRegResult(null)
    setClfResult(null)

    const decade = Math.floor(year / 10) * 10
    const is_q4 = [10, 11, 12].includes(month) ? 1 : 0

    // Codificar popularidad y mercados como proxies del modelo
    const artist_encoded = Math.round(track.audio_features.markets_normalized * 100)
    const song_encoded = track.popularity

    // week_of_year: aproximar desde el mes (mes 1=semana 1, mes 12=semana 52)
    const week_of_year = Math.min(Math.round(month * 4.33), 52)

    const basePayload = {
      position,
      year: Math.min(year, 2024),   // modelo entrenado hasta 2024
      month,
      week_of_year,
      decade,
      is_q4,
      is_debut: isDebut ? 1 : 0,
      last_position: isDebut ? Math.min(position + 5, 100) : Math.min(position + 10, 100),
      position_change: isDebut ? 0 : 10,
      artist_encoded,
      song_encoded,
    }

    try {
      const [reg, clf] = await Promise.all([
        api.predictWeeks({ ...basePayload, peak_position: position }),
api.predictTop10({ ...basePayload, weeks_on_chart: 1 }),
      ])
      setRegResult(reg)
      setClfResult(clf)
    } catch (err) {
      setPredError(err.message)
    } finally {
      setPredicting(false)
    }
  }

  return (
    <div className={styles.page}>

      {/* Header */}
      <div className={styles.pageHeader}>
        <h1 className={styles.pageTitle}>PREDICTOR EN VIVO</h1>
        <p className={styles.pageDesc}>
          Busca cualquier canción en Spotify → el modelo predice cuántas semanas
          durará en el Billboard Hot 100 y si llegará al Top 10.
        </p>
      </div>

      {/* Buscador */}
      <div className={styles.searchSection}>
        <div className={styles.searchWrap}>
          <span className={styles.searchIcon}>♪</span>
          <input
            className={styles.searchInput}
            type="text"
            placeholder="Escribe el nombre de una canción o artista..."
            value={query}
            onChange={handleQueryChange}
          />
          {searching && <span className={styles.searchSpinner}>◉</span>}
        </div>

        {searchResults.length > 0 && (
          <div className={styles.dropdown}>
            {searchResults.map(r => (
              <button key={r.track_id} className={styles.dropdownItem} onClick={() => selectTrack(r)}>
                {r.album_image
                  ? <img src={r.album_image} alt="" className={styles.dropdownThumb} />
                  : <div className={styles.dropdownThumbEmpty}>♪</div>
                }
                <div className={styles.dropdownText}>
                  <span className={styles.dropdownName}>{r.name}</span>
                  <span className={styles.dropdownArtist}>{r.artist} · {r.album}</span>
                </div>
                <span className={styles.dropdownPop}>{r.popularity}</span>
              </button>
            ))}
          </div>
        )}

        {searchError && <div className={styles.errorBox}>⚠ {searchError}</div>}
      </div>

      {/* Track card */}
      {track && (
        <div className={styles.trackCard}>
          <div className={styles.trackLeft}>
            {track.album_image
              ? <img src={track.album_image} alt={track.name} className={styles.trackCover} />
              : <div className={styles.trackCoverEmpty}>♪</div>
            }
            <div className={styles.trackInfo}>
              <span className={styles.trackName}>{track.name}</span>
              <span className={styles.trackArtist}>{track.artist}</span>
              <span className={styles.trackAlbum}>{track.album}</span>
              {track.release_date && (
                <span className={styles.trackMeta}>
                  Lanzamiento: {track.release_date}
                  {track.explicit && <span className={styles.explicitBadge}>E</span>}
                </span>
              )}
            </div>
          </div>

          <div className={styles.statsSection}>
            <h4 className={styles.statsTitle}>SEÑALES DE SPOTIFY</h4>
            
            <StatBar
              label="DURACIÓN" value={track.duration_ms / 1000} max={360}
              color="#27ae60" format={v => `${Math.floor(v/60)}:${String(Math.round(v%60)).padStart(2,'0')}`}
            />
            <div className={styles.chipRow}>
              {track.explicit && <span className={styles.chip} style={{borderColor:'#c0392b',color:'#c0392b'}}>EXPLICIT</span>}
              <span className={styles.chip}>TRACK #{track.track_number}</span>
              {track.available_markets > 100 && <span className={styles.chip} style={{borderColor:'#27ae60',color:'#27ae60'}}>DISTRIBUCIÓN GLOBAL</span>}
            </div>
          </div>
        </div>
      )}

      {/* Parámetros */}
      {track && (
        <div className={styles.paramsSection}>
          <h3 className={styles.paramsTitle}>CONTEXTO DE LANZAMIENTO</h3>
          <p className={styles.paramsDesc}>
            Ajusta los parámetros que el modelo usará junto con los datos de Spotify para predecir.
          </p>

          <div className={styles.paramsGrid}>
            <div className={styles.paramField}>
              <label className={styles.paramLabel}>AÑO DE ENTRADA AL CHART</label>
              <input
                type="number" min="1958" max="2030" value={year}
                onChange={e => setYear(Number(e.target.value))}
                className={styles.paramInput}
              />
            </div>

            <div className={styles.paramField}>
              <label className={styles.paramLabel}>MES DE ENTRADA</label>
              <select value={month} onChange={e => setMonth(Number(e.target.value))} className={styles.paramSelect}>
                {MONTHS.map((m, i) => <option key={i+1} value={i+1}>{m}</option>)}
              </select>
            </div>

            <div className={styles.paramField}>
              <label className={styles.paramLabel}>POSICIÓN DE DEBUT — <span style={{color:"var(--gold)"}}>#{position}</span></label>
              <input
                type="range" min="1" max="100" value={position}
                onChange={e => setPosition(Number(e.target.value))}
                className={styles.paramRange}
              />
              <div className={styles.rangeLimits}><span>#1</span><span>#100</span></div>
            </div>

            <div className={styles.paramField}>
              <label className={styles.paramLabel}>¿PRIMERA SEMANA EN EL CHART?</label>
              <button
                className={`${styles.toggle} ${isDebut ? styles.toggleOn : ''}`}
                onClick={() => setIsDebut(d => !d)}
              >
                {isDebut ? '✓  SÍ — DEBUT' : '✗  NO — YA ESTABA EN EL CHART'}
              </button>
            </div>
          </div>

          <button className={styles.predictBtn} onClick={predict} disabled={predicting}>
            {predicting
              ? '⟳  ANALIZANDO...'
              : `PREDECIR PARA "${track.name.toUpperCase()}" →`}
          </button>

          {predError && (
            <div className={styles.errorBox}>
              ⚠ {predError} — ¿Está corriendo la API? <code>uvicorn api.main:app --reload</code>
            </div>
          )}
        </div>
      )}

      {/* Resultados */}
      {(regResult || clfResult) && (
        <div className={styles.resultsGrid}>
          <div className={styles.resultCard}>
            <div className={styles.resultTag}>REGRESIÓN</div>
            <p className={styles.resultQuestion}>¿Cuántas semanas durará en el chart?</p>
            <span className={styles.resultBig}>{regResult?.prediction}</span>
            <span className={styles.resultUnit}>semanas estimadas en el Billboard Hot 100</span>
            <div className={styles.resultMeta}>
              Modelo: Random Forest · RMSE = 3.88 semanas · R² = 0.737
            </div>
          </div>

          <div className={`${styles.resultCard} ${clfResult?.prediction === 1 ? styles.resultGreen : styles.resultDim}`}>
            <div className={`${styles.resultTag} ${styles.resultTagRed}`}>CLASIFICACIÓN</div>
            <p className={styles.resultQuestion}>¿Llegará al Top 10?</p>
            <span className={styles.resultBig}>{clfResult?.label}</span>
            <div className={styles.probBar}>
              <div className={styles.probFill} style={{ width: `${(clfResult?.probability_top10 || 0) * 100}%` }} />
            </div>
            <span className={styles.resultUnit}>
              Probabilidad: {((clfResult?.probability_top10 || 0) * 100).toFixed(1)}%
              &nbsp;·&nbsp; Confianza: {clfResult?.confidence}
            </span>
            <div className={styles.resultMeta}>
              Mejor clasificador · F1-weighted · AUC-ROC (sin accuracy sola por desbalance de clases)
            </div>
          </div>
        </div>
      )}

    </div>
  )
}
