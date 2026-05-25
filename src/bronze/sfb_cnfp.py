"""
Script de ingestão para o Cadastro Nacional de Florestas Públicas (CNFP).
Realiza o scraping do catálogo do Serviço Florestal Brasileiro (SFB) para extrair os dados.
"""

from utils.http_ingestor import scrape_and_download

# URL do portal de dados abertos do SFB contendo os recursos do CNFP
CNFP_CATALOG_URL = "https://dados.florestal.gov.br/dataset/cadastro-nacional-de-florestas-publicas-cnfp"

def ingest_sfb_cnfp():
    """
    Varre o catálogo do CNFP em busca de arquivos CSV e realiza a ingestão na camada Bronze.
    """
    scrape_and_download(
        agency="sfb",
        dataset="cnfp",
        catalog_url=CNFP_CATALOG_URL
    )
