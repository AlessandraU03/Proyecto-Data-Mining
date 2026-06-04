"""
routers/spotify.py
------------------
Integración con Spotify Web API para obtener audio features de canciones.
Usado por el predictor para enriquecer la entrada del modelo con características reales.
"""

from fastapi import APIRouter, HTTPException
import os
import requests
import base64

router = APIRouter()

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

_token_cache = {"token": None, "expires_at": 0}


def get_spotify_token() -> str:
    import time
    if _token_cache["token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["token"]

    creds = base64.b64encode(
        f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}".encode()
    ).decode()

    resp = requests.post(
        "https://accounts.spotify.com/api/token",
        headers={"Authorization": f"Basic {creds}"},
        data={"grant_type": "client_credentials"},
        timeout=10,
    )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Spotify auth failed: {resp.text}")

    data = resp.json()
    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + data["expires_in"]
    return _token_cache["token"]


@router.get("/search")
def search_track(q: str):
    """
    Busca una canción en Spotify y retorna sus audio features.
    Ejemplo: /spotify/search?q=Flowers+Miley+Cyrus
    """
    token = get_spotify_token()
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Buscar la canción
    search_resp = requests.get(
        "https://api.spotify.com/v1/search",
        headers=headers,
        params={"q": q, "type": "track", "limit": 5},
        timeout=10,
    )
    if search_resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Error buscando en Spotify")

    tracks = search_resp.json()["tracks"]["items"]
    if not tracks:
        raise HTTPException(status_code=404, detail="Canción no encontrada en Spotify")

    track = tracks[0]
    track_id = track["id"]

    # 2. Obtener audio features
    feat_resp = requests.get(
        f"https://api.spotify.com/v1/audio-features/{track_id}",
        headers=headers,
        timeout=10,
    )
    if feat_resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Error obteniendo audio features")

    features = feat_resp.json()

    return {
        "track_id": track_id,
        "name": track["name"],
        "artist": track["artists"][0]["name"],
        "album": track["album"]["name"],
        "album_image": track["album"]["images"][0]["url"] if track["album"]["images"] else None,
        "popularity": track["popularity"],
        "audio_features": {
            "danceability": features.get("danceability"),
            "energy": features.get("energy"),
            "valence": features.get("valence"),
            "tempo": features.get("tempo"),
            "loudness": features.get("loudness"),
            "acousticness": features.get("acousticness"),
            "instrumentalness": features.get("instrumentalness"),
            "speechiness": features.get("speechiness"),
            "liveness": features.get("liveness"),
            "duration_ms": features.get("duration_ms"),
            "key": features.get("key"),
            "mode": features.get("mode"),
            "time_signature": features.get("time_signature"),
        },
        "results": [
            {
                "track_id": t["id"],
                "name": t["name"],
                "artist": t["artists"][0]["name"],
                "album_image": t["album"]["images"][0]["url"] if t["album"]["images"] else None,
            }
            for t in tracks
        ]
    }