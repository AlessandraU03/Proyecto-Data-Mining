import { useState, useEffect } from 'react'
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area
} from 'recharts'
import { api } from '../services/api.js'
import styles from './Dashboard.module.css'

const GOLD = '#c9a84c'
const RED = '#c0392b'
const WHITE = '#f5f0e8'

function StatCard({ label, value, sub }) {
  return (
    <div className={styles.statCard}>
      <span className={styles.statLabel}>{label}</span>
      <span className={styles.statValue}>{value}</span>
      {sub && <span className={styles.statSub}>{sub}</span>}
    </div>
  )
}

function SectionTitle({ children }) {
  return <h2 className={styles.sectionTitle}>{children}</h2>
}

export default function Dashboard() {
  const [songsPerYear, setSongsPerYear] = useState([])
  const [avgWeeks, setAvgWeeks] = useState([])
  const [topArtists, setTopArtists] = useState([])
  const [top10Rate, setTop10Rate] = useState([])
  const [monthlyEntries, setMonthlyEntries] = useState([])
  const [bandDist, setBandDist] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([
      api.songsPerYear(),
      api.avgWeeksByDecade(),
      api.topArtists(12),
      api.top10RateByDecade(),
      api.monthlyEntries(),
      api.positionBandDistribution(),
    ])
      .then(([spy, aw, ta, t10, me, bd]) => {
        setSongsPerYear(spy)
        setAvgWeeks(aw)
        setTopArtists(ta)
        setTop10Rate(t10)
        setMonthlyEntries(me)
        setBandDist(bd)
        setLoading(false)
      })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [])

  if (loading) return (
    <div className={styles.loading}>
      <span className={styles.loadingText}>CARGANDO WAREHOUSE</span>
      <div className={styles.loadingBar}><div className={styles.loadingFill} /></div>
    </div>
  )

  if (error) return (
    <div className={styles.error}>
      <span className={styles.errorIcon}>⚠</span>
      <span>{error}</span>
      <span className={styles.errorHint}>Asegúrate de que la API esté corriendo: uvicorn api.main:app --reload</span>
    </div>
  )

  const totalEntries = songsPerYear.reduce((s, d) => s + (d.unique_songs || 0), 0)
  const maxArtistEntries = topArtists[0]?.chart_entries || 0
  const maxWeeksDecade = avgWeeks.reduce((a, b) => a.avg_weeks > b.avg_weeks ? a : b, {})

  return (
    <div className={styles.page}>

      {/* KPI Row */}
      <div className={styles.kpiRow}>
        <StatCard label="CANCIONES ÚNICAS" value={totalEntries.toLocaleString()} sub="1958–2024" />
        <StatCard label="DÉCADAS ANALIZADAS" value={avgWeeks.length} sub="desde 1950" />
        <StatCard label="TOP ARTISTA" value={topArtists[0]?.artist_name || '—'} sub={`${maxArtistEntries.toLocaleString()} entradas`} />
        <StatCard label="DECADE MÁS DURADERA" value={`${maxWeeksDecade.decade}s`} sub={`${maxWeeksDecade.avg_weeks} sem. promedio`} />
      </div>

      {/* Songs per year */}
      <section className={styles.section}>
        <SectionTitle>CANCIONES EN CHART POR AÑO</SectionTitle>
        <p className={styles.desc}>Operación OLAP: COUNT(DISTINCT song_id) agrupado por año vía dim_time</p>
        <div className={styles.chartWrap}>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={songsPerYear} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="goldGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={GOLD} stopOpacity={0.3} />
                  <stop offset="95%" stopColor={GOLD} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#1a1a1a" vertical={false} />
              <XAxis dataKey="year" tick={{ fill: '#666', fontSize: 10, fontFamily: 'DM Mono' }} tickLine={false} />
              <YAxis tick={{ fill: '#666', fontSize: 10, fontFamily: 'DM Mono' }} tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{ background: '#111', border: '1px solid #333', borderRadius: 0, fontFamily: 'DM Mono', fontSize: 11 }}
                labelStyle={{ color: GOLD }}
                itemStyle={{ color: WHITE }}
              />
              <Area type="monotone" dataKey="unique_songs" stroke={GOLD} strokeWidth={1.5} fill="url(#goldGrad)" name="Canciones" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* Two columns */}
      <div className={styles.twoCol}>
        {/* Avg weeks by decade */}
        <section className={styles.section}>
          <SectionTitle>SEMANAS PROMEDIO POR DÉCADA</SectionTitle>
          <p className={styles.desc}>Roll-up temporal: AVG(weeks_on_chart) por década</p>
          <div className={styles.chartWrap}>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={avgWeeks} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid stroke="#1a1a1a" vertical={false} />
                <XAxis dataKey="decade" tick={{ fill: '#666', fontSize: 10, fontFamily: 'DM Mono' }} tickLine={false} />
                <YAxis tick={{ fill: '#666', fontSize: 10, fontFamily: 'DM Mono' }} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ background: '#111', border: '1px solid #333', borderRadius: 0, fontFamily: 'DM Mono', fontSize: 11 }}
                  labelStyle={{ color: GOLD }}
                  itemStyle={{ color: WHITE }}
                />
                <Bar dataKey="avg_weeks" fill={GOLD} radius={[2, 2, 0, 0]} name="Sem. prom." />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Top10 rate */}
        <section className={styles.section}>
          <SectionTitle>% CANCIONES EN TOP 10 POR DÉCADA</SectionTitle>
          <p className={styles.desc}>Variable target de clasificación analizada por época</p>
          <div className={styles.chartWrap}>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={top10Rate} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid stroke="#1a1a1a" vertical={false} />
                <XAxis dataKey="decade" tick={{ fill: '#666', fontSize: 10, fontFamily: 'DM Mono' }} tickLine={false} />
                <YAxis tick={{ fill: '#666', fontSize: 10, fontFamily: 'DM Mono' }} tickLine={false} axisLine={false} unit="%" />
                <Tooltip
                  contentStyle={{ background: '#111', border: '1px solid #333', borderRadius: 0, fontFamily: 'DM Mono', fontSize: 11 }}
                  labelStyle={{ color: GOLD }}
                  itemStyle={{ color: WHITE }}
                />
                <Bar dataKey="top10_pct" fill={RED} radius={[2, 2, 0, 0]} name="% Top 10" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Top artists */}
      <section className={styles.section}>
        <SectionTitle>TOP ARTISTAS POR ENTRADAS AL CHART</SectionTitle>
        <p className={styles.desc}>Drill-down por dimensión dim_artist — JOIN con fact_chart_entries</p>
        <div className={styles.artistList}>
          {topArtists.map((a, i) => (
            <div key={a.artist_name} className={styles.artistRow}>
              <span className={styles.artistRank}>#{i + 1}</span>
              <span className={styles.artistName}>{a.artist_name}</span>
              <div className={styles.artistBar}>
                <div
                  className={styles.artistBarFill}
                  style={{ width: `${(a.chart_entries / maxArtistEntries) * 100}%` }}
                />
              </div>
              <span className={styles.artistCount}>{a.chart_entries.toLocaleString()}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Monthly + Band distribution */}
      <div className={styles.twoCol}>
        <section className={styles.section}>
          <SectionTitle>ENTRADAS POR MES (HISTÓRICO)</SectionTitle>
          <p className={styles.desc}>Estacionalidad — análisis de la variable is_q4</p>
          <div className={styles.chartWrap}>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={monthlyEntries} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid stroke="#1a1a1a" vertical={false} />
                <XAxis dataKey="month_name" tick={{ fill: '#666', fontSize: 9, fontFamily: 'DM Mono' }} tickLine={false} interval={0} angle={-30} textAnchor="end" height={40} />
                <YAxis tick={{ fill: '#666', fontSize: 10, fontFamily: 'DM Mono' }} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ background: '#111', border: '1px solid #333', borderRadius: 0, fontFamily: 'DM Mono', fontSize: 11 }}
                  labelStyle={{ color: GOLD }}
                  itemStyle={{ color: WHITE }}
                />
                <Bar dataKey="entries" fill="#3a6ea5" radius={[2, 2, 0, 0]} name="Entradas" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className={styles.section}>
          <SectionTitle>DISTRIBUCIÓN POR BANDA DE POSICIÓN</SectionTitle>
          <p className={styles.desc}>dim_position_band — modelo dimensional</p>
          <div className={styles.bandList}>
            {bandDist.map(b => (
              <div key={b.band_name} className={styles.bandRow}>
                <span className={styles.bandName}>{b.band_name}</span>
                <div className={styles.bandBar}>
                  <div
                    className={styles.bandBarFill}
                    style={{ width: `${(b.entries / (bandDist[0]?.entries || 1)) * 100}%` }}
                  />
                </div>
                <span className={styles.bandCount}>{b.entries?.toLocaleString()}</span>
                <span className={styles.bandWeeks}>{b.avg_weeks} sem.</span>
              </div>
            ))}
          </div>
        </section>
      </div>

    </div>
  )
}
