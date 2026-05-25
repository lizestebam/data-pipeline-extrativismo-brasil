from datetime import timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup
from airflow.utils.dates import days_ago


from bronze.anm_amb import ingest_anm_amb
from bronze.anm_cfem import ingest_anm_cfem
from bronze.anm_sigbm import ingest_anm_sigbm
from bronze.ibge_pevs import ingest_ibge_pevs
from bronze.sfb_cnfp import ingest_sfb_cnfp
from bronze.sfb_concessoes import ingest_sfb_concessions

default_args = {
    "owner": "extrativism_team",
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=30),
}

with DAG(
    dag_id="bronze_layer_ingestion",
    description="Pipeline de ingestão (Bronze) do Data Lake de Extrativismo",
    start_date=days_ago(1),
    schedule_interval=None,
    catchup=False,
    tags=["ingestion", "bronze", "minio"],
    default_args=default_args,
) as dag:

    # Grupo de Tarefas da Agência Nacional de Mineração
    with TaskGroup("ANM_Ingestion") as anm_group:
        amb = PythonOperator(
            task_id="ingest_amb", 
            python_callable=ingest_anm_amb
        )
        cfem = PythonOperator(
            task_id="ingest_cfem", 
            python_callable=ingest_anm_cfem
        )
        sigbm = PythonOperator(
            task_id="ingest_sigbm", 
            python_callable=ingest_anm_sigbm
        )

    # Grupo de Tarefas do IBGE
    with TaskGroup("IBGE_Ingestion") as ibge_group:
        pevs = PythonOperator(
            task_id="ingest_pevs", 
            python_callable=ingest_ibge_pevs
        )

    # Grupo de Tarefas do Serviço Florestal Brasileiro
    with TaskGroup("SFB_Ingestion") as sfb_group:
        cnfp = PythonOperator(
            task_id="ingest_cnfp", 
            python_callable=ingest_sfb_cnfp
        )
        concessions = PythonOperator(
            task_id="ingest_concessions", 
            python_callable=ingest_sfb_concessions
        )

    # Execução paralela dos grupos de órgãos
    [anm_group, ibge_group, sfb_group]