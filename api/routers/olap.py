"""
routers/olap.py
---------------
Endpoints OLAP que consultan el warehouse DuckDB.
Cada query está diseñada para operaciones dimensionales reales
(drill-down por año/mes/artista, roll-up por década).
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
import duckdb
from pathlib import Path

router = APIRouter()
DB_PATH = Path(__file__).parent.parent.parent / "warehouse" / "billboard.duckdb"


def get_con():
    if not DB_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Warehouse no construido. Ejecuta: python warehouse/build_warehouse.py"
        )
    return duckdb.connect(str(DB_PATH), read_only=True)


@router.get("/songs-per-year")
def songs_per_year():
    """Número de canciones únicas en el chart por año."""
    con = get_con()
    result = con.execute("""
        SELECT t.year, COUNT(DISTINCT f.song_id) AS unique_songs
        FROM fact_chart_entries f
        JOIN dim_time t ON f.time_id = t.time_id
        GROUP BY t.year
        ORDER BY t.year
    """).fetchdf()
    con.close()
    return result.to_dict(orient="records")


@router.get("/avg-weeks-by-decade")
def avg_weeks_by_decade():
    """Promedio de semanas en chart por década (drill-up temporal)."""
    con = get_con()
    result = con.execute("""
        SELECT t.decade,
               ROUND(AVG(f.weeks_on_chart), 2) AS avg_weeks,
               COUNT(*) AS total_entries
        FROM fact_chart_entries f
        JOIN dim_time t ON f.time_id = t.time_id
        GROUP BY t.decade
        ORDER BY t.decade
    """).fetchdf()
    con.close()
    return result.to_dict(orient="records")


@router.get("/top-artists")
def top_artists(limit: int = Query(default=15, ge=5, le=50)):
    """Artistas con más entradas al chart histórico."""
    con = get_con()
    result = con.execute(f"""
        SELECT a.artist_name,
               COUNT(*) AS chart_entries,
               COUNT(DISTINCT f.song_id) AS unique_songs,
               MIN(f.peak_position) AS best_position
        FROM fact_chart_entries f
        JOIN dim_artist a ON f.artist_id = a.artist_id
        GROUP BY a.artist_name
        ORDER BY chart_entries DESC
        LIMIT {limit}
    """).fetchdf()
    con.close()
    return result.to_dict(orient="records")


@router.get("/top10-rate-by-decade")
def top10_rate_by_decade():
    """Porcentaje de canciones que llegaron al Top 10 por década."""
    con = get_con()
    result = con.execute("""
        SELECT t.decade,
               ROUND(AVG(CAST(f.top10 AS INTEGER)) * 100, 2) AS top10_pct,
               COUNT(DISTINCT f.song_id) AS unique_songs
        FROM fact_chart_entries f
        JOIN dim_time t ON f.time_id = t.time_id
        GROUP BY t.decade
        ORDER BY t.decade
    """).fetchdf()
    con.close()
    return result.to_dict(orient="records")


@router.get("/monthly-entries")
def monthly_entries(year: Optional[int] = None):
    """Entradas al chart por mes (drill-down mensual, filtrable por año)."""
    con = get_con()
    where = f"WHERE t.year = {year}" if year else ""
    result = con.execute(f"""
        SELECT t.month, t.month_name,
               COUNT(*) AS entries,
               ROUND(AVG(f.weeks_on_chart), 2) AS avg_weeks
        FROM fact_chart_entries f
        JOIN dim_time t ON f.time_id = t.time_id
        {where}
        GROUP BY t.month, t.month_name
        ORDER BY t.month
    """).fetchdf()
    con.close()
    return result.to_dict(orient="records")


@router.get("/position-band-distribution")
def position_band_distribution():
    """Distribución de entradas por banda de posición."""
    con = get_con()
    result = con.execute("""
        SELECT pb.band_name, COUNT(*) AS entries,
               ROUND(AVG(f.weeks_on_chart), 2) AS avg_weeks
        FROM fact_chart_entries f
        JOIN dim_position_band pb ON f.band_id = pb.band_id
        GROUP BY pb.band_name, pb.band_id
        ORDER BY pb.band_id
    """).fetchdf()
    con.close()
    return result.to_dict(orient="records")


@router.get("/artist-detail/{artist_name}")
def artist_detail(artist_name: str):
    """Detalle de un artista específico: canciones, semanas, posiciones."""
    con = get_con()
    result = con.execute("""
        SELECT s.song_title,
               MAX(f.weeks_on_chart) AS max_weeks,
               MIN(f.peak_position) AS peak_position,
               BOOL_OR(f.top10) AS reached_top10
        FROM fact_chart_entries f
        JOIN dim_artist a ON f.artist_id = a.artist_id
        JOIN dim_song s ON f.song_id = s.song_id
        WHERE LOWER(a.artist_name) LIKE LOWER(?)
        GROUP BY s.song_title
        ORDER BY max_weeks DESC
        LIMIT 20
    """, [f"%{artist_name}%"]).fetchdf()
    con.close()
    return result.to_dict(orient="records")
