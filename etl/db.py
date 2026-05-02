"""
etl/db.py — Database connection helpers using psycopg2 + SQLAlchemy.
"""

import logging
from contextlib import contextmanager
from typing import Generator

import psycopg2
import psycopg2.extras
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from etl.config import DATABASE_URL, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

logger = logging.getLogger(__name__)


# ── SQLAlchemy engine (for pandas to_sql / bulk reads) ────────────────────
def get_engine() -> Engine:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    logger.debug("SQLAlchemy engine created: %s", DATABASE_URL)
    return engine


# ── Raw psycopg2 connection (for fast COPY / execute_values) ──────────────
@contextmanager
def get_conn() -> Generator[psycopg2.extensions.connection, None, None]:
    conn = psycopg2.connect(
        host=DB_HOST, port=DB_PORT,
        dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD,
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def execute_sql_file(path: str) -> None:
    """Run an entire .sql file (e.g. schema init)."""
    with open(path, "r") as fh:
        sql = fh.read()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
    logger.info("Executed SQL file: %s", path)


def bulk_insert(conn, table: str, cols: list[str], rows: list[tuple]) -> int:
    """
    Fast batch INSERT using psycopg2.extras.execute_values.
    Returns number of rows inserted.
    """
    if not rows:
        return 0
    col_str = ", ".join(cols)
    sql = f"INSERT INTO {table} ({col_str}) VALUES %s"
    with conn.cursor() as cur:
        psycopg2.extras.execute_values(cur, sql, rows, page_size=1000)
    return len(rows)


def truncate_table(conn, table: str) -> None:
    with conn.cursor() as cur:
        cur.execute(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE")
    logger.info("Truncated table: %s", table)
