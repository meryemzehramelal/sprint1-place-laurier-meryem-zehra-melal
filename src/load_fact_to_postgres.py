"""
load_fact_to_postgres.py — Persist the cleaned order fact table to PostgreSQL (schema laurier).

Uses the connection helpers in src/data_access.py (which normalize postgresql:// -> +psycopg2
and strip channel_binding=require) and pandas to_sql(..., index=False, method="multi", chunksize=2000).

Usage:
    python src/load_fact_to_postgres.py              # replaces laurier.fact_orders
    python src/load_fact_to_postgres.py --append     # appends new rows without truncating
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from src.data_access import get_engine

ROOT = Path(__file__).resolve().parents[1]
FACT_PARQUET = ROOT / "data" / "processed" / "fact_orders.parquet"


def main(append: bool = False) -> None:
    if not FACT_PARQUET.exists():
        raise SystemExit(f"Run notebooks/eda_place_laurier.ipynb first to create {FACT_PARQUET}")
    df = pd.read_parquet(FACT_PARQUET)
    engine = get_engine()
    mode = "append" if append else "replace"
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS laurier"))
        df.to_sql(
            "fact_orders",
            conn,
            schema="laurier",
            if_exists=mode,
            index=False,
            method="multi",
            chunksize=2000,
        )
    with engine.connect() as conn:
        n = pd.read_sql(text("SELECT COUNT(*) AS n FROM laurier.fact_orders"), conn)["n"].iloc[0]
    print(f"laurier.fact_orders ({mode}): {n:,} rows verified")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--append", action="store_true", help="Append rows instead of replacing the table")
    main(append=ap.parse_args().append)

