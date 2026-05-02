@echo off
REM ─── 04_full_reload.bat ─────────────────────────────────────────
REM Полная перезагрузка: truncate raw + загрузить весь CSV заново
echo.
echo Запуск полной перезагрузки данных (FULL RELOAD)...
echo Это удалит raw-данные и загрузит CSV с нуля.
echo.
set /p confirm="Продолжить? (y/n): "
if /i "%confirm%" neq "y" (
    echo Отменено.
    pause
    exit /b
)

docker compose exec airflow-scheduler ^
    python3 -c "import sys; sys.path.insert(0,'/opt/airflow/scripts'); from extract import run_extract; run_extract(full_reload=True)"

echo.
echo Полная загрузка завершена.
echo Запустите трансформацию и марты: 03_trigger_etl.bat
pause
