from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator

# ====== Chemins Docker ======
PROJECT_DIR = "/opt/airflow"
PYTHON      = "/usr/bin/python3"
SCRAPERS    = f"{PROJECT_DIR}/scrapers"
DBT_DIR     = f"{PROJECT_DIR}/dbt_project"

# ====== Arguments par défaut ======
default_args = {
    "owner": "hafsa",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

# ====== Définition du DAG ======
with DAG(
    dag_id="job_intelligent_pipeline",
    description="Pipeline séquentiel : Rekrute → Dreamjob → Indeed → LinkedIn → dbt",
    default_args=default_args,
    start_date=datetime(2026, 4, 26),
    schedule=None,
    catchup=False,
    max_active_tasks=1,
    tags=["job-intelligent", "scraping", "dbt"],
) as dag:

    start = EmptyOperator(task_id="start")
    end   = EmptyOperator(task_id="end")

    scrape_rekrute = BashOperator(
        task_id="scrape_rekrute",
        bash_command=f"cd {SCRAPERS} && {PYTHON} rekrute_scraper.py",
        execution_timeout=timedelta(minutes=30),
    )

    scrape_dreamjob = BashOperator(
        task_id="scrape_dreamjob",
        bash_command=f"cd {SCRAPERS} && {PYTHON} dreamjob_scraper.py",
        execution_timeout=timedelta(minutes=30),
    )

    scrape_indeed = BashOperator(
        task_id="scrape_indeed",
        bash_command=f"cd {SCRAPERS} && {PYTHON} indeed_scraper.py",
        execution_timeout=timedelta(minutes=30),
    )

    scrape_linkedin = BashOperator(
        task_id="scrape_linkedin",
        bash_command=f"cd {SCRAPERS} && {PYTHON} linkedin_scraper.py",
        execution_timeout=timedelta(minutes=30),
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && /home/airflow/.local/bin/dbt run --profiles-dir {SCRAPERS} --profile job_intelligent",
        execution_timeout=timedelta(minutes=20),
    )

    # Séquentiel : un après l'autre
    start >> scrape_rekrute >> scrape_dreamjob >> scrape_indeed >> scrape_linkedin >> dbt_run >> end