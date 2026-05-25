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

def silver_to_gold_fato_cultivos_florestais(pevs_df, dim_tempo, dim_uf, dim_producao_florestal):
    # Normalizar nomes de produto no pevs_df
    pevs_df['produto_norm'] = pevs_df['produto'].apply(normalize_string)
    dim_producao_florestal['produto_norm'] = dim_producao_florestal['produto']

    # Join com dim_tempo
    df = pevs_df.merge(dim_tempo[['ano', 'tempo_id']], on='ano', how='left')

    # Join com dim_uf
    df = df.merge(dim_uf[['uf_sigla', 'uf_id']], left_on='uf', right_on='uf_sigla', how='left')

    # Join com dim_producao_florestal usando produto normalizado
    df = df.merge(dim_producao_florestal[['id_dim', 'produto_norm']],
                  left_on='produto_norm', right_on='produto_norm', how='left')

    # Selecionar e renomear colunas para fato
    fato_df = df[['tempo_id', 'uf_id', 'id_dim', 'qtd_produzida', 'producao_valor_corrig_mil_reais']]

    # Renomear colunas
    fato_df = fato_df.rename(columns={
        'id_dim': 'producao_florestal_id',
        'qtd_produzida': 'quantidade',
        'producao_valor_corrig_mil_reais': 'valor_rs'
    })

    return fato_df