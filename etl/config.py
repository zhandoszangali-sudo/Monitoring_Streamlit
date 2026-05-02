"""
etl/config.py — Centralized configuration for the ETL pipeline.
All secrets are read from environment variables (injected by Docker Compose).
"""

import os

# ── PostgreSQL ─────────────────────────────────────────────────────────────
DB_HOST     = os.getenv("POSTGRES_HOST", "postgres")
DB_PORT     = int(os.getenv("POSTGRES_PORT", 5432))
DB_NAME     = os.getenv("POSTGRES_DB",   "etl_db")
DB_USER     = os.getenv("POSTGRES_USER", "etl_user")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "etl_pass")

DATABASE_URL = (
    f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# ── Source data ────────────────────────────────────────────────────────────
DATA_DIR      = os.getenv("DATA_DIR", "/app/data")
SOURCE_FILE   = os.path.join(DATA_DIR, "adult_income.csv")

# ── ETL behaviour ──────────────────────────────────────────────────────────
BATCH_SIZE    = int(os.getenv("BATCH_SIZE", 1000))   # rows per INSERT batch
LOG_LEVEL     = os.getenv("LOG_LEVEL", "INFO")

# ── Airflow connection id (used in DAG) ────────────────────────────────────
AIRFLOW_CONN_ID = "postgres_etl"
