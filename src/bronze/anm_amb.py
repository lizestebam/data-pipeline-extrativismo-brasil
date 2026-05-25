"""
Script de ingestão para as bases de Água Mineral (AMB) da ANM.
Utiliza o motor de busca centralizado no utils.
"""

from utils.http_ingestor import direct_download

# Dicionário mapeando o nome amigável ao arquivo físico no servidor da ANM
AMB_BASES = {
    "mineral_water": "Agua_Mineral_Producao.csv",
    "processed_production": "Producao_Beneficiada.csv",
    "raw_production": "Producao_Bruta.csv",
}

BASE_URL = "https://dadosabertos.anm.gov.br/AMB/{}"

def ingest_anm_amb():
    """
    Percorre as bases de dados da AMB e realiza o download direto para a camada Bronze.
    """
    for dataset_name, file_name in AMB_BASES.items():
        url = BASE_URL.format(file_name)

        # Chamada ao utilitário centralizado com rastreabilidade integrada
        direct_download(
            agency="anm",
            dataset="amb",
            url=url,
        )
