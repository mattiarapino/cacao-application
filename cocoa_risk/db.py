"""SQLite database of the app (R2-S4): create tables, write data, read data, update log.

The whole app reads its data only from the file data/cocoa.db. API calls write into
it during an update (cocoa_risk/update.py); the pages never call an API directly.
This keeps the app fast and lets it run without internet (R2-S5).

Every query uses "?" parameters instead of building SQL text from values. This
prevents SQL injection, even if a value comes from user input.

Connections are opened per call and closed right away. Streamlit runs each user
session in its own thread, and a sqlite3 connection must not be shared across threads.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import pandas as pd

from cocoa_risk import catalog, config

# ---------- Schema ----------
# Dates are stored as ISO text "YYYY-MM-DD": SQLite has no date type, and ISO text
# sorts correctly. Months are stored as the first day of the month.
SCHEMA = """
-- Daily cocoa futures prices CC=F (R2-S1)
CREATE TABLE IF NOT EXISTS prices (
    date          TEXT PRIMARY KEY,
    open          REAL,
    high          REAL,
    low           REAL,
    close         REAL NOT NULL CHECK (close > 0),          -- USD per tonne
    volume        INTEGER,
    is_roll_jump  INTEGER NOT NULL DEFAULT 0 CHECK (is_roll_jump IN (0, 1))
);

-- The 6 weather locations (R2-S2)
CREATE TABLE IF NOT EXISTS weather_points (
    point_id      TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    country       TEXT NOT NULL CHECK (country IN ('CIV', 'GHA')),
    lat           REAL NOT NULL,
    lon           REAL NOT NULL
);

-- Daily weather per location (R2-S2)
CREATE TABLE IF NOT EXISTS weather_daily (
    date          TEXT NOT NULL,
    point_id      TEXT NOT NULL REFERENCES weather_points(point_id),
    precip_mm     REAL CHECK (precip_mm >= 0),
    temp_mean_c   REAL,
    soil_moisture REAL CHECK (soil_moisture >= 0),          -- m³/m³, 0-7 cm
    PRIMARY KEY (date, point_id)
);

-- Monthly El Niño index RONI (R2-S6); month = centre month of the 3-month season
CREATE TABLE IF NOT EXISTS enso (
    month         TEXT PRIMARY KEY,
    season        TEXT NOT NULL,                            -- e.g. 'DJF'
    roni          REAL NOT NULL
);

-- Description of every series (R2-S7, R2-S8), filled from cocoa_risk/catalog.py
CREATE TABLE IF NOT EXISTS series_catalog (
    series_id     TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    unit          TEXT NOT NULL,
    provider      TEXT NOT NULL,
    remote_id     TEXT NOT NULL,
    source_url    TEXT,
    frequency     TEXT NOT NULL CHECK (frequency IN ('B', 'D', 'W', 'M')),
    category      TEXT NOT NULL,
    table_name    TEXT NOT NULL,
    reason        TEXT
);

-- Values of all simple series (FRED, shares, CFTC, GSCPI) in long format
CREATE TABLE IF NOT EXISTS series_values (
    date          TEXT NOT NULL,
    series_id     TEXT NOT NULL REFERENCES series_catalog(series_id),
    value         REAL NOT NULL,
    PRIMARY KEY (date, series_id)
);

-- Purchase decisions entered in the app (R4-S5)
CREATE TABLE IF NOT EXISTS purchases (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_date TEXT NOT NULL,
    quantity_t    REAL NOT NULL CHECK (quantity_t > 0),
    price_usd_t   REAL NOT NULL CHECK (price_usd_t > 0),
    note          TEXT,
    created_at    TEXT NOT NULL
);

-- One row per source and update run (R2-S5)
CREATE TABLE IF NOT EXISTS update_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source        TEXT NOT NULL,
    run_at        TEXT NOT NULL,                            -- UTC, ISO format
    rows_added    INTEGER NOT NULL DEFAULT 0,
    status        TEXT NOT NULL CHECK (status IN ('ok', 'error', 'offline')),
    message       TEXT
);

-- One weather value per country and day: mean of the 3 locations (R2-S2)
CREATE VIEW IF NOT EXISTS weather_country_daily AS
SELECT date, country,
       AVG(precip_mm)     AS precip_mm,
       AVG(temp_mean_c)   AS temp_mean_c,
       AVG(soil_moisture) AS soil_moisture,
       COUNT(*)           AS n_points
FROM weather_daily JOIN weather_points USING (point_id)
GROUP BY date, country;
"""

# Primary key columns per table; used by upsert() to find existing rows.
TABLE_KEYS: dict[str, tuple[str, ...]] = {
    "prices": ("date",),
    "weather_daily": ("date", "point_id"),
    "enso": ("month",),
    "series_values": ("date", "series_id"),
}


# ---------- Connection ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def _db_path() -> Path:
    """Path of the database file, read at call time so tests can point it elsewhere."""
    return Path(config.DB_PATH)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open a short-lived connection, commit on success, roll back on error, always close.

    Yields:
        An open sqlite3 connection with foreign keys switched on.
    """
    # Open (and if needed create) the database file next to the app.
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    # Commit only if the whole block ran; any error undoes all its writes.
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def init_db() -> None:
    """Create all tables (if missing) and fill the weather locations and the catalog.

    Safe to call on every app start: existing data is never deleted.
    """
    # Create all tables (idempotent), then sync the weather points from config.
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT INTO weather_points (point_id, name, country, lat, lon) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(point_id) DO UPDATE SET name = excluded.name, country = excluded.country, "
            "lat = excluded.lat, lon = excluded.lon",
            [(p["point_id"], p["name"], p["country"], p["lat"], p["lon"])
             for p in config.WEATHER_POINTS],
        )
        # Sync the series catalog, so new or renamed series reach the database on start.
        conn.executemany(
            "INSERT INTO series_catalog (series_id, name, unit, provider, remote_id, source_url, "
            "frequency, category, table_name, reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(series_id) DO UPDATE SET name = excluded.name, unit = excluded.unit, "
            "provider = excluded.provider, remote_id = excluded.remote_id, "
            "source_url = excluded.source_url, frequency = excluded.frequency, "
            "category = excluded.category, table_name = excluded.table_name, "
            "reason = excluded.reason",
            [(s.series_id, s.name, s.unit, s.provider, s.remote_id, s.source_url, s.frequency,
              s.category, s.table, s.reason) for s in catalog.SERIES],
        )


# ---------- Write ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def _count(conn: sqlite3.Connection, table: str) -> int:
    """Number of rows in a table (table names come only from TABLE_KEYS, never from users)."""
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def _upsert_rows(conn: sqlite3.Connection, df: pd.DataFrame, table: str) -> None:
    """Write rows with INSERT ... ON CONFLICT DO UPDATE inside an open connection."""
    if table not in TABLE_KEYS:
        raise ValueError(f"Unknown table for upsert: {table}")
    keys = TABLE_KEYS[table]
    missing = [k for k in keys if k not in df.columns]
    if missing:
        raise ValueError(f"Key columns missing for {table}: {missing}")
    if df.empty:
        return
    cols = list(df.columns)
    updates = [c for c in cols if c not in keys]
    action = (f"UPDATE SET {', '.join(f'{c} = excluded.{c}' for c in updates)}"
              if updates else "NOTHING")
    sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) "
           f"ON CONFLICT({', '.join(keys)}) DO {action}")
    # Convert pandas types (NaN, numpy numbers) into plain Python values for sqlite3.
    clean = df.astype(object).where(df.notna(), None)
    conn.executemany(sql, [tuple(r) for r in clean.itertuples(index=False, name=None)])


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def upsert(df: pd.DataFrame, table: str) -> int:
    """Insert new rows and overwrite existing ones with the same key.

    Overwriting matters because some sources correct their last few days later.

    Args:
        df: Rows to write; the column names must match the table columns.
        table: Target table, one of TABLE_KEYS.

    Returns:
        Number of rows that were really new (not just overwritten).

    Raises:
        ValueError: If the table is unknown or a key column is missing.
    """
    with connect() as conn:
        before = _count(conn, table) if table in TABLE_KEYS else 0
        _upsert_rows(conn, df, table)
        return _count(conn, table) - before


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def replace_all(df: pd.DataFrame, table: str) -> int:
    """Replace all rows of a small table in one transaction (used for RONI).

    If writing fails, the old content stays, because the delete is rolled back.

    Args:
        df: The complete new content.
        table: Target table, one of TABLE_KEYS.

    Returns:
        Number of rows that are new compared with the old content (never negative).
    """
    if table not in TABLE_KEYS:
        raise ValueError(f"Unknown table: {table}")
    with connect() as conn:
        before = _count(conn, table)
        conn.execute(f"DELETE FROM {table}")
        _upsert_rows(conn, df, table)
        return max(_count(conn, table) - before, 0)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def log_update(source: str, status: str, rows_added: int = 0, message: str = "") -> None:
    """Record the result of one source in the update log (R2-S5).

    Args:
        source: Name of the source, e.g. "fred" or a series ID.
        status: "ok", "error" or "offline".
        rows_added: Number of new rows written.
        message: Short text shown on the Data page.
    """
    run_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect() as conn:
        conn.execute(
            "INSERT INTO update_log (source, run_at, rows_added, status, message) "
            "VALUES (?, ?, ?, ?, ?)",
            (source, run_at, rows_added, status, message),
        )


# ---------- Purchases (R4-S5) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def add_purchase(purchase_date: str, quantity_t: float, price_usd_t: float, note: str = "") -> int:
    """Save one purchase decision and return its new ID."""
    # Store the entry time in UTC; values go in as SQL parameters (no injection).
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO purchases (purchase_date, quantity_t, price_usd_t, note, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (purchase_date, quantity_t, price_usd_t, note, created),
        )
        return int(cur.lastrowid)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def delete_purchase(purchase_id: int) -> None:
    """Delete one purchase decision by its ID."""
    with connect() as conn:
        conn.execute("DELETE FROM purchases WHERE id = ?", (purchase_id,))


# ---------- Read ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def read(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Run a SELECT with "?" parameters and return the result as a DataFrame."""
    with connect() as conn:
        return pd.read_sql_query(sql, conn, params=params)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def max_date(table: str, series_id: str | None = None) -> str | None:
    """Latest date stored in a table (or for one series in series_values).

    Used by the update to load only missing days.

    Returns:
        ISO date text, or None if there is no data yet.
    """
    # Only known table names are allowed, because a table name cannot be a SQL parameter.
    date_col = "month" if table == "enso" else "date"
    if table not in TABLE_KEYS:
        raise ValueError(f"Unknown table: {table}")
    sql = f"SELECT MAX({date_col}) FROM {table}"
    # Optional filter on one series of a long table.
    params: tuple = ()
    if series_id is not None:
        sql += " WHERE series_id = ?"
        params = (series_id,)
    with connect() as conn:
        return conn.execute(sql, params).fetchone()[0]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_db.py + test_app.py
def last_update(status: str | None = "ok") -> str | None:
    """Time (UTC, ISO) of the latest update run, optionally only successful ones."""
    sql = "SELECT MAX(run_at) FROM update_log"
    params: tuple = ()
    if status is not None:
        sql += " WHERE status = ?"
        params = (status,)
    with connect() as conn:
        return conn.execute(sql, params).fetchone()[0]
