import pandas as pd
import unicodedata

def normalize_text(text: str) -> str:
    """Normaliza strings para correspondência com a dimensão de substâncias."""
    return unicodedata.normalize('NFKD', str(text)) \
                      .encode('ascii', errors='ignore') \
                      .decode('utf-8') \
                      .strip() \
                      .upper()

def silver_to_gold_fato_cfem(
    cfem_df: pd.DataFrame,
    dim_tempo: pd.DataFrame,
    dim_municipio: pd.DataFrame,
    dim_uf: pd.DataFrame,
    dim_substancia: pd.DataFrame
) -> pd.DataFrame:
    """
    Gera a tabela fato_cfem a partir da Silver Layer,
    normalizando substâncias e evitando duplicação de municípios por UF.
    """

    # ---------------------------------------------------
    # Normaliza nomes de substâncias
    # ---------------------------------------------------
    cfem_df['substancia_norm'] = cfem_df['substancia'].apply(normalize_text)

    # ---------------------------------------------------
    # Criar tempo_id com base em ano e mês
    # ---------------------------------------------------
    cfem_df = cfem_df.copy()
    cfem_df["tempo_id"] = cfem_df["ano"] * 100 + cfem_df["mes"]

    # Merge com dimensão de tempo (opcional se tempo_id já estiver consistente)
    cfem_df = cfem_df.merge(
        dim_tempo[['tempo_id', 'ano_mes']],
        on='tempo_id',
        how='left'
    )

    # ---------------------------------------------------
    # Merge com dimensão de UF
    # ---------------------------------------------------
    cfem_df = cfem_df.merge(
        dim_uf[['uf_id', 'uf_sigla']],
        left_on='uf',
        right_on='uf_sigla',
        how='left'
    )

    # ---------------------------------------------------
    # Merge com dimensão de município
    # ---------------------------------------------------
    cfem_df = cfem_df.merge(
        dim_municipio[['municipio_id', 'municipio_nome', 'uf_sigla']],
        left_on=['municipio', 'uf'],
        right_on=['municipio_nome', 'uf_sigla'],
        how='left'
    )

    # ---------------------------------------------------
    # Merge com dimensão de substância
    # ---------------------------------------------------
    cfem_df = cfem_df.merge(
        dim_substancia,
        left_on='substancia_norm',
        right_on='substancia_nome',
        how='left'
    )

    # ---------------------------------------------------
    # Seleção e renomeação das colunas de fato
    # ---------------------------------------------------
    fato_cfem = cfem_df[[
        'tempo_id', 'uf_id', 'municipio_id', 'substancia_id',
        'quantidade_comercializada', 'valor_recolhido', 'tipo_pf_pj', 'unidade_medida'
    ]].copy()

    fato_cfem.rename(columns={
        'quantidade_comercializada': 'quantidade',
        'valor_recolhido': 'valor_rs'
    }, inplace=True)

    # Preencher valores ausentes
    fato_cfem['quantidade'] = fato_cfem['quantidade'].fillna(0)
    fato_cfem['valor_rs'] = fato_cfem['valor_rs'].fillna(0)

    # ---------------------------------------------------
    # Agrupar por chaves (caso queira consolidar múltiplos registros por mês/município/substância)
    # ---------------------------------------------------
    fato_cfem = fato_cfem.groupby(
        ['tempo_id', 'uf_id', 'municipio_id', 'substancia_id', 'tipo_pf_pj', 'unidade_medida'],
        as_index=False
    ).sum(numeric_only=True)

    return fato_cfem