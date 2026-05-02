"""
adult_income_etl_dag.py — Airflow DAG для adult income ETL.
Расписание: ежедневно в 06:00 UTC.
"""
from __future__ import annotations

import sys
import os
from datetime import timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago

# ETL модули доступны через PYTHONPATH=/app (задан в docker-compose)
sys.path.insert(0, "/app")

default_args = {
    "owner": "data-team",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=3),
}

with DAG(
    dag_id="adult_income_etl",
    description="ETL: CSV -> raw -> dwh -> aggregations",
    schedule_interval="0 6 * * *",
    start_date=days_ago(1),
    catchup=False,
    default_args=default_args,
    tags=["etl", "adult-income"],
) as dag:

    check_csv = BashOperator(
        task_id="check_csv_exists",
        bash_command="test -f /app/data/adult_income.csv && echo 'CSV OK' || (echo 'CSV NOT FOUND' && exit 1)",
    )

    def _run_pipeline(**context):
        from etl.pipeline import run_pipeline
        result = run_pipeline(
            run_id=context["run_id"],
            dag_id=context["dag"].dag_id,
            task_id="run_pipeline",
        )
        if result["status"] != "success":
            raise Exception(f"Pipeline failed: {result.get('error', 'unknown')}")
        return result

    run_etl = PythonOperator(
        task_id="run_pipeline",
        python_callable=_run_pipeline,
    )

    def _qa_check(**context):
        from etl.db import get_conn
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM dwh_adult_income")
                total = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM dwh_adult_income WHERE income IS NULL")
                nulls = cur.fetchone()[0]
        print(f"DWH rows: {total}, NULL income: {nulls}")
        if total == 0:
            raise Exception("DWH table is empty after ETL!")
        if nulls > 0:
            raise Exception(f"Found {nulls} NULL income values!")

    qa = PythonOperator(
        task_id="qa_check",
        python_callable=_qa_check,
    )

    check_csv >> run_etl >> qa
