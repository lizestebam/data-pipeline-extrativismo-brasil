import pandas as pd

def silver_to_gold_dim_uf(agua_df: pd.DataFrame, pevs_df: pd.DataFrame, cfem_df: pd.DataFrame) -> pd.DataFrame:
    """
    Gera a dimensão UF a partir dos datasets da Silver Layer, removendo linhas inválidas/nulas.

    Args:
        agua_df: DataFrame da produção de água mineral (Silver).
        pevs_df: DataFrame PEVS (Silver).
        cfem_df: DataFrame CFEM (Silver).

    Returns:
        DataFrame da dimensão UF (Gold), sem valores nulos.
    """

    # Coleta todas as siglas de UF dos datasets
    ufs_agua = agua_df["uf"].dropna().unique()
    ufs_pevs = pevs_df["uf"].dropna().unique()
    ufs_cfem = cfem_df["uf"].dropna().unique()

    # União de todas as siglas, padronizando para maiúsculas
    all_ufs = pd.Series(list(set(ufs_agua) | set(ufs_pevs) | set(ufs_cfem))).str.upper().sort_values()

    # Dicionário de sigla → nome e código IBGE
    ufs_dict = {
        "AC": {"nome": "Acre", "cod_ibge": 12},
        "AL": {"nome": "Alagoas", "cod_ibge": 27},
        "AP": {"nome": "Amapá", "cod_ibge": 16},
        "AM": {"nome": "Amazonas", "cod_ibge": 13},
        "BA": {"nome": "Bahia", "cod_ibge": 29},
        "CE": {"nome": "Ceará", "cod_ibge": 23},
        "DF": {"nome": "Distrito Federal", "cod_ibge": 53},
        "ES": {"nome": "Espírito Santo", "cod_ibge": 32},
        "GO": {"nome": "Goiás", "cod_ibge": 52},
        "MA": {"nome": "Maranhão", "cod_ibge": 21},
        "MT": {"nome": "Mato Grosso", "cod_ibge": 51},
        "MS": {"nome": "Mato Grosso do Sul", "cod_ibge": 50},
        "MG": {"nome": "Minas Gerais", "cod_ibge": 31},
        "PA": {"nome": "Pará", "cod_ibge": 15},
        "PB": {"nome": "Paraíba", "cod_ibge": 25},
        "PR": {"nome": "Paraná", "cod_ibge": 41},
        "PE": {"nome": "Pernambuco", "cod_ibge": 26},
        "PI": {"nome": "Piauí", "cod_ibge": 22},
        "RJ": {"nome": "Rio de Janeiro", "cod_ibge": 33},
        "RN": {"nome": "Rio Grande do Norte", "cod_ibge": 24},
        "RS": {"nome": "Rio Grande do Sul", "cod_ibge": 43},
        "RO": {"nome": "Rondônia", "cod_ibge": 11},
        "RR": {"nome": "Roraima", "cod_ibge": 14},
        "SC": {"nome": "Santa Catarina", "cod_ibge": 42},
        "SP": {"nome": "São Paulo", "cod_ibge": 35},
        "SE": {"nome": "Sergipe", "cod_ibge": 28},
        "TO": {"nome": "Tocantins", "cod_ibge": 17},
    }

    # Cria DataFrame a partir das siglas coletadas
    dim_uf = pd.DataFrame({"uf_sigla": all_ufs})

    # Mapeia código IBGE e nome
    dim_uf["uf_nome"] = dim_uf["uf_sigla"].map(lambda x: ufs_dict[x]["nome"] if x in ufs_dict else pd.NA)
    dim_uf["uf_id"] = dim_uf["uf_sigla"].map(lambda x: ufs_dict[x]["cod_ibge"] if x in ufs_dict else pd.NA)
    # Remove quaisquer linhas que ficaram nulas (ex.: sigla desconhecida)
    dim_uf = dim_uf.dropna(subset=['uf_id', 'uf_nome']).reset_index(drop=True)
    
    # Ordena colunas e registros
    dim_uf = dim_uf[['uf_id', 'uf_sigla', 'uf_nome']].sort_values('uf_id').reset_index(drop=True)

    return dim_uf