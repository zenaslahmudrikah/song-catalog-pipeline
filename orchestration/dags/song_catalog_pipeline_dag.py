"""
Airflow DAG: daily run of the song catalog pipeline.
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.email import EmailOperator

from src.main import run_pipeline
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

default_args = {
    "owner": "data-engineering",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=30),
    "email_on_failure": True,
    "email": ["zenaslah1@gmail.com"],
}

CATALOG_PATH = "/opt/airflow/data/song_catalog.csv"


def _extract_transform_load(**context):
    run_pipeline(CATALOG_PATH)


def _check_row_count_anomaly(**context):
    from src.load.loader import get_connection

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT valid_count FROM dq_run_log
                WHERE source = 'recordings' AND run_date = current_date
            """)
            today_row = cur.fetchone()
            today_count = today_row[0] if today_row else 0

            cur.execute("""
                SELECT AVG(valid_count) FROM dq_run_log
                WHERE source = 'recordings' AND run_date >= current_date - interval '7 days'
                  AND run_date < current_date
            """)
            avg_row = cur.fetchone()
            historical_avg = float(avg_row[0]) if avg_row and avg_row[0] else 0

        from src.quality.validators import row_count_anomaly
        if row_count_anomaly(today_count, historical_avg):
            raise ValueError(
                f"Row count anomaly: today={today_count}, 7-day avg={historical_avg:.1f}"
            )
    finally:
        conn.close()


with DAG(
    dag_id="song_catalog_pipeline",
    default_args=default_args,
    description="Extract Spotify/YouTube metadata, match to internal catalog, load to warehouse",
    schedule_interval="@daily",
    start_date=datetime(2026, 7, 1),
    catchup=False,
    tags=["song-catalog", "spotify", "youtube"],
) as dag:

    extract_transform_load = PythonOperator(
        task_id="extract_transform_load",
        python_callable=_extract_transform_load,
    )

    check_anomaly = PythonOperator(
        task_id="check_row_count_anomaly",
        python_callable=_check_row_count_anomaly,
    )

    alert_on_anomaly = EmailOperator(
        task_id="alert_on_anomaly",
        to=["zenaslah1@gmail.com"],
        subject="Song catalog pipeline: data quality anomaly detected",
        html_content="Row count dropped more than 30% vs the 7-day average. Check dq_run_log and unmatched_records.",
        trigger_rule="one_failed",
    )

    extract_transform_load >> check_anomaly >> alert_on_anomaly
