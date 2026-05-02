-- ============================================================
-- PostgreSQL bootstrap: создаём БД, пользователей, схему ETL
-- ============================================================

-- ── 1. Airflow database ───────────────────────────────────
CREATE USER airflow WITH PASSWORD 'airflow';
CREATE DATABASE airflow OWNER airflow;

-- ── 2. ETL database ───────────────────────────────────────
CREATE USER etl_user WITH PASSWORD 'etl_pass';
CREATE DATABASE etl_db OWNER etl_user;

-- ── 3. Подключаемся к etl_db и создаём схему ──────────────
\connect etl_db etl_user

-- Raw layer
CREATE TABLE IF NOT EXISTS raw_adult_income (
    id              SERIAL PRIMARY KEY,
    age             INTEGER,
    workclass       VARCHAR(100),
    fnlwgt          BIGINT,
    education       VARCHAR(100),
    educational_num INTEGER,
    marital_status  VARCHAR(100),
    occupation      VARCHAR(100),
    relationship    VARCHAR(100),
    race            VARCHAR(100),
    gender          VARCHAR(20),
    capital_gain    INTEGER,
    capital_loss    INTEGER,
    hours_per_week  INTEGER,
    native_country  VARCHAR(100),
    income          VARCHAR(20),
    age_group       VARCHAR(20),
    loaded_at       TIMESTAMP DEFAULT NOW()
);

-- DWH layer
CREATE TABLE IF NOT EXISTS dwh_adult_income (
    id              SERIAL PRIMARY KEY,
    age             INTEGER,
    workclass       VARCHAR(100),
    education       VARCHAR(100),
    educational_num INTEGER,
    marital_status  VARCHAR(100),
    occupation      VARCHAR(100),
    relationship    VARCHAR(100),
    race            VARCHAR(100),
    gender          VARCHAR(20),
    capital_gain    INTEGER,
    capital_loss    INTEGER,
    net_capital     INTEGER,
    hours_per_week  INTEGER,
    work_intensity  VARCHAR(20),
    native_country  VARCHAR(100),
    income          VARCHAR(20),
    income_binary   SMALLINT,
    age_group       VARCHAR(20),
    transformed_at  TIMESTAMP DEFAULT NOW()
);

-- ETL audit log
CREATE TABLE IF NOT EXISTS etl_run_log (
    id             SERIAL PRIMARY KEY,
    run_id         VARCHAR(100) UNIQUE NOT NULL,
    dag_id         VARCHAR(100),
    task_id        VARCHAR(100),
    status         VARCHAR(20),
    rows_extracted INTEGER DEFAULT 0,
    rows_loaded    INTEGER DEFAULT 0,
    rows_failed    INTEGER DEFAULT 0,
    started_at     TIMESTAMP DEFAULT NOW(),
    finished_at    TIMESTAMP,
    error_message  TEXT
);

-- Aggregation tables
CREATE TABLE IF NOT EXISTS agg_income_by_education (
    id              SERIAL PRIMARY KEY,
    education       VARCHAR(100),
    total_count     INTEGER,
    high_income_cnt INTEGER,
    high_income_pct NUMERIC(5,2),
    avg_hours       NUMERIC(5,2),
    computed_at     TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agg_income_by_age_group (
    id               SERIAL PRIMARY KEY,
    age_group        VARCHAR(20),
    total_count      INTEGER,
    high_income_cnt  INTEGER,
    high_income_pct  NUMERIC(5,2),
    avg_capital_gain NUMERIC(10,2),
    computed_at      TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_dwh_income     ON dwh_adult_income(income);
CREATE INDEX IF NOT EXISTS idx_dwh_age_group  ON dwh_adult_income(age_group);
CREATE INDEX IF NOT EXISTS idx_dwh_education  ON dwh_adult_income(education);
CREATE INDEX IF NOT EXISTS idx_dwh_occupation ON dwh_adult_income(occupation);
CREATE INDEX IF NOT EXISTS idx_etl_run_id     ON etl_run_log(run_id);
