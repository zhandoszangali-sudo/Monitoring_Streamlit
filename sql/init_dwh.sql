-- ============================================================
--  DWH schema: adult income dataset
-- ============================================================

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;

-- ── RAW layer ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS raw.adult_income (
    id               SERIAL PRIMARY KEY,
    age              INT,
    workclass        TEXT,
    fnlwgt           BIGINT,
    education        TEXT,
    educational_num  INT,
    marital_status   TEXT,
    occupation       TEXT,
    relationship     TEXT,
    race             TEXT,
    gender           TEXT,
    capital_gain     INT,
    capital_loss     INT,
    hours_per_week   INT,
    native_country   TEXT,
    income           TEXT,
    age_group        TEXT,
    loaded_at        TIMESTAMP DEFAULT NOW()
);

-- ── STAGING layer ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS staging.adult_income_clean (
    id               INT PRIMARY KEY,
    age              INT,
    workclass        TEXT,
    fnlwgt           BIGINT,
    education        TEXT,
    educational_num  INT,
    marital_status   TEXT,
    occupation       TEXT,
    relationship     TEXT,
    race             TEXT,
    gender           TEXT,
    capital_gain     INT,
    capital_loss     INT,
    hours_per_week   INT,
    native_country   TEXT,
    income           BOOLEAN,         -- TRUE = >50K
    age_group        TEXT,
    net_capital      INT,             -- capital_gain - capital_loss
    processed_at     TIMESTAMP DEFAULT NOW()
);

-- ── MART layer ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS mart.income_by_education (
    education       TEXT PRIMARY KEY,
    total           INT,
    high_income_cnt INT,
    high_income_pct NUMERIC(5,2),
    avg_hours       NUMERIC(6,2),
    refreshed_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mart.income_by_occupation (
    occupation      TEXT PRIMARY KEY,
    total           INT,
    high_income_cnt INT,
    high_income_pct NUMERIC(5,2),
    avg_age         NUMERIC(5,1),
    refreshed_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mart.income_by_age_group (
    age_group       TEXT PRIMARY KEY,
    total           INT,
    high_income_cnt INT,
    high_income_pct NUMERIC(5,2),
    avg_capital     NUMERIC(10,2),
    refreshed_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mart.income_by_gender (
    gender          TEXT PRIMARY KEY,
    total           INT,
    high_income_cnt INT,
    high_income_pct NUMERIC(5,2),
    avg_hours       NUMERIC(6,2),
    refreshed_at    TIMESTAMP DEFAULT NOW()
);

-- ── ETL log table ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS raw.etl_log (
    id           SERIAL PRIMARY KEY,
    dag_id       TEXT,
    run_id       TEXT,
    stage        TEXT,    -- extract | transform | load
    status       TEXT,    -- success | failed
    rows_in      INT,
    rows_out     INT,
    duration_sec NUMERIC(10,3),
    error_msg    TEXT,
    created_at   TIMESTAMP DEFAULT NOW()
);

-- ── Indexes ───────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_raw_income     ON raw.adult_income(income);
CREATE INDEX IF NOT EXISTS idx_raw_loaded_at  ON raw.adult_income(loaded_at);
CREATE INDEX IF NOT EXISTS idx_stg_income     ON staging.adult_income_clean(income);
CREATE INDEX IF NOT EXISTS idx_stg_education  ON staging.adult_income_clean(education);
CREATE INDEX IF NOT EXISTS idx_stg_occupation ON staging.adult_income_clean(occupation);
