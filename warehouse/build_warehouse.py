"""
build_warehouse.py
------------------
Construye el Data Warehouse en DuckDB a partir del parquet procesado.

Diseño:
  Esquema estrella con granularidad de entrada semanal al chart.
  Ver warehouse/schema.sql para justificacion del diseno.

Uso:
  python warehouse/build_warehouse.py
"""

import duckdb
import pandas as pd
from pathlib import Path

PROCESSED = Path(__file__).parent.parent / "data" / "processed" / "billboard_clean.parquet"
DB_PATH = Path(__file__).parent / "billboard.duckdb"

MONTH_NAMES = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December",
}

POSITION_BANDS = [
    (1, "Top 10", 1, 10),
    (2, "11-20", 11, 20),
    (3, "21-50", 21, 50),
    (4, "51-100", 51, 100),
]


def load_data() -> pd.DataFrame:
    print(f"Cargando {PROCESSED}...")
    df = pd.read_parquet(PROCESSED)
    print(f"   Shape: {df.shape}")
    return df


def build_dim_time(df: pd.DataFrame) -> pd.DataFrame:
    dates = df["date"].drop_duplicates().sort_values().reset_index(drop=True)
    dim = pd.DataFrame({
        "time_id": range(1, len(dates) + 1),
        "date": dates,
        "year": dates.dt.year,
        "month": dates.dt.month,
        "month_name": dates.dt.month.map(MONTH_NAMES),
        "week_of_year": dates.dt.isocalendar().week.astype(int),
        "quarter": dates.dt.quarter,
        "decade": (dates.dt.year // 10) * 10,
        "is_q4": dates.dt.month.isin([10, 11, 12]),
    })
    print(f"   dim_time: {len(dim)} filas")
    return dim


def build_dim_artist(df: pd.DataFrame) -> pd.DataFrame:
    artists = df["artist"].drop_duplicates().sort_values().reset_index(drop=True)
    dim = pd.DataFrame({
        "artist_id": range(1, len(artists) + 1),
        "artist_name": artists,
        "artist_slug": artists.str.lower().str.replace(r"\s+", "_", regex=True).str.replace(r"[^\w_]", "", regex=True),
    })
    print(f"   dim_artist: {len(dim)} filas")
    return dim


def build_dim_song(df: pd.DataFrame, dim_artist: pd.DataFrame) -> pd.DataFrame:
    songs = df[["song", "artist"]].drop_duplicates().sort_values("song").reset_index(drop=True)
    songs = songs.merge(dim_artist[["artist_id", "artist_name"]], left_on="artist", right_on="artist_name", how="left")
    dim = pd.DataFrame({
        "song_id": range(1, len(songs) + 1),
        "song_title": songs["song"],
        "artist_id": songs["artist_id"].fillna(0).astype(int),
        "song_slug": songs["song"].str.lower().str.replace(r"\s+", "_", regex=True).str.replace(r"[^\w_]", "", regex=True),
    })
    print(f"   dim_song: {len(dim)} filas")
    return dim


def build_dim_position_band() -> pd.DataFrame:
    dim = pd.DataFrame(POSITION_BANDS, columns=["band_id", "band_name", "min_position", "max_position"])
    print(f"   dim_position_band: {len(dim)} filas")
    return dim


def build_fact(df: pd.DataFrame, dim_time, dim_artist, dim_song) -> pd.DataFrame:
    fact = df.copy()

    fact = fact.merge(dim_time[["time_id", "date"]], on="date", how="left")
    fact = fact.merge(dim_artist[["artist_id", "artist_name"]], left_on="artist", right_on="artist_name", how="left")
    fact = fact.merge(dim_song[["song_id", "song_title", "artist_id"]], left_on=["song", "artist_id"], right_on=["song_title", "artist_id"], how="left")

    pos_col = "position" if "position" in fact.columns else "rank"

    # Banda de posicion
    def get_band(p):
        if p <= 10: return 1
        elif p <= 20: return 2
        elif p <= 50: return 3
        else: return 4

    fact["band_id"] = fact[pos_col].apply(get_band)

    result = pd.DataFrame({
        "entry_id": range(1, len(fact) + 1),
        "time_id": fact["time_id"].fillna(1).astype(int),
        "song_id": fact["song_id"].fillna(1).astype(int),
        "artist_id": fact["artist_id"].fillna(1).astype(int),
        "band_id": fact["band_id"].astype(int),
        "position": fact[pos_col].astype(int),
        "last_position": fact.get("last_position", pd.Series([None]*len(fact))),
        "peak_position": fact["peak_position"].astype(int),
        "weeks_on_chart": fact["weeks_on_chart"].astype(int),
        "position_change": fact.get("position_change", pd.Series([0.0]*len(fact))).fillna(0),
        "is_debut": fact.get("is_debut", pd.Series([False]*len(fact))).astype(bool),
        "top10": fact["top10"].astype(bool),
    })
    print(f"   fact_chart_entries: {len(result)} filas")
    return result


def write_to_duckdb(dim_time, dim_artist, dim_song, dim_band, fact):
    print(f"\nEscribiendo en {DB_PATH}...")
    DB_PATH.unlink(missing_ok=True)

    con = duckdb.connect(str(DB_PATH))

    con.execute("""
        CREATE TABLE dim_time (
            time_id INTEGER PRIMARY KEY,
            date DATE NOT NULL,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            month_name VARCHAR NOT NULL,
            week_of_year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            decade INTEGER NOT NULL,
            is_q4 BOOLEAN NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE dim_artist (
            artist_id INTEGER PRIMARY KEY,
            artist_name VARCHAR NOT NULL,
            artist_slug VARCHAR NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE dim_song (
            song_id INTEGER PRIMARY KEY,
            song_title VARCHAR NOT NULL,
            artist_id INTEGER NOT NULL,
            song_slug VARCHAR NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE dim_position_band (
            band_id INTEGER PRIMARY KEY,
            band_name VARCHAR NOT NULL,
            min_position INTEGER NOT NULL,
            max_position INTEGER NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE fact_chart_entries (
            entry_id INTEGER PRIMARY KEY,
            time_id INTEGER NOT NULL,
            song_id INTEGER NOT NULL,
            artist_id INTEGER NOT NULL,
            band_id INTEGER NOT NULL,
            position INTEGER NOT NULL,
            last_position FLOAT,
            peak_position INTEGER NOT NULL,
            weeks_on_chart INTEGER NOT NULL,
            position_change FLOAT,
            is_debut BOOLEAN NOT NULL,
            top10 BOOLEAN NOT NULL
        )
    """)

    con.register("dim_time_df", dim_time)
    con.register("dim_artist_df", dim_artist)
    con.register("dim_song_df", dim_song)
    con.register("dim_band_df", dim_band)
    con.register("fact_df", fact)

    con.execute("INSERT INTO dim_time SELECT * FROM dim_time_df")
    con.execute("INSERT INTO dim_artist SELECT * FROM dim_artist_df")
    con.execute("INSERT INTO dim_song SELECT * FROM dim_song_df")
    con.execute("INSERT INTO dim_position_band SELECT * FROM dim_band_df")
    con.execute("INSERT INTO fact_chart_entries SELECT * FROM fact_df")

    con.execute("CREATE INDEX idx_fact_time   ON fact_chart_entries(time_id)")
    con.execute("CREATE INDEX idx_fact_song   ON fact_chart_entries(song_id)")
    con.execute("CREATE INDEX idx_fact_artist ON fact_chart_entries(artist_id)")

    for table in ["dim_time", "dim_artist", "dim_song", "dim_position_band", "fact_chart_entries"]:
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"   OK {table}: {n:,} filas")

    con.close()


def main():
    print("=" * 60)
    print("BUILD WAREHOUSE - Billboard Hot 100 (DuckDB)")
    print("=" * 60)

    df = load_data()

    print("\nConstruyendo dimensiones...")
    dim_time = build_dim_time(df)
    dim_artist = build_dim_artist(df)
    dim_song = build_dim_song(df, dim_artist)
    dim_band = build_dim_position_band()

    print("\nConstruyendo tabla de hechos...")
    fact = build_fact(df, dim_time, dim_artist, dim_song)

    write_to_duckdb(dim_time, dim_artist, dim_song, dim_band, fact)

    print(f"\nWarehouse construido en: {DB_PATH}")
    size_mb = DB_PATH.stat().st_size / 1_048_576
    print(f"Tamanio: {size_mb:.1f} MB")


if __name__ == "__main__":
    main()