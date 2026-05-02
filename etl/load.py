"""
etl/load.py — Load step: write transformed data to PostgreSQL, then aggregate.
"""

import logging
from datetime import datetime

import pandas as pd
from sqlalchemy import text

from etl.config import BATCH_SIZE
from etl.db import bulk_insert, get_conn, get_engine, truncate_table

logger = logging.getLogger(__name__)


def load_raw(df: pd.DataFrame) -> int:
    """Append raw rows to raw_adult_income staging table."""
    # fnlwgt может отсутствовать после transform — добавляем заглушку
    raw_cols = [
        "age", "workclass", "fnlwgt", "education", "educational_num",
        "marital_status", "occupation", "relationship", "race", "gender",
        "capital_gain", "capital_loss", "hours_per_week",
        "native_country", "income", "age_group",
    ]
    available = [c for c in raw_cols if c in df.columns]
    rows = [tuple(r) for r in df[available].itertuples(index=False, name=None)]

    with get_conn() as conn:
        n = bulk_insert(conn, "raw_adult_income", available, rows)
    logger.info("Loaded %d rows into raw_adult_income", n)
    return n


def load_dwh(df: pd.DataFrame) -> int:
    """Truncate & reload dwh_adult_income from transformed DataFrame."""
    cols = [
        "age", "workclass", "education", "educational_num",
        "marital_status", "occupation", "relationship", "race", "gender",
        "capital_gain", "capital_loss", "net_capital",
        "hours_per_week", "work_intensity",
        "native_country", "income", "income_binary", "age_group",
    ]
    rows = [tuple(r) for r in df[cols].itertuples(index=False, name=None)]

    total = 0
    with get_conn() as conn:
        truncate_table(conn, "dwh_adult_income")
        for start in range(0, len(rows), BATCH_SIZE):
            chunk = rows[start: start + BATCH_SIZE]
            total += bulk_insert(conn, "dwh_adult_income", cols, chunk)

    logger.info("Loaded %d rows into dwh_adult_income", total)
    return total


def compute_aggregations(engine) -> None:
    """Recompute summary aggregation tables for the Streamlit dashboard."""
    with engine.connect() as conn:
        # Education breakdown
        conn.execute(text("TRUNCATE TABLE agg_income_by_education RESTART IDENTITY"))
        conn.execute(text("""
            INSERT INTO agg_income_by_education
                (education, total_count, high_income_cnt, high_income_pct, avg_hours)
            SELECT
                education,
                COUNT(*)                                        AS total_count,
                SUM(income_binary)                              AS high_income_cnt,
                ROUND(100.0 * SUM(income_binary) / COUNT(*), 2) AS high_income_pct,
                ROUND(AVG(hours_per_week), 2)                   AS avg_hours
            FROM dwh_adult_income
            GROUP BY education
            ORDER BY high_income_pct DESC
        """))

        # Age-group breakdown
        conn.execute(text("TRUNCATE TABLE agg_income_by_age_group RESTART IDENTITY"))
        conn.execute(text("""
            INSERT INTO agg_income_by_age_group
                (age_group, total_count, high_income_cnt, high_income_pct, avg_capital_gain)
            SELECT
                age_group,
                COUNT(*)                                        AS total_count,
                SUM(income_binary)                              AS high_income_cnt,
                ROUND(100.0 * SUM(income_binary) / COUNT(*), 2) AS high_income_pct,
                ROUND(AVG(capital_gain), 2)                     AS avg_capital_gain
            FROM dwh_adult_income
            GROUP BY age_group
            ORDER BY age_group
        """))
        conn.commit()

    logger.info("Aggregation tables refreshed")


def log_run(
    run_id: str,
    dag_id: str,
    task_id: str,
    status: str,
    rows_extracted: int = 0,
    rows_loaded: int = 0,
    rows_failed: int = 0,
    error_message: str = None,
) -> None:
    sql = """
        INSERT INTO etl_run_log
            (run_id, dag_id, task_id, status, rows_extracted, rows_loaded,
             rows_failed, finished_at, error_message)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (run_id) DO UPDATE SET
            status        = EXCLUDED.status,
            rows_loaded   = EXCLUDED.rows_loaded,
            rows_failed   = EXCLUDED.rows_failed,
            finished_at   = EXCLUDED.finished_at,
            error_message = EXCLUDED.error_message
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (
                run_id, dag_id, task_id, status,
                rows_extracted, rows_loaded, rows_failed,
                datetime.utcnow(), error_message,
            ))
    logger.info("ETL run log updated: run_id=%s status=%s", run_id, status)
