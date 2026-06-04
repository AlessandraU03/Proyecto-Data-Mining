-- ============================================================
-- schema.sql — Esquema estrella Billboard Hot 100
-- DuckDB
-- ============================================================
--
-- DISEÑO:
--   Esquema estrella con una tabla de hechos central y cuatro
--   dimensiones. Se eligió estrella (vs copo de nieve) porque:
--   - Las dimensiones son pequeñas y no tienen sub-dimensiones
--     significativas que justifiquen normalización adicional
--   - Optimiza las JOINs en consultas OLAP analíticas
--   - Facilita la legibilidad del esquema
--
-- GRANULARIDAD de fact_chart_entries:
--   Una fila = una canción en una posición específica en una
--   semana específica del chart.
-- ============================================================

-- ── DIMENSIONES ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS dim_time (
    time_id       INTEGER PRIMARY KEY,
    date          DATE NOT NULL,
    year          INTEGER NOT NULL,
    month         INTEGER NOT NULL,       -- 1–12
    month_name    VARCHAR NOT NULL,
    week_of_year  INTEGER NOT NULL,       -- 1–53
    quarter       INTEGER NOT NULL,       -- 1–4
    decade        INTEGER NOT NULL,       -- 1950, 1960, ..., 2020
    is_q4         BOOLEAN NOT NULL        -- temporada navideña oct–dic
);

CREATE TABLE IF NOT EXISTS dim_artist (
    artist_id     INTEGER PRIMARY KEY,
    artist_name   VARCHAR NOT NULL,
    artist_slug   VARCHAR NOT NULL        -- lowercase, sin espacios
);

CREATE TABLE IF NOT EXISTS dim_song (
    song_id       INTEGER PRIMARY KEY,
    song_title    VARCHAR NOT NULL,
    artist_id     INTEGER NOT NULL REFERENCES dim_artist(artist_id),
    song_slug     VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_position_band (
    band_id       INTEGER PRIMARY KEY,
    band_name     VARCHAR NOT NULL,       -- "Top 10", "11–20", etc.
    min_position  INTEGER NOT NULL,
    max_position  INTEGER NOT NULL
);

-- ── TABLA DE HECHOS ───────────────────────────────────────────

CREATE TABLE IF NOT EXISTS fact_chart_entries (
    entry_id         INTEGER PRIMARY KEY,
    time_id          INTEGER NOT NULL REFERENCES dim_time(time_id),
    song_id          INTEGER NOT NULL REFERENCES dim_song(song_id),
    artist_id        INTEGER NOT NULL REFERENCES dim_artist(artist_id),
    band_id          INTEGER NOT NULL REFERENCES dim_position_band(band_id),

    -- Métricas (medidas del hecho)
    position         INTEGER NOT NULL,        -- posición en el chart esa semana
    last_position    FLOAT,                   -- posición la semana anterior (NULL si debut)
    peak_position    INTEGER NOT NULL,        -- mejor posición histórica
    weeks_on_chart   INTEGER NOT NULL,        -- semanas acumuladas en el chart
    position_change  FLOAT,                   -- delta posición (sube si positivo)
    is_debut         BOOLEAN NOT NULL,        -- ¿primera semana en el chart?

    -- Targets de ML (desnormalizados intencionalmente para consultas rápidas)
    top10            BOOLEAN NOT NULL         -- peak_position <= 10
);

-- ── ÍNDICES PARA CONSULTAS OLAP ───────────────────────────────

CREATE INDEX IF NOT EXISTS idx_fact_time    ON fact_chart_entries(time_id);
CREATE INDEX IF NOT EXISTS idx_fact_song    ON fact_chart_entries(song_id);
CREATE INDEX IF NOT EXISTS idx_fact_artist  ON fact_chart_entries(artist_id);
CREATE INDEX IF NOT EXISTS idx_fact_year    ON fact_chart_entries(time_id);  -- via dim_time
