-- ============================================
-- Adult Income ETL - Database Schema
-- ============================================

-- Raw source table (staging)
CREATE TABLE IF NOT EXISTS raw_adult_income (
    id              SERIAL PRIMARY KEY,
    age             INTEGER,
    workclass       VARCHAR(50),
    fnlwgt          BIGINT,
    education       VARCHAR(50),
    educational_num INTEGER,
    marital_status  VARCHAR(50),
    occupation      VARCHAR(50),
    relationship    VARCHAR(50),
    race            VARCHAR(50),
    gender          VARCHAR(10),
    capital_gain    INTEGER,
    capital_loss    INTEGER,
    hours_per_week  INTEGER,
    native_country  VARCHAR(50),
    income          VARCHAR(10),
    age_group       VARCHAR(20),
    loaded_at       TIMESTAMP DEFAULT NOW()
);

-- Transformed/cleaned table (DWH layer)
CREATE TABLE IF NOT EXISTS dwh_adult_income (
    id                  SERIAL PRIMARY KEY,
    age                 INTEGER,
    workclass           VARCHAR(50),
    education           VARCHAR(50),
    educational_num     INTEGER,
    marital_status      VARCHAR(50),
    occupation          VARCHAR(50),
    relationship        VARCHAR(50),
    race                VARCHAR(50),
    gender              VARCHAR(10),
    capital_gain        INTEGER,
    capital_loss        INTEGER,
    net_capital         INTEGER,         -- capital_gain - capital_loss
    hours_per_week      INTEGER,
    work_intensity      VARCHAR(20),     -- part-time / full-time / overtime
    native_country      VARCHAR(50),
    income              VARCHAR(10),
    income_binary       SMALLINT,        -- 1 if >50K, else 0
    age_group           VARCHAR(20),
    transformed_at      TIMESTAMP DEFAULT NOW()
);

-- ETL audit log table
CREATE TABLE IF NOT EXISTS etl_run_log (
    id              SERIAL PRIMARY KEY,
    run_id          VARCHAR(50) UNIQUE NOT NULL,
    dag_id          VARCHAR(100),
    task_id         VARCHAR(100),
    status          VARCHAR(20),        -- running / success / failed
    rows_extracted  INTEGER DEFAULT 0,
    rows_loaded     INTEGER DEFAULT 0,
    rows_failed     INTEGER DEFAULT 0,
    started_at      TIMESTAMP DEFAULT NOW(),
    finished_at     TIMESTAMP,
    error_message   TEXT
);

-- Aggregated metrics (for Streamlit dashboard)
CREATE TABLE IF NOT EXISTS agg_income_by_education (
    id              SERIAL PRIMARY KEY,
    education       VARCHAR(50),
    total_count     INTEGER,
    high_income_cnt INTEGER,
    high_income_pct NUMERIC(5,2),
    avg_hours       NUMERIC(5,2),
    computed_at     TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agg_income_by_age_group (
    id              SERIAL PRIMARY KEY,
    age_group       VARCHAR(20),
    total_count     INTEGER,
    high_income_cnt INTEGER,
    high_income_pct NUMERIC(5,2),
    avg_capital_gain NUMERIC(10,2),
    computed_at     TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_dwh_income    ON dwh_adult_income(income);
CREATE INDEX IF NOT EXISTS idx_dwh_age_group ON dwh_adult_income(age_group);
CREATE INDEX IF NOT EXISTS idx_dwh_education ON dwh_adult_income(education);
CREATE INDEX IF NOT EXISTS idx_etl_run_id    ON etl_run_log(run_id);
