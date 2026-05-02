"""
extract.py
──────────
Stage 1: Load CSV → raw.adult_income in PostgreSQL.
Supports full reload or incremental (skips already-loaded rows by id).
"""
import os
import time
import logging
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [EXTRACT] %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)

# ── Connection config ─────────────────────────────────────────────
DB_CFG = {
    "host":     os.getenv("DWH_HOST", "localhost"),
    "port":     int(os.getenv("DWH_PORT", 5433)),
    "dbname":   os.getenv("DWH_DB", "dwh"),
    "user":     os.getenv("DWH_USER", "dwh_user"),
    "password": os.getenv("DWH_PASS", "dwh_pass"),
}

CSV_PATH = os.getenv("CSV_PATH", "/opt/airflow/data/adult_income.csv")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", 5000))


def get_connection():
    return psycopg2.connect(**DB_CFG)


def load_csv(path: str) -> pd.DataFrame:
    log.info(f"Reading CSV: {path}")
    df = pd.read_csv(path)
    # normalise column names
    df.columns = [c.strip().lower().replace("-", "_") for c in df.columns]
    log.info(f"Loaded {len(df):,} rows, columns: {list(df.columns)}")
    return df


def get_max_loaded_id(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COALESCE(MAX(id), 0) FROM raw.adult_income")
        return cur.fetchone()[0]


def insert_batch(conn, rows: list[tuple]) -> int:
    sql = """
        INSERT INTO raw.adult_income
            (age, workclass, fnlwgt, education, educational_num,
             marital_status, occupation, relationship, race, gender,
             capital_gain, capital_loss, hours_per_week,
             native_country, income, age_group)
        VALUES %s
        ON CONFLICT DO NOTHING
    """
    with conn.cursor() as cur:
        execute_values(cur, sql, rows, page_size=BATCH_SIZE)
    conn.commit()
    return len(rows)


def write_etl_log(conn, dag_id, run_id, stage, status,
                  rows_in, rows_out, duration, error=None):
    sql = """
        INSERT INTO raw.etl_log
            (dag_id, run_id, stage, status, rows_in, rows_out, duration_sec, error_msg)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    with conn.cursor() as cur:
        cur.execute(sql, (dag_id, run_id, stage, status,
                          rows_in, rows_out, duration, error))
    conn.commit()


def run_extract(dag_id="manual", run_id="manual", full_reload=False) -> int:
    t0 = time.time()
    conn = get_connection()
    rows_inserted = 0

    try:
        df = load_csv(CSV_PATH)
        rows_in = len(df)

        if not full_reload:
            max_id = get_max_loaded_id(conn)
            df = df.iloc[max_id:]        # CSV is ordered; rows after last loaded id
            log.info(f"Incremental mode: loading {len(df):,} new rows (offset {max_id})")
        else:
            log.info("Full reload mode")
            with conn.cursor() as cur:
                cur.execute("TRUNCATE raw.adult_income RESTART IDENTITY CASCADE")
            conn.commit()

        if df.empty:
            log.info("Nothing to load — dataset is up-to-date.")
            write_etl_log(conn, dag_id, run_id, "extract", "success",
                          rows_in, 0, round(time.time() - t0, 3))
            return 0

        # Build tuples
        cols = ["age", "workclass", "fnlwgt", "education", "educational_num",
                "marital_status", "occupation", "relationship", "race", "gender",
                "capital_gain", "capital_loss", "hours_per_week",
                "native_country", "income", "age_group"]
        rows = [tuple(r) for r in df[cols].itertuples(index=False)]

        for i in range(0, len(rows), BATCH_SIZE):
            chunk = rows[i: i + BATCH_SIZE]
            rows_inserted += insert_batch(conn, chunk)
            log.info(f"  Inserted batch {i // BATCH_SIZE + 1}: {rows_inserted:,} rows total")

        duration = round(time.time() - t0, 3)
        write_etl_log(conn, dag_id, run_id, "extract", "success",
                      rows_in, rows_inserted, duration)
        log.info(f"Extract complete: {rows_inserted:,} rows in {duration}s")
        return rows_inserted

    except Exception as exc:
        conn.rollback()
        duration = round(time.time() - t0, 3)
        write_etl_log(conn, dag_id, run_id, "extract", "failed",
                      0, 0, duration, str(exc))
        log.error(f"Extract failed: {exc}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    run_extract(full_reload=True)
