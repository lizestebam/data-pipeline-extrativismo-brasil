import unicodedata

def normalize_string(s):
    return (unicodedata.normalize('NFKD', str(s))
                        .encode('ascii', errors='ignore')
                        .decode('utf-8')
                        .strip()
                        .upper()
                        .replace('-', ' ')
                        .replace('(', '')
                        .replace(')', ''))

def silver_to_gold_fato_area_florestal(cnfp_df, dim_tempo, dim_uf, dim_municipio, dim_floresta_publica):

    # -----------------------------
    # NORMALIZAÇÕES
    # -----------------------------
    cnfp_df['municipio'] = cnfp_df['municipio'].apply(normalize_string)

    # Criar coluna ano para join com dim_tempo
    cnfp_df['ano'] = cnfp_df['anocriacao'].dt.year

    # -----------------------------
    # JOIN COM DIMENSÕES
    # -----------------------------

    # tempo
    df = cnfp_df.merge(
        dim_tempo[['ano', 'tempo_id']],
        on='ano',
        how='left'
    )

    # uf
    df = df.merge(
        dim_uf[['uf_sigla', 'uf_id']],
        left_on='uf',
        right_on='uf_sigla',
        how='left'
    )

    # municipio
    df = df.merge(
        dim_municipio[['municipio_id', 'municipio_nome', 'uf_id']],
        left_on=['municipio', 'uf_id'],
        right_on=['municipio_nome', 'uf_id'],
        how='left'
    )

    # floresta pública (dimensão nova)
    df = df.merge(
        dim_floresta_publica[['floresta_publica_id']],
        left_on='id',
        right_on='floresta_publica_id',
        how='left'
    )

    # -----------------------------
    # SELEÇÃO DE COLUNAS DA FATO
    # -----------------------------
    fato_df = df[[
        'tempo_id',
        'uf_id',
        'municipio_id',
        'floresta_publica_id',
        'perimetro',
        'area_ha'
    ]]

    # -----------------------------
    # RENOMEAR MEDIDAS
    # -----------------------------
    fato_df = fato_df.rename(columns={
        'area_ha': 'area',
        'perimetro': 'perimetro_m'
    })

    # -----------------------------
    # TRATAMENTO DE NULOS
    # -----------------------------

    # chaves substituem null por -1
    for col in ['tempo_id', 'municipio_id']:
        fato_df[col] = fato_df[col].fillna(-1).astype(int)

    fato_df['uf_id'] = fato_df['uf_id'].astype(int)
    fato_df['floresta_publica_id'] = fato_df['floresta_publica_id'].astype(int)

    return fato_df