"""
Módulo utilitário para ingestão de dados via HTTP.
Responsável por realizar downloads diretos e web scraping com bypass de SSL para órgãos governamentais.
"""

import re
import urllib3 # Adicionado para silenciar avisos de SSL
from typing import List
import requests
from bs4 import BeautifulSoup

# Importação dos componentes de storage e log já existentes no utils
from utils.s3_storage import upload_s3_raw, get_logger

# ==========================================================
# CONFIGURATION
# ==========================================================

DEFAULT_TIMEOUT = 60
BRONZE_PIPELINE = "ingestor_bronze"
logger = get_logger("http_ingestor")

# Silencia os avisos InsecureRequestWarning que aparecem ao usar verify=False
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class DataIngestorClient:
    """
    Cliente HTTP persistente para operações de extração no Data Lake.
    """
    def __init__(self, timeout: int = DEFAULT_TIMEOUT):
        self.session = requests.Session()
        self.timeout = timeout
        # BYPASS SSL: Necessário para sites do governo com certificados mal configurados
        self.session.verify = False 

    def fetch(self, url: str) -> requests.Response:
        """Realiza a requisição GET com tratamento de erro básico."""
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        return response

# Instância única para reutilização de conexões (Keep-Alive)
client = DataIngestorClient()

# ==========================================================
# PATH & NAMING UTILS
# ==========================================================

def _normalize_name(name: str) -> str:
    """Normaliza nomes para o padrão snake_case."""
    name = name.lower().replace(".csv", "").replace(" ", "_")
    return re.sub(r"[^a-z0-9_]", "", name)

def _build_s3_key(agency: str, dataset: str, filename: str) -> str:
    """Constrói o caminho (Key) hierárquico para o armazenamento na camada Bronze."""
    clean_filename = _normalize_name(filename)
    return f"bronze/{agency}/{dataset}/{clean_filename}/{clean_filename}.csv"

# ==========================================================
# INGESTION METHODS
# ==========================================================

def direct_download(agency: str, dataset: str, url: str) -> str:
    """Realiza o download de um arquivo individual e o envia para o S3."""
    try:
        logger.info(f"Iniciando download: {agency} | {dataset} | URL: {url}")
        
        response = client.fetch(url)
        original_filename = url.split("/")[-1]
        s3_key = _build_s3_key(agency, dataset, original_filename)

        upload_s3_raw(
            content=response.content,
            output_path=s3_key,
            layer="bronze",
            pipeline=BRONZE_PIPELINE,
            task_id=f"ingest_{agency.lower()}_{dataset.lower()}",
            input_origin=url
        )

        return s3_key

    except Exception as e:
        logger.error(f"Erro no download direto de {url}: {e}")
        raise

def scrape_and_download(agency: str, dataset: str, catalog_url: str) -> List[str]:
    """Analisa uma página HTML em busca de links CSV e realiza o download de todos."""
    try:
        logger.info(f"Escaneando catálogo para {dataset}: {catalog_url}")
        response = client.fetch(catalog_url)
        soup = BeautifulSoup(response.text, "html.parser")
        
        resource_tags = soup.find_all("a", href=True)
        csv_links = [
            tag["href"] for tag in resource_tags 
            if tag["href"].lower().endswith(".csv")
        ]

        if not csv_links:
            logger.warning(f"Nenhum link CSV encontrado em: {catalog_url}")
            return []

        s3_keys = []
        for link in csv_links:
            try:
                key = direct_download(agency, dataset, link)
                s3_keys.append(key)
            except Exception:
                continue

        return s3_keys

    except Exception as e:
        logger.error(f"Erro ao realizar scraping no catálogo {catalog_url}: {e}")
        return []