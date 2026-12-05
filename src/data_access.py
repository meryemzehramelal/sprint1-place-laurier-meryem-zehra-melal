"""
data_access.py — One function to get the seven Place Laurier tables,
either from Neon PostgreSQL (if DATABASE_URL is set and reachable) or from the
local CSV files in data/raw/. Both return identical pandas DataFrames.

    from src.data_access import load_tables
    t = load_tables()            # auto: Postgres if possible, else CSV
    t = load_tables("csv")       # force CSV
    t = load_tables("postgres")  # force Postgres (raises if unavailable)
    t["orders"].head()

Nothing is cleaned here: the raw tables carry the traps you must find.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TABLES = ["customers", "sellers", "products", "orders", "order_items", "payments", "reviews"]

DATE_COLS = {
    "customers": ["signup_date"],
    "sellers": ["seller_since"],
    "orders": ["order_purchase_ts", "order_approved_ts", "shipped_ts", "delivered_ts", "estimated_delivery_date"],
    "reviews": ["review_ts"],
}


def _load_env() -> None:
    """Read a .env file at the project root if python-dotenv is not installed."""
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def normalise_url(url: str) -> str:
    """Make a Neon connection string usable by SQLAlchemy.

    - postgres:// or postgresql:// -> postgresql+psycopg2:// (or +psycopg if only psycopg 3 is installed);
      without an explicit driver SQLAlchemy looks for psycopg2 and fails if it is missing.
    - drops channel_binding=require (not supported by every driver) and keeps sslmode=require.
    """
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    try:
        import psycopg2  # noqa: F401
        driver = "postgresql+psycopg2"
    except ImportError:
        driver = "postgresql+psycopg"
    parts = urlsplit(url)
    scheme = parts.scheme if "+" in parts.scheme else driver
    query = [(k, v) for k, v in parse_qsl(parts.query) if k != "channel_binding"]
    if not any(k == "sslmode" for k, _ in query):
        query.append(("sslmode", "require"))
    return urlunsplit((scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def get_engine(url: str | None = None):
    """SQLAlchemy engine for Neon (DATABASE_URL from .env unless given)."""
    from sqlalchemy import create_engine
    _load_env()
    url = url or os.environ["DATABASE_URL"]
    return create_engine(normalise_url(url), pool_pre_ping=True)


def _from_csv() -> dict[str, pd.DataFrame]:
    out = {}
    for t in TABLES:
        out[t] = pd.read_csv(RAW / f"{t}.csv", parse_dates=DATE_COLS.get(t))
    return out


def _from_postgres(url: str) -> dict[str, pd.DataFrame]:
    from sqlalchemy import text
    engine = get_engine(url)
    out = {}
    with engine.connect() as conn:   # the connection is closed automatically at the end of the block
        for t in TABLES:
            out[t] = pd.read_sql(text(f"SELECT * FROM laurier_raw.{t}"), conn, parse_dates=DATE_COLS.get(t))
    return out


def load_tables(source: str = "auto") -> dict[str, pd.DataFrame]:
    _load_env()
    url = os.environ.get("DATABASE_URL")
    if source == "csv":
        return _from_csv()
    if source == "postgres":
        if not url:
            raise RuntimeError("DATABASE_URL is not set")
        return _from_postgres(url)
    # auto
    if url:
        try:
            tables = _from_postgres(url)
            print("source: Neon PostgreSQL (laurier_raw)")
            return tables
        except Exception as exc:  # noqa: BLE001
            print(f"Postgres unavailable ({type(exc).__name__}); falling back to CSV")
    tables = _from_csv()
    print("source: local CSV files (data/raw)")
    return tables


def sql(query: str) -> pd.DataFrame:
    """Run a SQL query on Neon (requires DATABASE_URL). Handy for the SQL-first part of the EDA."""
    from sqlalchemy import text
    with get_engine().connect() as conn:
        return pd.read_sql(text(query), conn)


if __name__ == "__main__":
    t = load_tables()
    for k, v in t.items():
        print(f"{k:12s} {v.shape}")
