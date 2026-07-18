"""
Airflow DAG: orchestrates the full daily pipeline.

    extract (per symbol, parallel)
        -> put_to_stage
            -> copy_into_raw
                -> dbt_run
                    -> dbt_test

Runs daily after US market close. Each task has retries with backoff so a
transient API or network failure doesn't require manual intervention.
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

SYMBOLS = ["AAPL", "MSFT", "GOOGL", "AMZN"]

default_args = {
    "owner": "data-eng",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=30),
    "email_on_failure": False,
}

with DAG(
    dag_id="stock_pipeline",
    description="Extract daily stock prices -> Snowflake -> dbt transform -> test",
    default_args=default_args,
    schedule_interval="0 22 * * 1-5",  # 10pm UTC weekdays, after US market close
    start_date=datetime(2025, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["snowflake", "dbt", "stocks"],
) as dag:

    def _extract_symbol(symbol: str, **_):
        # Imported lazily so Airflow's DAG parser doesn't need the extractor's
        # dependencies installed just to render the DAG structure.
        from extractor.extract import extract_symbol
        extract_symbol(symbol, full_refresh=False)

    extract_tasks = []
    for symbol in SYMBOLS:
        task = PythonOperator(
            task_id=f"extract_{symbol.lower()}",
            python_callable=_extract_symbol,
            op_kwargs={"symbol": symbol},
        )
        extract_tasks.append(task)

    put_to_stage = BashOperator(
        task_id="put_to_stage",
        bash_command=(
            "snowsql -q \""
            "PUT file://./data/raw/*/*.jsonl @RAW.STOCK_DATA_STAGE/ "
            "AUTO_COMPRESS=TRUE OVERWRITE=FALSE\""
        ),
    )

    copy_into_raw = BashOperator(
        task_id="copy_into_raw",
        bash_command="snowsql -f snowflake_setup/03_copy_into.sql",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command="cd dbt_project && dbt run --profiles-dir .",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command="cd dbt_project && dbt test --profiles-dir .",
    )

    extract_tasks >> put_to_stage >> copy_into_raw >> dbt_run >> dbt_test
