# ─── ETL Project Makefile ─────────────────────────────────────────
.DEFAULT_GOAL := help

# Copy the source CSV into the data volume mount
DATA_DIR := ./data

help:
	@echo ""
	@echo "  make setup      — copy CSV into ./data, build images"
	@echo "  make up         — start all services"
	@echo "  make down       — stop all services"
	@echo "  make logs       — tail all container logs"
	@echo "  make ps         — show running services"
	@echo "  make trigger    — trigger the ETL DAG manually"
	@echo "  make full-load  — run extract.py with full_reload=True"
	@echo "  make monitor    — open Streamlit in browser"
	@echo "  make airflow    — open Airflow UI in browser"
	@echo "  make clean      — remove volumes and containers"
	@echo ""

setup:
	mkdir -p $(DATA_DIR)
	cp ../1774640762891_cleaned_adult_income.csv $(DATA_DIR)/adult_income.csv 2>/dev/null || \
	  cp adult_income.csv $(DATA_DIR)/adult_income.csv 2>/dev/null || \
	  echo "⚠️  Place adult_income.csv in $(DATA_DIR)/"
	docker compose build --no-cache streamlit
	@echo "✅ Setup complete"

up:
	docker compose up -d
	@echo "🚀 Services started"
	@echo "   Airflow   → http://localhost:8080  (admin / admin)"
	@echo "   Streamlit → http://localhost:8501"

down:
	docker compose down

logs:
	docker compose logs -f

ps:
	docker compose ps

trigger:
	docker compose exec airflow-scheduler \
	  airflow dags trigger adult_income_etl
	@echo "DAG triggered — check http://localhost:8080"

full-load:
	docker compose exec airflow-scheduler \
	  python3 /opt/airflow/scripts/extract.py
	@echo "Full reload complete"

monitor:
	open http://localhost:8501 || xdg-open http://localhost:8501

airflow:
	open http://localhost:8080 || xdg-open http://localhost:8080

clean:
	docker compose down -v --remove-orphans
	@echo "🧹 Volumes and containers removed"

.PHONY: help setup up down logs ps trigger full-load monitor airflow clean
