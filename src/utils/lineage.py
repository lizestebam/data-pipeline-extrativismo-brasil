import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

LINEAGE_FILE = Path("logs/data_lineage.csv")

def register_lineage(
    pipeline_name: str,
    layer: str,
    input_path: Optional[str],
    output_path: str,
) -> None:
    """
    Registra o fluxo de dados (linhagem) entre os datasets do Data Lake.

    Esta função registra o caminho de transformação de uma origem para um destino
    em um arquivo CSV persistente, garantindo a auditabilidade e o rastreio
    de dependências em todo o pipeline.

    Args:
        pipeline_name (str): Nome do pipeline ETL ativo (ex: 'gold_layer').
        layer (str): Camada do Data Lake onde a operação ocorre (ex: 'silver', 'gold').
        input_path (Optional[str]): URI ou caminho de origem dos dados. 
                                     Use None para tarefas de ingestão inicial (Bronze).
        output_path (str): URI ou caminho de destino onde os dados foram gravados.

    Exemplo:
        >>> register_lineage("sales_etl", "silver", "bronze/sales.csv", "silver/sales.parquet")
    """

    LINEAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    file_exists = LINEAGE_FILE.exists()

    with open(LINEAGE_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow([
                "timestamp", 
                "pipeline", 
                "layer", 
                "input_dataset", 
                "output_dataset"
            ])

        writer.writerow([
            datetime.now(timezone.utc).isoformat(),
            pipeline_name,
            layer,
            input_path or "N/A",
            output_path,
        ])