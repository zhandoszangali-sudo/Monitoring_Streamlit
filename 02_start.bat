@echo off
REM ─── 02_start.bat ───────────────────────────────────────────────
REM Запускает весь стек: PostgreSQL, Airflow, Streamlit
echo.
echo Запуск сервисов...
docker compose up -d

echo.
echo Ожидание инициализации Airflow (~60 сек)...
timeout /t 60 /nobreak

echo.
echo ════════════════════════════════════════
echo   СТЕК ЗАПУЩЕН
echo ════════════════════════════════════════
echo   Airflow    http://localhost:8080
echo              логин: admin / пароль: admin
echo.
echo   Streamlit  http://localhost:8501
echo ════════════════════════════════════════
echo.
echo Для запуска ETL-пайплайна запустите: 03_trigger_etl.bat
pause
