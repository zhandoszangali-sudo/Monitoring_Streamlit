@echo off
REM ─── 03_trigger_etl.bat ─────────────────────────────────────────
REM Триггерит DAG adult_income_etl через Airflow CLI внутри контейнера
echo.
echo Запуск DAG adult_income_etl...
docker compose exec airflow-scheduler airflow dags trigger adult_income_etl

echo.
echo DAG запущен. Следите за прогрессом:
echo   Airflow UI → http://localhost:8080
echo   Streamlit  → http://localhost:8501
echo.
pause
