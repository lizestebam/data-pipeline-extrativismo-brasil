import pandas as pd
import unicodedata

def silver_to_gold_dim_municipio(cfem_df: pd.DataFrame, dim_uf: pd.DataFrame) -> pd.DataFrame:
    """
    Gera a dimensão Município a partir dos datasets da Silver Layer,
    removendo linhas com UF nulo.

    Args:
        cfem_df: DataFrame da Silver Layer contendo informações de municípios.
        dim_uf: DataFrame da dimensão UF já processada (Gold).

    Returns:
        DataFrame da dimensão Município (Gold) sem valores nulos em uf_id
    """

    # =============================
    # LIMPEZA DE dim_uf
    # =============================
    # Remove linhas com uf_id ou uf_nome nulo
    dim_uf_clean = dim_uf.dropna(subset=['uf_id', 'uf_nome']).copy()
    dim_uf_clean['uf_sigla'] = dim_uf_clean['uf_sigla'].str.strip().str.upper()

    # =============================
    # SELEÇÃO E PADRONIZAÇÃO MUNICÍPIOS
    # =============================
    df_mun = cfem_df[['CodigoMunicipio', 'Municipio', 'UF']].drop_duplicates(subset=['CodigoMunicipio'])

    # Remove acentos e coloca em maiúsculo
    df_mun['Municipio'] = df_mun['Municipio'].apply(
        lambda x: unicodedata.normalize('NFKD', x)
                          .encode('ascii', errors='ignore')
                          .decode('utf-8')
                          .upper() if pd.notna(x) else x
    )
    df_mun['UF'] = df_mun['UF'].str.strip().str.upper()

    # =============================
    # MERGE COM dim_uf
    # =============================
    df_mun = df_mun.merge(
        dim_uf_clean[['uf_id', 'uf_sigla']],
        left_on='UF',
        right_on='uf_sigla',
        how='left'
    )

    # =============================
    # REMOVER MUNICÍPIOS SEM UF CORRESPONDENTE
    # =============================
    df_mun = df_mun.dropna(subset=['uf_id'])

    # =============================
    # RENOMEAR E ORGANIZAR COLUNAS
    # =============================
    df_mun = df_mun.rename(columns={
        'CodigoMunicipio': 'municipio_id',
        'Municipio': 'municipio_nome',
        'uf_sigla': 'uf_sigla'
    })

    df_mun = df_mun[['municipio_id', 'municipio_nome', 'uf_sigla', 'uf_id']]\
        .sort_values('municipio_id')\
        .reset_index(drop=True)

    df_mun["uf_id"] = df_mun["uf_id"].astype("int64")
    return df_mun