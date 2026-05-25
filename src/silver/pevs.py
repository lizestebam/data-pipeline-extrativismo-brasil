import pandas as pd
from io import BytesIO

# Dicionário de estados para sigla
estado_para_uf = {
    "ACRE": "AC", "ALAGOAS": "AL", "AMAPÁ": "AP", "AMAPA": "AP",
    "AMAZONAS": "AM", "BAHIA": "BA", "CEARÁ": "CE", "CEARA": "CE",
    "DISTRITO FEDERAL": "DF", "ESPÍRITO SANTO": "ES", "ESPIRITO SANTO": "ES",
    "GOIÁS": "GO", "GOIAS": "GO", "MARANHÃO": "MA", "MARANHAO": "MA",
    "MATO GROSSO": "MT", "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG",
    "PARÁ": "PA", "PARA": "PA", "PARAÍBA": "PB", "PARAIBA": "PB",
    "PARANÁ": "PR", "PARANA": "PR", "PERNAMBUCO": "PE",
    "PIAUÍ": "PI", "PIAUI": "PI", "RIO DE JANEIRO": "RJ",
    "RIO GRANDE DO NORTE": "RN", "RIO GRANDE DO SUL": "RS",
    "RONDÔNIA": "RO", "RONDONIA": "RO", "RORAIMA": "RR",
    "SANTA CATARINA": "SC", "SÃO PAULO": "SP", "SAO PAULO": "SP",
    "SERGIPE": "SE", "TOCANTINS": "TO"
}

def bronze_to_silver_pevs(data_list):
    """
    Processa dados PEVS: limpa tipos, formata moedas/quantidades e dropa colunas nulas.
    """
    df_list = []

    for data in data_list:
        if not isinstance(data, pd.DataFrame):
            if hasattr(data, "read"):
                obj_body = data.read()
            else:
                obj_body = data

            if not obj_body or (isinstance(obj_body, (str, bytes)) and not obj_body.strip()):
                continue

            try:
                enc = "utf-8"
                _ = obj_body.decode(enc)
            except UnicodeDecodeError:
                enc = "latin1"

            try:
                df = pd.read_csv(
                    BytesIO(obj_body if isinstance(obj_body, bytes) else obj_body.encode(enc)),
                    sep=";",
                    engine="python",
                    on_bad_lines="skip",
                    encoding=enc
                )
            except Exception:
                continue
        else:
            df = data.copy()

        if df.empty:
            continue

        # 1. Normalização de Cabeçalhos
        df.columns = [col.lower().strip() for col in df.columns]

        # 2. Tratamento de Datas (Gera ano_dt e limpa a coluna ano)
        if 'ano' in df.columns:
            anos_limpos = df['ano'].astype(str).str.extract(r'(\d{4})')[0]
            df["ano_dt"] = pd.to_datetime(anos_limpos, errors="coerce", format="%Y")
            df["ano_ajuste"] = df["ano_dt"]
            df["ano"] = pd.to_numeric(anos_limpos, errors="coerce").astype("Int64")

        # 3. Limpeza Numérica (Correção para padrão BR: 1.234,56)
        numeric_cols = ["qtd_produzida", "producao_valor_orig_mil_reais", "producao_valor_corrig_mil_reais", "indice_aplicado"]
        for col in numeric_cols:
            if col in df.columns:
                val = df[col].astype(str).str.strip()
                # Remove ponto de milhar apenas se houver vírgula decimal
                val = val.apply(lambda x: x.replace('.', '') if ',' in x else x)
                val = val.str.replace(',', '.', regex=False)
                df[col] = pd.to_numeric(val, errors="coerce")

        # 4. Limpeza de Strings
        str_cols = [
            "produto", "categoria_produto", "tipo_produto", "uf", "uso", 
            "tipo_floresta", "parte_da_planta", "especie_florestal", 
            "cod_uso", "cod_produto_unidade_medida", "unidade_medida_orig"
        ]
        
        for col in str_cols:
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace(['nan', 'None', 'NaN', 'null', '0.0', '0'], None)
                )

        # 5. Padronização de UFs
        if "uf" in df.columns:
            df["uf"] = df["uf"].str.upper().replace(estado_para_uf)

        df_list.append(df)

    if not df_list:
        return pd.DataFrame()

    # 6. Consolidação e Remoção de Colunas Vazias
    df_all = pd.concat(df_list, ignore_index=True)
    
    # Dropa tipo_prod_flor e qualquer outra 100% nula
    df_all = df_all.dropna(axis=1, how='all')

    # 7. ID Sequencial
    df_all.reset_index(drop=True, inplace=True)
    df_all.insert(0, 'id', df_all.index + 1)

    return df_all