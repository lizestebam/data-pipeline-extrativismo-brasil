import logging
from datetime import datetime
from pathlib import Path

LOG_DIR = "logs"
Path(LOG_DIR).mkdir(exist_ok=True)

def get_logger(name: str) -> logging.Logger:
    """
    Configura e retorna uma instância de logger com persistência em arquivo diário.

    Esta função implementa o padrão Singleton para handlers: se o logger já estiver
    configurado, ele é retornado imediatamente para evitar a duplicação de mensagens
    no mesmo arquivo. Os logs são formatados com timestamp, nível, nome e mensagem.

    Args:
        name (str): Identificador único do logger (ex: nome do pipeline ou __name__).

    Returns:
        logging.Logger: Instância do logger configurada para gravação em arquivo.

    Exemplo:
        >>> logger = get_logger("silver_layer")
        >>> logger.info("Mensagem de teste")
    """

    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    log_filename = f"{LOG_DIR}/{datetime.now().strftime('%Y-%m-%d')}.log"
    file_handler = logging.FileHandler(log_filename, encoding="utf-8")
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    return logger