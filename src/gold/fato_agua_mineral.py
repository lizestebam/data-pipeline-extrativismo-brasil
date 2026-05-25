def silver_to_gold_fato_agua_mineral(agua_df, dim_tempo, dim_uf, dim_substancia):
    # Mapear substancia_id para 'AGUA MINERAL'
    substancia_id = dim_substancia.loc[
        dim_substancia['substancia_nome'] == 'AGUA MINERAL', 'substancia_id'
    ].values[0]

    # Join com dim_tempo
    df = agua_df.merge(dim_tempo[['ano', 'tempo_id']], on='ano', how='left')

    # Join com dim_uf
    df = df.merge(dim_uf[['uf_sigla', 'uf_id']], left_on='uf', right_on='uf_sigla', how='left')

    # Adicionar substancia_id
    df['substancia_id'] = substancia_id

    # Selecionar e renomear colunas da fato
    fato_df = df[['tempo_id', 'uf_id', 'substancia_id', 'embalagem', 'quantidade_litros', 'valor_rs']]

    return fato_df