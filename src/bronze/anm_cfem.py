"""
Script de ingestão para as bases de Arrecadação da CFEM da ANM.
Realiza o download de arquivos particionados por blocos de anos.
"""

from datetime import datetime
from utils.http_ingestor import direct_download

# Configurações de particionamento da ANM
YEAR_BLOCK_SIZE = 5
START_YEAR = 2002
CURRENT_YEAR = datetime.now().year

BASE_URL = "https://dadosabertos.anm.gov.br/CFEM/CFEM_Arrecadacao_{}_{}.csv"

def ingest_anm_cfem():
    """
    Itera sobre os blocos de anos da CFEM e realiza o download de cada partição CSV.
    """
    current_start_year = START_YEAR

    while True:
        current_end_year = current_start_year + YEAR_BLOCK_SIZE - 1
        
        # Gera a URL baseada no intervalo de anos
        url = BASE_URL.format(current_start_year, current_end_year)

        # O direct_download gerencia a persistência e a governança
        direct_download(
            agency="anm",
            dataset="cfem",
            url=url,
        )

        # Atualiza o ponteiro para o próximo bloco
        current_start_year += YEAR_BLOCK_SIZE

        # Interrompe se o próximo bloco iniciar além do ano atual
        if current_start_year > CURRENT_YEAR:
            break
