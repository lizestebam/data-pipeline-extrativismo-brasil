import csv
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

OBSERVABILITY_FILE = Path("logs/pipeline_metrics.csv")

def start_monitoring() -> float:
    """
    Inicia a contagem de tempo para monitorar a execução de uma tarefa.

    Returns:
        float: O timestamp do momento inicial em segundos.
    """
    return time.time()

def finish_monitoring(
    start_time: float,
    pipeline: str,
    task: str,
    status: str,
    rows: Optional[int] = None,
) -> None:
    """
    Calcula a duração da tarefa e registra as métricas de execução em um arquivo CSV.

    Este log permite monitorar a saúde do Data Lake, identificando gargalos de 
    performance ou falhas críticas em tasks específicas.

    Args:
        start_time (float): Timestamp retornado pela função start_monitoring.
        pipeline (str): Nome do pipeline que está sendo executado.
        task (str): Nome ou ID da tarefa específica (ex: 'fato_mineracao').
        status (str): Estado final da task (ex: 'success', 'failed', 'skipped').
        rows (Optional[int]): Quantidade de linhas processadas, se aplicável.

    Exemplo:
        >>> t = start_monitoring()
        >>> # ... processamento ...
        >>> finish_monitoring(t, "gold_layer", "dim_tempo", "success", 365)
    """

    OBSERVABILITY_FILE.parent.mkdir(parents=True, exist_ok=True)

    duration = round(time.time() - start_time, 2)
    file_exists = OBSERVABILITY_FILE.exists()

    with open(OBSERVABILITY_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow([
                "timestamp",
                "pipeline",
                "task",
                "status",
                "duration_seconds",
                "rows_processed",
            ])

        writer.writerow([
            datetime.now(timezone.utc).isoformat(),
            pipeline,
            task,
            status,
            duration,
            rows if rows is not None else "N/A",
        ])