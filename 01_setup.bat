@echo off
REM ─── 01_setup.bat ───────────────────────────────────────────────
REM Подготовка: создаёт папку data, копирует CSV, собирает Streamlit
echo.
echo [1/3] Создаю папку data...
if not exist data mkdir data

echo [2/3] Ищу CSV...
if exist "..\1774640762891_cleaned_adult_income.csv" (
    copy /Y "..\1774640762891_cleaned_adult_income.csv" "data\adult_income.csv"
    echo     Скопирован из родительской папки.
) else if exist "adult_income.csv" (
    copy /Y "adult_income.csv" "data\adult_income.csv"
    echo     Скопирован из текущей папки.
) else (
    echo.
    echo     ВНИМАНИЕ: adult_income.csv не найден.
    echo     Положите файл в папку data\ вручную перед запуском.
)

echo [3/3] Сборка Docker-образа Streamlit...
docker compose build --no-cache streamlit

echo.
echo ✅  Setup завершён. Запустите: 02_start.bat
pause
