"""
transform.py
────────────
Stage 2: raw.adult_income → staging.adult_income_clean
Applies business rules, type casting, derived columns.
"""
import os
import time
import logging
import psycopg2
from psycopg2.extras import execute_values

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [TRANSFORM] %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)

DB_CFG = {
    "host":     os.getenv("DWH_HOST", "localhost"),
    "port":     int(os.getenv("DWH_PORT", 5433)),
    "dbname":   os.getenv("DWH_DB", "dwh"),
    "user":     os.getenv("DWH_USER", "dwh_user"),
    "password": os.getenv("DWH_PASS", "dwh_pass"),
}

TRANSFORM_SQL = """
INSERT INTO staging.adult_income_clean
    (id, age, workclass, fnlwgt, education, educational_num,
     marital_status, occupation, relationship, race, gender,
     capital_gain, capital_loss, hours_per_week,
     native_country, income, age_group, net_capital)

SELECT
    r.id,
    r.age,
    INITCAP(TRIM(r.workclass))                          AS workclass,
    r.fnlwgt,
    INITCAP(TRIM(r.education))                          AS education,
    r.educational_num,
    INITCAP(TRIM(r.marital_status))                     AS marital_status,
    INITCAP(TRIM(r.occupation))                         AS occupation,
    INITCAP(TRIM(r.relationship))                       AS relationship,
    INITCAP(TRIM(r.race))                               AS race,
    INITCAP(TRIM(r.gender))                             AS gender,
    r.capital_gain,
    r.capital_loss,
    r.hours_per_week,
    INITCAP(TRIM(r.native_country))                     AS native_country,
    (TRIM(r.income) = '>50K')                           AS income,
    r.age_group,
    (r.capital_gain - r.capital_loss)                   AS net_capital

FROM raw.adult_income r
WHERE
    -- quality gates
    r.age BETWEEN 17 AND 90
    AND r.hours_per_week BETWEEN 1 AND 99
    AND r.educational_num BETWEEN 1 AND 16
    AND r.workclass IS NOT NULL
    AND r.occupation IS NOT NULL
    AND TRIM(r.income) IN ('<=50K', '>50K')
    -- only unprocessed rows
    AND r.id NOT IN (SELECT id FROM staging.adult_income_clean)

ON CONFLICT (id) DO UPDATE SET
    income          = EXCLUDED.income,
    net_capital     = EXCLUDED.net_capital,
    processed_at    = NOW()

RETURNING id
"""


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


def get_raw_count(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM raw.adult_income")
        return cur.fetchone()[0]


def run_transform(dag_id="manual", run_id="manual") -> int:
    t0 = time.time()
    conn = psycopg2.connect(**DB_CFG)

    try:
        rows_in = get_raw_count(conn)
        log.info(f"Raw rows available: {rows_in:,}")

        with conn.cursor() as cur:
            cur.execute(TRANSFORM_SQL)
            rows_out = cur.rowcount
        conn.commit()

        duration = round(time.time() - t0, 3)
        write_etl_log(conn, dag_id, run_id, "transform", "success",
                      rows_in, rows_out, duration)
        log.info(f"Transform complete: {rows_out:,} rows → staging in {duration}s")
        return rows_out

    except Exception as exc:
        conn.rollback()
        duration = round(time.time() - t0, 3)
        write_etl_log(conn, dag_id, run_id, "transform", "failed",
                      0, 0, duration, str(exc))
        log.error(f"Transform failed: {exc}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    run_transform()
