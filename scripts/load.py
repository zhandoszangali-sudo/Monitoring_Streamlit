"""
load.py
───────
Stage 3: staging.adult_income_clean → mart.*
Builds analytical aggregation tables.
"""
import os
import time
import logging
import psycopg2

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [LOAD] %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)

DB_CFG = {
    "host":     os.getenv("DWH_HOST", "localhost"),
    "port":     int(os.getenv("DWH_PORT", 5433)),
    "dbname":   os.getenv("DWH_DB", "dwh"),
    "user":     os.getenv("DWH_USER", "dwh_user"),
    "password": os.getenv("DWH_PASS", "dwh_pass"),
}

MART_QUERIES = {
    "mart.income_by_education": """
        INSERT INTO mart.income_by_education
            (education, total, high_income_cnt, high_income_pct, avg_hours, refreshed_at)
        SELECT
            education,
            COUNT(*)                                         AS total,
            SUM(income::int)                                 AS high_income_cnt,
            ROUND(AVG(income::int) * 100, 2)                 AS high_income_pct,
            ROUND(AVG(hours_per_week), 2)                    AS avg_hours,
            NOW()
        FROM staging.adult_income_clean
        GROUP BY education
        ON CONFLICT (education) DO UPDATE SET
            total           = EXCLUDED.total,
            high_income_cnt = EXCLUDED.high_income_cnt,
            high_income_pct = EXCLUDED.high_income_pct,
            avg_hours       = EXCLUDED.avg_hours,
            refreshed_at    = NOW()
    """,

    "mart.income_by_occupation": """
        INSERT INTO mart.income_by_occupation
            (occupation, total, high_income_cnt, high_income_pct, avg_age, refreshed_at)
        SELECT
            occupation,
            COUNT(*)                                         AS total,
            SUM(income::int)                                 AS high_income_cnt,
            ROUND(AVG(income::int) * 100, 2)                 AS high_income_pct,
            ROUND(AVG(age), 1)                               AS avg_age,
            NOW()
        FROM staging.adult_income_clean
        GROUP BY occupation
        ON CONFLICT (occupation) DO UPDATE SET
            total           = EXCLUDED.total,
            high_income_cnt = EXCLUDED.high_income_cnt,
            high_income_pct = EXCLUDED.high_income_pct,
            avg_age         = EXCLUDED.avg_age,
            refreshed_at    = NOW()
    """,

    "mart.income_by_age_group": """
        INSERT INTO mart.income_by_age_group
            (age_group, total, high_income_cnt, high_income_pct, avg_capital, refreshed_at)
        SELECT
            age_group,
            COUNT(*)                                         AS total,
            SUM(income::int)                                 AS high_income_cnt,
            ROUND(AVG(income::int) * 100, 2)                 AS high_income_pct,
            ROUND(AVG(net_capital), 2)                       AS avg_capital,
            NOW()
        FROM staging.adult_income_clean
        GROUP BY age_group
        ON CONFLICT (age_group) DO UPDATE SET
            total           = EXCLUDED.total,
            high_income_cnt = EXCLUDED.high_income_cnt,
            high_income_pct = EXCLUDED.high_income_pct,
            avg_capital     = EXCLUDED.avg_capital,
            refreshed_at    = NOW()
    """,

    "mart.income_by_gender": """
        INSERT INTO mart.income_by_gender
            (gender, total, high_income_cnt, high_income_pct, avg_hours, refreshed_at)
        SELECT
            gender,
            COUNT(*)                                         AS total,
            SUM(income::int)                                 AS high_income_cnt,
            ROUND(AVG(income::int) * 100, 2)                 AS high_income_pct,
            ROUND(AVG(hours_per_week), 2)                    AS avg_hours,
            NOW()
        FROM staging.adult_income_clean
        GROUP BY gender
        ON CONFLICT (gender) DO UPDATE SET
            total           = EXCLUDED.total,
            high_income_cnt = EXCLUDED.high_income_cnt,
            high_income_pct = EXCLUDED.high_income_pct,
            avg_hours       = EXCLUDED.avg_hours,
            refreshed_at    = NOW()
    """,
}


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


def get_staging_count(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM staging.adult_income_clean")
        return cur.fetchone()[0]


def run_load(dag_id="manual", run_id="manual") -> int:
    t0 = time.time()
    conn = psycopg2.connect(**DB_CFG)
    total_rows = 0

    try:
        rows_in = get_staging_count(conn)
        log.info(f"Staging rows: {rows_in:,}")

        for mart_table, sql in MART_QUERIES.items():
            with conn.cursor() as cur:
                cur.execute(sql)
                cnt = cur.rowcount
            conn.commit()
            log.info(f"  {mart_table}: {cnt} rows upserted")
            total_rows += cnt

        duration = round(time.time() - t0, 3)
        write_etl_log(conn, dag_id, run_id, "load", "success",
                      rows_in, total_rows, duration)
        log.info(f"Load complete: {total_rows} mart rows in {duration}s")
        return total_rows

    except Exception as exc:
        conn.rollback()
        duration = round(time.time() - t0, 3)
        write_etl_log(conn, dag_id, run_id, "load", "failed",
                      0, 0, duration, str(exc))
        log.error(f"Load failed: {exc}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    run_load()
