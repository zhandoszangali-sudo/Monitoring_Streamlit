"""
etl/pipeline.py — Orchestrates Extract → Transform → Load as a single callable.
Can be invoked standalone (python -m etl.pipeline) or from Airflow tasks.
"""

import logging
import sys
import uuid
from datetime import datetime

from etl.config import LOG_LEVEL, SOURCE_FILE
from etl.extract import extract
from etl.transform import transform
from etl.load import compute_aggregations, load_dwh, load_raw, log_run
from etl.db import get_engine

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("etl.pipeline")


def run_pipeline(
    run_id: str | None = None,
    dag_id: str = "manual",
    task_id: str = "pipeline",
    source: str = SOURCE_FILE,
) -> dict:
    """
    Execute the full ETL pipeline.

    Returns
    -------
    dict with keys: run_id, rows_extracted, rows_loaded, status, duration_s
    """
    run_id = run_id or str(uuid.uuid4())[:8]
    started = datetime.utcnow()
    engine = get_engine()

    logger.info("=" * 60)
    logger.info("ETL pipeline started | run_id=%s", run_id)

    try:
        # ── EXTRACT ──────────────────────────────────────────────
        logger.info("[1/4] EXTRACT")
        raw_df = extract(source)
        rows_extracted = len(raw_df)

        # ── LOAD RAW staging ─────────────────────────────────────
        logger.info("[2/4] LOAD RAW STAGING")
        load_raw(raw_df)

        # ── TRANSFORM ────────────────────────────────────────────
        logger.info("[3/4] TRANSFORM")
        clean_df = transform(raw_df)

        # ── LOAD DWH + AGGREGATE ─────────────────────────────────
        logger.info("[4/4] LOAD DWH + AGGREGATE")
        rows_loaded = load_dwh(clean_df)
        compute_aggregations(engine)

        duration = (datetime.utcnow() - started).total_seconds()
        log_run(run_id, dag_id, task_id, "success",
                rows_extracted, rows_loaded, 0)

        logger.info("Pipeline SUCCEEDED in %.1f s | loaded %d rows", duration, rows_loaded)
        return {
            "run_id": run_id,
            "rows_extracted": rows_extracted,
            "rows_loaded": rows_loaded,
            "status": "success",
            "duration_s": duration,
        }

    except Exception as exc:
        duration = (datetime.utcnow() - started).total_seconds()
        logger.exception("Pipeline FAILED: %s", exc)
        log_run(run_id, dag_id, task_id, "failed", 0, 0, 0, str(exc))
        return {
            "run_id": run_id,
            "rows_extracted": 0,
            "rows_loaded": 0,
            "status": "failed",
            "duration_s": duration,
            "error": str(exc),
        }


if __name__ == "__main__":
    result = run_pipeline()
    sys.exit(0 if result["status"] == "success" else 1)
