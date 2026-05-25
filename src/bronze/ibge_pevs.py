"""
Script de ingestão para a base PEVS (Produção da Extração Vegetal e da Silvicultura) do IBGE.
Realiza o scraping do catálogo de dados do Serviço Florestal Brasileiro (SFB).
"""

from utils.http_ingestor import scrape_and_download

# URL do catálogo que contém os múltiplos arquivos CSV anuais
PEVS_CATALOG_URL = "https://dados.florestal.gov.br/dataset/producao-da-extracao-vegetal-e-silvicultura"

def ingest_ibge_pevs():
    """
    Analisa o portal de dados e baixa todos os recursos CSV referentes à PEVS.
    """
    scrape_and_download(
        agency="ibge",
        dataset="pevs",
        catalog_url=PEVS_CATALOG_URL
    )
