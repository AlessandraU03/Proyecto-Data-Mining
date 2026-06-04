const BASE = '/api'

async function get(path) {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`)
  return res.json()
}

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`)
  return res.json()
}

export const api = {
  // OLAP
  songsPerYear: () => get('/olap/songs-per-year'),
  avgWeeksByDecade: () => get('/olap/avg-weeks-by-decade'),
  topArtists: (limit = 15) => get(`/olap/top-artists?limit=${limit}`),
  top10RateByDecade: () => get('/olap/top10-rate-by-decade'),
  monthlyEntries: (year) => get(`/olap/monthly-entries${year ? `?year=${year}` : ''}`),
  positionBandDistribution: () => get('/olap/position-band-distribution'),
  artistDetail: (name) => get(`/olap/artist-detail/${encodeURIComponent(name)}`),

  // Predicción
  predictWeeks: (data) => post('/predict/weeks-on-chart', data),
  predictTop10: (data) => post('/predict/top10', data),
  modelResults: () => get('/predict/model-results'),

  // Spotify
  searchTrack: (q) => get(`/spotify/search?q=${encodeURIComponent(q)}`),

  // Meta
  status: () => get('/meta/status'),
  trainingResults: () => get('/meta/training-results'),
}