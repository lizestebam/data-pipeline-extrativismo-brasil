"""
Script de ingestão para a base de dados do SIGBM (Segurança de Barragens) da ANM.
Responsável por baixar a listagem consolidada de barragens de mineração.
"""

from utils.http_ingestor import direct_download

# URL direta para o inventário de barragens da ANM
SIGBM_URL = "https://dadosabertos.anm.gov.br/SIGBM/Barragens.csv"

def ingest_anm_sigbm():
    """
    Realiza o download da base de dados SIGBM e a persiste na camada Bronze.
    """
    direct_download(
        agency="anm",
        dataset="sigbm",
        url=SIGBM_URL
    )
