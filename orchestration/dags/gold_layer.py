from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup
from airflow.utils.dates import days_ago
from datetime import timedelta

from utils.s3_storage import read_s3_parquet, write_s3_parquet

# Import das funções de negócio (Gold)
from gold.dim_municipio import silver_to_gold_dim_municipio
from gold.dim_producao_florestal import silver_to_gold_dim_producao_florestal
from gold.dim_substancia import silver_to_gold_dim_substancia
from gold.dim_tempo import silver_to_gold_dim_tempo
from gold.dim_uf import silver_to_gold_dim_uf
from gold.dim_floresta_publica import silver_to_gold_dim_floresta_publica
from gold.fato_mineracao import silver_to_gold_fato_mineracao
from gold.fato_cfem import silver_to_gold_fato_cfem
from gold.fato_agua_mineral import silver_to_gold_fato_agua_mineral
from gold.fato_cultivos_florestais import silver_to_gold_fato_cultivos_florestais
from gold.fato_concessoes import silver_to_gold_fato_concessoes
from gold.fato_area_florestal import silver_to_gold_fato_area_florestal

# ---------------------------------------------------
# DICIONÁRIO DE CAMINHOS SILVER
# ---------------------------------------------------
PATHS = {
    "cfem": "silver/anm/cfem/cfem_arrecadacao/cfem_arrecadacao.parquet",
    "pb": "silver/anm/amb/producao_bruta/producao_bruta.parquet",
    "pbene": "silver/anm/amb/producao_beneficiada/producao_beneficiada.parquet",
    "agua": "silver/anm/amb/agua_mineral_producao/agua_mineral_producao.parquet",
    "pevs": "silver/ibge/pevs/pevs.parquet",
    "cnfp": "silver/sfb/cnfp/cnfp.parquet",
    "concessoes_volume_emprego": "silver/sfb/concessoes/volume_emprego/concessoes_volume_emprego.parquet",
    "areas_concessao": "silver/sfb/concessoes/areas_concessao/areas_concessao.parquet",
}

PIPELINE_NAME = "gold_layer"

default_args = {
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=30),
}

with DAG(
    dag_id="gold_layer",
    description="Pipeline SILVER → GOLD",
    start_date=days_ago(1),
    schedule_interval=None,
    catchup=False,
    tags=["datalake", "gold", "dimensoes", "fatos"],
    default_args=default_args,
    max_active_tasks=2,
    concurrency=2
) as dag:

    # ----------------------
    # TaskGroup: Dimensões Independentes
    # ----------------------
    with TaskGroup(group_id="dimensoes_independentes") as tg_indep:
        
        def task_dim_substancia():
            df = silver_to_gold_dim_substancia(
                cfem_df=read_s3_parquet(PATHS["cfem"], pipeline_name=PIPELINE_NAME),
                pb_df=read_s3_parquet(PATHS["pb"], pipeline_name=PIPELINE_NAME),
                pbene_df=read_s3_parquet(PATHS["pbene"], pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/dim_substancia/dim_substancia.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="dim_substancia")

        PythonOperator(task_id="dim_substancia", python_callable=task_dim_substancia)

        def task_dim_producao_florestal():
            df = silver_to_gold_dim_producao_florestal(pevs_df=read_s3_parquet(PATHS["pevs"], pipeline_name=PIPELINE_NAME))
            write_s3_parquet(df, "gold/dim_producao_florestal/dim_producao_florestal.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="dim_producao_florestal")

        PythonOperator(task_id="dim_producao_florestal", python_callable=task_dim_producao_florestal)

        def task_dim_tempo():
            df = silver_to_gold_dim_tempo(
                agua_df=read_s3_parquet(PATHS["agua"], pipeline_name=PIPELINE_NAME),
                pevs_df=read_s3_parquet(PATHS["pevs"], pipeline_name=PIPELINE_NAME),
                cfem_df=read_s3_parquet(PATHS["cfem"], pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/dim_tempo/dim_tempo.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="dim_tempo")

        PythonOperator(task_id="dim_tempo", python_callable=task_dim_tempo)

    # ----------------------
    # TaskGroup: Dimensões Dependentes
    # ----------------------
    with TaskGroup(group_id="dimensoes_dependentes") as tg_dep:
        
        def task_dim_uf():
            df = silver_to_gold_dim_uf(
                agua_df=read_s3_parquet(PATHS["agua"], pipeline_name=PIPELINE_NAME),
                pevs_df=read_s3_parquet(PATHS["pevs"], pipeline_name=PIPELINE_NAME),
                cfem_df=read_s3_parquet(PATHS["cfem"], pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/dim_uf/dim_uf.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="dim_uf")

        dim_uf_task = PythonOperator(task_id="dim_uf", python_callable=task_dim_uf)

        def task_dim_municipio():
            cfem_df = read_s3_parquet(PATHS["cfem"], pipeline_name=PIPELINE_NAME).rename(columns={'municipio': 'Municipio', 'uf': 'UF'})
            dim_uf = read_s3_parquet("gold/dim_uf/dim_uf.parquet", pipeline_name=PIPELINE_NAME)
            df = silver_to_gold_dim_municipio(cfem_df=cfem_df, dim_uf=dim_uf)
            write_s3_parquet(df, "gold/dim_municipio/dim_municipio.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="dim_municipio")

        dim_municipio_task = PythonOperator(task_id="dim_municipio", python_callable=task_dim_municipio)

        def task_dim_floresta_publica():
            df = silver_to_gold_dim_floresta_publica(cnfp_df=read_s3_parquet(PATHS["cnfp"], pipeline_name=PIPELINE_NAME))
            write_s3_parquet(df, "gold/dim_floresta_publica/dim_floresta_publica.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="dim_floresta_publica")

        dim_floresta_publica_task = PythonOperator(task_id="dim_floresta_publica", python_callable=task_dim_floresta_publica)

        dim_uf_task >> dim_municipio_task >> dim_floresta_publica_task
    
    # ----------------------
    # TaskGroup: Fatos
    # ----------------------
    with TaskGroup(group_id="fatos") as tg_fatos:

        def task_fato_mineracao():
            df = silver_to_gold_fato_mineracao(
                cfem_df=read_s3_parquet(PATHS["cfem"], pipeline_name=PIPELINE_NAME),
                producao_beneficiada_df=read_s3_parquet(PATHS["pbene"], pipeline_name=PIPELINE_NAME),
                producao_bruta_df=read_s3_parquet(PATHS["pb"], pipeline_name=PIPELINE_NAME),
                dim_tempo=read_s3_parquet("gold/dim_tempo/dim_tempo.parquet", pipeline_name=PIPELINE_NAME),
                dim_municipio=read_s3_parquet("gold/dim_municipio/dim_municipio.parquet", pipeline_name=PIPELINE_NAME),
                dim_substancia=read_s3_parquet("gold/dim_substancia/dim_substancia.parquet", pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/fato_mineracao/fato_mineracao.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="fato_mineracao")

        fato_min_task = PythonOperator(task_id="fato_mineracao", python_callable=task_fato_mineracao)

        def task_fato_cfem():
            df = silver_to_gold_fato_cfem(
                cfem_df=read_s3_parquet(PATHS["cfem"], pipeline_name=PIPELINE_NAME),
                dim_tempo=read_s3_parquet("gold/dim_tempo/dim_tempo.parquet", pipeline_name=PIPELINE_NAME),
                dim_municipio=read_s3_parquet("gold/dim_municipio/dim_municipio.parquet", pipeline_name=PIPELINE_NAME),
                dim_uf=read_s3_parquet("gold/dim_uf/dim_uf.parquet", pipeline_name=PIPELINE_NAME),
                dim_substancia=read_s3_parquet("gold/dim_substancia/dim_substancia.parquet", pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/fato_cfem/fato_cfem.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="fato_cfem")

        fato_cfem_task = PythonOperator(task_id="fato_cfem", python_callable=task_fato_cfem)

        def task_fato_agua_mineral():
            df = silver_to_gold_fato_agua_mineral(
                agua_df=read_s3_parquet(PATHS["agua"], pipeline_name=PIPELINE_NAME),
                dim_tempo=read_s3_parquet("gold/dim_tempo/dim_tempo.parquet", pipeline_name=PIPELINE_NAME),
                dim_uf=read_s3_parquet("gold/dim_uf/dim_uf.parquet", pipeline_name=PIPELINE_NAME),
                dim_substancia=read_s3_parquet("gold/dim_substancia/dim_substancia.parquet", pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/fato_agua_mineral/fato_agua_mineral.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="fato_agua_mineral")

        fato_agua_task = PythonOperator(task_id="fato_agua_mineral", python_callable=task_fato_agua_mineral)

        def task_fato_cultivos_florestais():
            df = silver_to_gold_fato_cultivos_florestais(
                pevs_df=read_s3_parquet(PATHS["pevs"], pipeline_name=PIPELINE_NAME),
                dim_tempo=read_s3_parquet("gold/dim_tempo/dim_tempo.parquet", pipeline_name=PIPELINE_NAME),
                dim_uf=read_s3_parquet("gold/dim_uf/dim_uf.parquet", pipeline_name=PIPELINE_NAME),
                dim_producao_florestal=read_s3_parquet("gold/dim_producao_florestal/dim_producao_florestal.parquet", pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/fato_cultivos_florestais/fato_cultivos_florestais.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="fato_cultivos_florestais")

        fato_cultivos_task = PythonOperator(task_id="fato_cultivos_florestais", python_callable=task_fato_cultivos_florestais)

        def task_fato_concessoes():
            df = silver_to_gold_fato_concessoes(
                volume_emprego_df=read_s3_parquet(PATHS["concessoes_volume_emprego"], pipeline_name=PIPELINE_NAME),
                areas_concessao_df=read_s3_parquet(PATHS["areas_concessao"], pipeline_name=PIPELINE_NAME),
                dim_tempo=read_s3_parquet("gold/dim_tempo/dim_tempo.parquet", pipeline_name=PIPELINE_NAME),
                dim_uf=read_s3_parquet("gold/dim_uf/dim_uf.parquet", pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/fato_concessoes/fato_concessoes.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="fato_concessoes")

        fato_concessoes_task = PythonOperator(task_id="fato_concessoes", python_callable=task_fato_concessoes)

        def task_fato_area_florestal():
            df = silver_to_gold_fato_area_florestal(
                cnfp_df=read_s3_parquet(PATHS["cnfp"], pipeline_name=PIPELINE_NAME),
                dim_tempo=read_s3_parquet("gold/dim_tempo/dim_tempo.parquet", pipeline_name=PIPELINE_NAME),
                dim_uf=read_s3_parquet("gold/dim_uf/dim_uf.parquet", pipeline_name=PIPELINE_NAME),
                dim_municipio=read_s3_parquet("gold/dim_municipio/dim_municipio.parquet", pipeline_name=PIPELINE_NAME),
                dim_floresta_publica=read_s3_parquet("gold/dim_floresta_publica/dim_floresta_publica.parquet", pipeline_name=PIPELINE_NAME)
            )
            write_s3_parquet(df, "gold/fato_area_florestal/fato_area_florestal.parquet", layer="gold", pipeline=PIPELINE_NAME, task_id="fato_area_florestal")

        fato_area_task = PythonOperator(task_id="fato_area_florestal", python_callable=task_fato_area_florestal)

        fato_min_task >> fato_agua_task >> fato_cfem_task >> fato_cultivos_task >> fato_concessoes_task >> fato_area_task

    # ----------------------
    # Encadeamento final
    # ----------------------
    [tg_indep, tg_dep] >> tg_fatos