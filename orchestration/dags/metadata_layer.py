from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import timedelta
import pandas as pd

# Importação do módulo centralizado
from utils.s3_storage import read_s3_parquet, write_s3_parquet, _get_s3_client, BUCKET

# Utilitário de metadados e log (o logger agora é usado via s3_storage ou instanciado se necessário)
from metadata.generate_metadata import generate_table_metadata
from utils.logger import get_logger

# ---------------------------------------------------
# CONFIGURAÇÃO
# ---------------------------------------------------
PIPELINE_NAME = "metadata_layer"
logger = get_logger(PIPELINE_NAME)

# ---------------------------------------------------
# LISTAR DATASETS PARQUET
# ---------------------------------------------------
def list_dataset_parquets():
    """Varre o bucket em busca de arquivos parquet nas camadas principais."""
    s3 = _get_s3_client()
    paginator = s3.get_paginator("list_objects_v2")
    datasets = []

    for page in paginator.paginate(Bucket=BUCKET):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if not key.endswith(".parquet"):
                continue

            filename = key.split("/")[-1]
            # Ignora arquivos de partição ou temporários do Spark/Pandas
            if filename.startswith("_") or "part-" in filename:
                continue

            if key.startswith(("bronze/", "silver/", "gold/")):
                datasets.append(key)
    return datasets

# ---------------------------------------------------
# TASK PRINCIPAL
# ---------------------------------------------------
def generate_metadata_catalog():
    datasets = list_dataset_parquets()
    logger.info(f"{len(datasets)} datasets encontrados para catalogação")

    metadata_tables = []

    for path in datasets:
        try:
            logger.info(f"Processando metadados de: {path}")

            # Usa a leitura padronizada
            df = read_s3_parquet(path, pipeline_name=PIPELINE_NAME)

            parts = path.split("/")
            layer = parts[0]
            table = parts[-1].replace(".parquet", "")

            # Gera metadados usando a lógica de negócio
            metadata_df = generate_table_metadata(
                df=df,
                table_name=table,
                layer=layer
            )
            metadata_df["path"] = path
            metadata_tables.append(metadata_df)

        except Exception as e:
            logger.warning(f"Erro ao processar {path}: {e}")

    if not metadata_tables:
        logger.warning("Nenhum dataset válido para catalogar.")
        return

    # Consolida o catálogo
    catalog = pd.concat(metadata_tables, ignore_index=True)

    # Escrita padronizada: Cuida de Lineage, Observability e Logs locais automaticamente
    write_s3_parquet(
        df=catalog,
        output_path="catalog/metadata/metadata_catalog.parquet",
        layer="catalog",
        pipeline=PIPELINE_NAME,
        task_id="metadata_catalog"
    )

# ---------------------------------------------------
# DAG
# ---------------------------------------------------
default_args = {
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="metadata_layer",
    description="Geração de metadados centralizada",
    start_date=days_ago(1),
    schedule_interval=None,
    catchup=False,
    default_args=default_args,
    tags=["metadata", "catalog", "datalake"],
) as dag:

    PythonOperator(
        task_id="generate_metadata_catalog",
        python_callable=generate_metadata_catalog
    )