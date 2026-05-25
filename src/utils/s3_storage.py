"""
Módulo responsável pelas operações de leitura e escrita no S3/MinIO para as diversas camadas do Data Lake.
"""

import os
import time
from io import BytesIO
from datetime import datetime
from typing import Optional, List

import pandas as pd
import boto3
from botocore.exceptions import ClientError

from utils.logger import get_logger
from utils.lineage import register_lineage
# Usando os nomes que você importou
from utils.observability import start_monitoring, finish_monitoring

# ---------------------------------------------------
# CONFIGURAÇÕES DO MINIO / S3
# ---------------------------------------------------
S3_ENDPOINT = "http://minio:9000"
S3_ACCESS_KEY = "minio"
S3_SECRET_KEY = "minio123"
BUCKET = "extrativism"

def _get_s3_client() -> boto3.client:
    """Cria e retorna uma instância do cliente S3."""
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
    )

def upload_s3_raw(
    content: bytes, 
    output_path: str, 
    layer: str, 
    pipeline: str, 
    task_id: str, 
    input_origin: str
) -> None:
    """
    Realiza o upload de dados brutos (bytes) para o S3, usada pelo http_ingestor.
    """
    s3 = _get_s3_client()
    logger = get_logger(pipeline)
    
    start_time = start_monitoring() # Corrigido para o nome importado
    status = "success"

    try:
        logger.info(f"Fazendo upload raw para: {output_path}")
        s3.put_object(Bucket=BUCKET, Key=output_path, Body=content)
        
        register_lineage(
            pipeline_name=pipeline,
            layer=layer,
            input_path=input_origin,
            output_path=output_path
        )
    except Exception as e:
        status = "failed"
        logger.error(f"Erro no upload_s3_raw: {e}")
        raise
    finally:
        finish_monitoring(
            start_time=start_time,
            pipeline=pipeline,
            task=task_id,
            status=status
        )

def read_s3_parquet(path: str, columns: Optional[List[str]] = None, pipeline_name: str = "default_pipeline") -> pd.DataFrame:
    """Lê um arquivo Parquet do S3."""
    s3 = _get_s3_client()
    logger = get_logger(pipeline_name)
    try:
        obj = s3.get_object(Bucket=BUCKET, Key=path)
        return pd.read_parquet(BytesIO(obj["Body"].read()), columns=columns)
    except Exception as e:
        logger.error(f"Falha ao ler {path}: {e}")
        raise

def write_s3_parquet(
    df: pd.DataFrame, 
    output_path: str, 
    layer: str, 
    pipeline: str, 
    task_id: Optional[str] = None
) -> None:
    """Escreve um DataFrame em formato Parquet no S3."""
    s3 = _get_s3_client()
    logger = get_logger(pipeline)

    start_time = start_monitoring() # Corrigido para o nome importado
    status = "skipped"
    rows = len(df) if isinstance(df, pd.DataFrame) else None

    try:
        # Check se já existe
        try:
            s3.head_object(Bucket=BUCKET, Key=output_path)
            logger.info(f"{task_id}: output já existe, pulando...")
            return
        except ClientError:
            pass 

        out_buffer = BytesIO()
        df.to_parquet(out_buffer, index=False)
        s3.put_object(Bucket=BUCKET, Key=output_path, Body=out_buffer.getvalue())
        status = "success"

        register_lineage(
            pipeline_name=pipeline,
            layer=layer,
            input_path=None,
            output_path=output_path
        )

    except Exception as e:
        status = "failed"
        logger.error(f"Erro em {task_id}: {e}")
        raise
    finally:
        finish_monitoring(
            start_time=start_time,
            pipeline=pipeline,
            task=task_id,
            status=status,
            rows=rows
        )