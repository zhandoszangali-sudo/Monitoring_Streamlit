@echo off
REM ─── 07_clean.bat ───────────────────────────────────────────────
REM Полная очистка: удаляет контейнеры, volumes и образы проекта
echo.
echo ВНИМАНИЕ: Это удалит все данные в PostgreSQL!
set /p confirm="Вы уверены? (y/n): "
if /i "%confirm%" neq "y" (
    echo Отменено.
    pause
    exit /b
)

docker compose down -v --remove-orphans

echo.
echo 🧹 Всё очищено. Для нового старта: 01_setup.bat → 02_start.bat
pause
