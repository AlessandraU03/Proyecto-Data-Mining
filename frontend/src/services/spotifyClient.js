/**
 * spotifyClient.js
 * Spotify Web API — Client Credentials flow desde el navegador.
 * Nota: /v1/audio-features deprecado nov 2024. Usamos search + track details.
 */
const CLIENT_ID = import.meta.env.VITE_SPOTIFY_CLIENT_ID
const CLIENT_SECRET = import.meta.env.VITE_SPOTIFY_CLIENT_SECRET


let _token = null
let _expiresAt = 0

async function getToken() {
  if (_token && Date.now() < _expiresAt - 60000) return _token
  const creds = btoa(`${CLIENT_ID}:${CLIENT_SECRET}`)
  const resp = await fetch('https://accounts.spotify.com/api/token', {
    method: 'POST',
    headers: {
      'Authorization': `Basic ${creds}`,
      'Content-Type': 'application/x-www-form-urlencoded',
    },
    body: 'grant_type=client_credentials',
  })
  if (!resp.ok) throw new Error('No se pudo autenticar con Spotify')
  const data = await resp.json()
  _token = data.access_token
  _expiresAt = Date.now() + data.expires_in * 1000
  return _token
}

export async function searchTracks(q) {
  const token = await getToken()
  const resp = await fetch(
    `https://api.spotify.com/v1/search?q=${encodeURIComponent(q)}&type=track&limit=5`,
    { headers: { Authorization: `Bearer ${token}` } }
  )
  if (!resp.ok) throw new Error('Error buscando en Spotify')
  const data = await resp.json()
  return data.tracks.items.map(t => ({
    track_id: t.id,
    name: t.name,
    artist: t.artists[0].name,
    album: t.album.name,
    album_image: t.album.images[0]?.url ?? null,
    // popularity puede venir como 0 en Client Credentials para tracks muy nuevos
    popularity: typeof t.popularity === 'number' ? t.popularity : 50,
    release_date: t.album.release_date ?? '',
    available_markets: Array.isArray(t.available_markets) ? t.available_markets.length : 0,
    explicit: t.explicit ?? false,
    duration_ms: t.duration_ms ?? 0,
    track_number: t.track_number ?? 1,
  }))
}

export async function searchWithFeatures(q) {
  const tracks = await searchTracks(q)
  if (!tracks.length) throw new Error('Canción no encontrada')
  const t = tracks[0]

  const releaseYear  = t.release_date ? parseInt(t.release_date.split('-')[0]) : 2020
  const releaseMonth = t.release_date ? parseInt(t.release_date.split('-')[1] ?? '6') : 6

  return {
    ...t,
    release_year: releaseYear,
    release_month: releaseMonth,
    audio_features: {
      popularity_normalized: t.popularity / 100,
      markets_normalized: Math.min(t.available_markets / 180, 1),
      duration_min: t.duration_ms / 60000,
      explicit: t.explicit ? 1 : 0,
    },
    results: tracks,
  }
}