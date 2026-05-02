# Adult Income ETL Pipeline

PostgreSQL -> Python ETL -> Apache Airflow -> Docker -> Streamlit

---

## Запуск (CMD — пошагово)

### Шаг 1: Сборка образов

    docker compose build

### Шаг 2: Запуск всех сервисов

    docker compose up -d

Проверить статус:

    docker compose ps

Все сервисы должны быть healthy / running.
airflow_init покажет Exited — это нормально, он должен завершиться.

### Шаг 3: Запустить ETL (загрузить данные)

    docker compose run --rm etl

### Шаг 4: Открыть дашборд

    start http://localhost:8501

### Шаг 5 (опционально): Запустить через Airflow

    start http://localhost:8080

Логин: admin  Пароль: admin

Запустить DAG вручную:

    docker compose exec airflow-scheduler airflow dags trigger adult_income_etl

---

## Полезные команды

Логи ETL:

    docker compose logs etl

Логи Streamlit в реальном времени:

    docker compose logs -f streamlit

Проверить строки в БД:

    docker compose exec postgres psql -U etl_user -d etl_db -c "SELECT COUNT(*) FROM raw_adult_income;"
    docker compose exec postgres psql -U etl_user -d etl_db -c "SELECT COUNT(*) FROM dwh_adult_income;"

Последние ETL-запуски:

    docker compose exec postgres psql -U etl_user -d etl_db -c "SELECT run_id, status, rows_extracted, rows_loaded, started_at FROM etl_run_log ORDER BY started_at DESC LIMIT 5;"

Пересобрать образ ETL после изменений:

    docker compose build etl

Перезапустить Streamlit:

    docker compose restart streamlit

Остановить всё (данные сохраняются):

    docker compose down

Полная очистка с удалением данных:

    docker compose down -v

---

## Структура

    etl_project/
    ├── docker-compose.yml
    ├── data/
    │   └── adult_income.csv       <- CSV с данными
    ├── docker/
    │   ├── Dockerfile.etl
    │   ├── Dockerfile.streamlit
    │   ├── requirements.etl.txt
    │   └── requirements.streamlit.txt
    ├── etl/
    │   ├── pipeline.py            <- оркестратор (extract -> transform -> load)
    │   ├── extract.py             <- чтение CSV
    │   ├── transform.py           <- очистка, обогащение
    │   ├── load.py                <- запись в PostgreSQL + агрегаты
    │   ├── db.py                  <- подключение
    │   └── config.py              <- настройки из env
    ├── dags/
    │   └── adult_income_etl_dag.py
    ├── streamlit/
    │   └── app.py                 <- дашборд
    └── sql/
        └── init_postgres.sql      <- схема БД

## Порты

    Streamlit  http://localhost:8501
    Airflow    http://localhost:8080
    PostgreSQL localhost:5433

## Схема данных

    raw_adult_income     <- CSV как есть
    dwh_adult_income     <- очищенные данные + derived columns
    agg_income_by_*      <- агрегаты для дашборда
    etl_run_log          <- история каждого запуска

## Streamlit — графики

    Health  : Funnel (raw→DWH) + Treemap (work intensity × income)
    Quality : Histogram (часы) + Sunburst (доход × пол) + Heatmap (образование × возраст)
    Business: Horizontal bar + Bubble chart + Area chart + Dual-axis bar+line + Radar
    Logs    : Bar (статусы) + Box-plot (длительность) + таблица + CSV-экспорт
