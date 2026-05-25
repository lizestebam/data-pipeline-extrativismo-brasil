from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup
from airflow.utils.dates import days_ago
from datetime import timedelta
import pandas as pd
from io import BytesIO

# Importação do módulo centralizado
from utils.s3_storage import read_s3_parquet, write_s3_parquet, _get_s3_client, BUCKET

# Import das funções de transformação (Business Logic)
from silver.agua_mineral_producao import bronze_to_silver_agua_mineral_producao
from silver.barragens import bronze_to_silver_barragens
from silver.cfem_arrecadacao import bronze_to_silver_cfem
from silver.concessoes_volume_emprego import bronze_to_silver_concessoes_volume_emprego
from silver.areas_concessao import bronze_to_silver_areas_concessao
from silver.pevs import bronze_to_silver_pevs
from silver.producao_benificiada import bronze_to_silver_producao_beneficiada
from silver.producao_bruta import bronze_to_silver_producao_bruta
from silver.cnfp import bronze_to_silver_cnfp

# Configurações Constantes
PIPELINE_NAME = "silver_layer"

# ---------------------------------------------------
# FUNÇÕES AUXILIARES ADAPTADAS
# ---------------------------------------------------
def read_bronze_csvs(prefix, recursive=False):
    """
    Lê CSVs da camada Bronze. 
    """
    s3 = _get_s3_client()
    files = []
    
    if recursive:
        paginator = s3.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=BUCKET, Prefix=prefix):
            for obj in page.get("Contents", []):
                if obj["Key"].endswith(".csv"):
                    body = s3.get_object(Bucket=BUCKET, Key=obj["Key"])["Body"].read()
                    if body.strip(): files.append(BytesIO(body))
    else:
        objects = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix)
        for obj in objects.get("Contents", []):
            if obj["Key"].endswith(".csv"):
                body = s3.get_object(Bucket=BUCKET, Key=obj["Key"])["Body"].read()
                if body.strip(): files.append(BytesIO(body))
    return files

def run_silver(callable_func, input_path, output_path, task_id, recursive=False):
    """
    Orquestra a execução da transformação utilizando o s3_storage para escrita.
    """
    # 1. Busca os arquivos na Bronze
    data_files = read_bronze_csvs(input_path, recursive=recursive)
    
    if not data_files:
        return f"Nenhum arquivo encontrado em {input_path}"

    # 2. Transforma (Lógica de Negócio)
    df = callable_func(data_files)

    # 3. Escreve na Silver usando o módulo centralizado
    # O write_s3_parquet já cuida de: Monitoramento, Lineage, Log local e Check de existência
    write_s3_parquet(
        df=df,
        output_path=output_path,
        layer="silver",
        pipeline=PIPELINE_NAME,
        task_id=task_id
    )

# ---------------------------------------------------
# CONFIGURAÇÃO DOS DATASETS
# ---------------------------------------------------
DATASETS = {
    "ANM": {
        "agua_mineral_producao": {"callable": bronze_to_silver_agua_mineral_producao, "input": "bronze/anm/amb/agua_mineral_producao/", "output": "silver/anm/amb/agua_mineral_producao/agua_mineral_producao.parquet"},
        "cfem": {"callable": bronze_to_silver_cfem, "input": "bronze/anm/cfem/", "output": "silver/anm/cfem/cfem_arrecadacao/cfem_arrecadacao.parquet", "recursive": True},
        "producao_beneficiada": {"callable": bronze_to_silver_producao_beneficiada, "input": "bronze/anm/amb/producao_beneficiada/", "output": "silver/anm/amb/producao_beneficiada/producao_beneficiada.parquet"},
        "producao_bruta": {"callable": bronze_to_silver_producao_bruta, "input": "bronze/anm/amb/producao_bruta/", "output": "silver/anm/amb/producao_bruta/producao_bruta.parquet"},
        "barragens": {"callable": bronze_to_silver_barragens, "input": "bronze/anm/sigbm/barragens/", "output": "silver/anm/sigbm/barragens/barragens.parquet"},
    },
    "IBGE": {
        "pevs": {"callable": bronze_to_silver_pevs, "input": "bronze/ibge/pevs/", "output": "silver/ibge/pevs/pevs.parquet"}
    },
    "SFB": {
        "cnfp": {"callable": bronze_to_silver_cnfp, "input": "bronze/sfb/cnfp/", "output": "silver/sfb/cnfp/cnfp.parquet", "recursive": True},
        "concessoes_volume_emprego": {"callable": bronze_to_silver_concessoes_volume_emprego, "input": "bronze/sfb/concessoes/dados_abertos_snif_areas_sob_concessao_nov2024_volumeemprego/", "output": "silver/sfb/concessoes/volume_emprego/concessoes_volume_emprego.parquet"},
        "areas_concessao": {"callable": bronze_to_silver_areas_concessao, "input": "bronze/sfb/concessoes/dados_abertos_snif_areas_sob_concessao_nov2024_concessoes/", "output": "silver/sfb/concessoes/areas_concessao/areas_concessao.parquet"},
    }
}

# ---------------------------------------------------
# DAG
# ---------------------------------------------------
default_args = {
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="silver_layer",
    description="Pipeline BRONZE → SILVER",
    start_date=days_ago(1),
    schedule_interval=None,
    catchup=False,
    tags=["datalake", "silver"],
    default_args=default_args,
    max_active_tasks=2
) as dag:

    task_groups = []

    for source, datasets in DATASETS.items():
        with TaskGroup(group_id=source) as tg:
            for name, config in datasets.items():
                t_id = f"bronze_to_silver_{name}"
                PythonOperator(
                    task_id=t_id,
                    python_callable=run_silver,
                    op_kwargs={
                        "callable_func": config["callable"],
                        "input_path": config["input"],
                        "output_path": config["output"],
                        "task_id": t_id,
                        "recursive": config.get("recursive", False),
                    },
                )
            task_groups.append(tg)

    # Encadear os TaskGroups (ANM >> IBGE >> SFB)
    for i in range(len(task_groups) - 1):
        task_groups[i] >> task_groups[i + 1]