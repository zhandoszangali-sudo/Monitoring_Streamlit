"""
etl/transform.py — Transform step: clean, enrich, and shape the raw DataFrame.
"""

import logging
import pandas as pd

logger = logging.getLogger(__name__)


def _work_intensity(hours: int) -> str:
    if hours < 35:
        return "part-time"
    elif hours <= 45:
        return "full-time"
    else:
        return "overtime"


def transform(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("Transform started — input rows: %d", len(df))

    # Drop exact duplicates
    before = len(df)
    df = df.drop_duplicates()
    logger.info("Dropped %d duplicate rows", before - len(df))

    # Drop rows missing critical columns
    df = df.dropna(subset=["age", "income", "occupation", "education"])

    # Normalize string columns
    str_cols = [c for c in [
        "workclass", "education", "marital_status", "occupation",
        "relationship", "race", "gender", "native_country", "income", "age_group",
    ] if c in df.columns]
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()

    # Derived columns
    df["net_capital"]    = df["capital_gain"] - df["capital_loss"]
    df["work_intensity"] = df["hours_per_week"].apply(_work_intensity)
    df["income_binary"]  = (df["income"].str.strip() == ">50K").astype(int)

    # Cast numeric types
    for col in ["age", "educational_num", "capital_gain", "capital_loss",
                "net_capital", "hours_per_week"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    # Final column selection
    final_cols = [c for c in [
        "age", "workclass", "fnlwgt", "education", "educational_num",
        "marital_status", "occupation", "relationship", "race", "gender",
        "capital_gain", "capital_loss", "net_capital",
        "hours_per_week", "work_intensity",
        "native_country", "income", "income_binary", "age_group",
    ] if c in df.columns]

    df = df[final_cols].reset_index(drop=True)
    logger.info("Transform complete — output rows: %d", len(df))
    return df
