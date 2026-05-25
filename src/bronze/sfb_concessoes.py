"""
Script de ingestão para os dados de Concessões Florestais do SFB.
Realiza o scraping do catálogo para capturar informações sobre contratos e áreas concedidas.
"""

from utils.http_ingestor import scrape_and_download

# URL do catálogo de dados abertos para Concessões Florestais
CONCESSIONS_CATALOG_URL = "https://dados.florestal.gov.br/dataset/concessoes-florestais"

def ingest_sfb_concessions():
    """
    Realiza o scraping e download de todos os arquivos CSV do catálogo de Concessões Florestais.
    """
    scrape_and_download(
        agency="sfb",
        dataset="concessoes",
        catalog_url=CONCESSIONS_CATALOG_URL
    )
