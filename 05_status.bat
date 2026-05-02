@echo off
REM ─── 05_status.bat ──────────────────────────────────────────────
REM Показывает состояние контейнеров и счётчики строк в БД
echo.
echo ── Контейнеры ──────────────────────────────────────────────────
docker compose ps

echo.
echo ── Счётчики строк в DWH ────────────────────────────────────────
docker compose exec postgres-dwh psql -U dwh_user -d dwh -c ^
"SELECT 'raw.adult_income' tbl, COUNT(*) rows FROM raw.adult_income UNION ALL SELECT 'staging.adult_income_clean', COUNT(*) FROM staging.adult_income_clean UNION ALL SELECT 'mart.income_by_education', COUNT(*) FROM mart.income_by_education UNION ALL SELECT 'mart.income_by_occupation', COUNT(*) FROM mart.income_by_occupation UNION ALL SELECT 'mart.income_by_age_group', COUNT(*) FROM mart.income_by_age_group UNION ALL SELECT 'mart.income_by_gender', COUNT(*) FROM mart.income_by_gender ORDER BY 1;"

echo.
echo ── Последние записи ETL-лога ───────────────────────────────────
docker compose exec postgres-dwh psql -U dwh_user -d dwh -c ^
"SELECT stage, status, rows_in, rows_out, ROUND(duration_sec,2) dur, created_at FROM raw.etl_log ORDER BY created_at DESC LIMIT 8;"

echo.
pause
