"""
etl/extract.py — Extract step: read CSV → validate → return DataFrame.
"""

import logging
from pathlib import Path

import pandas as pd

from etl.config import SOURCE_FILE

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {
    "age", "workclass", "education", "occupation",
    "gender", "income", "age_group",
}


def extract(source: str = SOURCE_FILE) -> pd.DataFrame:
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {path}")

    logger.info("Reading source file: %s", path)
    df = pd.read_csv(path)

    # Normalize column names: strip spaces, lowercase, replace hyphens
    df.columns = [c.strip().lower().replace("-", "_") for c in df.columns]

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in source: {missing}")

    logger.info("Extracted %d rows, %d columns", len(df), len(df.columns))
    return df
