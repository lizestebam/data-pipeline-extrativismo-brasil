def silver_to_gold_fato_concessoes(volume_emprego_df, areas_concessao_df, dim_tempo, dim_uf):
    # -----------------------------
    # Tratar nulos
    # -----------------------------
    volume_emprego_df['emprego'] = volume_emprego_df['emprego'].fillna(-1).astype(int)
    
    # -----------------------------
    # Join com dim_tempo pelo ano
    # -----------------------------
    df = volume_emprego_df.merge(dim_tempo[['ano', 'tempo_id']], left_on='ano', right_on='ano', how='left')
    
    # Join com dim_uf
    df = df.merge(dim_uf[['uf_sigla', 'uf_id']], left_on='uf', right_on='uf_sigla', how='left')
    
    # -----------------------------
    # Join com areas_concessao pelo nome da flona + uf
    # -----------------------------
    df = df.merge(areas_concessao_df[['uf', 'flona', 'id', 'nome_area', 'concessionario', 'data_contrato', 'ano_contrato', 'area_ha']],
                  left_on=['uf', 'flona'],
                  right_on=['uf', 'flona'],
                  how='left',
                  suffixes=('', '_area'))
    
    # -----------------------------
    # Selecionar e renomear colunas para fato
    # -----------------------------
    fato_df = df[['tempo_id', 'uf_id', 'id', 'flona', 'nome_area', 'concessionario', 'volume_m3', 'emprego', 'area_ha']]
    
    fato_df = fato_df.rename(columns={
        'id': 'concessao_id',
        'area_ha': 'area_concessao'
    })
    
    # Preencher strings nulas com ''
    for col in ['flona', 'nome_area', 'concessionario']:
        fato_df[col] = fato_df[col].fillna('')
    
    # Preencher IDs nulos com -1
    fato_df['concessao_id'] = fato_df['concessao_id'].fillna(-1).astype(int)
    
    return fato_df