import pandas as pd
from io import BytesIO

# Dicionário de padronização de UFs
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

def bronze_to_silver_concessoes_volume_emprego(data_list):
    """
    Transforma dados raw de concessões (Volume e Emprego) para Silver.
    Corrige desalinhamento de colunas, limpa resumos e trata números padrão BR.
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

            # Encoding latin1 é comum em arquivos do governo/SFB
            if isinstance(obj_body, str):
                obj_body = obj_body.encode("latin1")

            try:
                df = pd.read_csv(
                    BytesIO(obj_body),
                    encoding="latin1",
                    sep=";",
                    engine="python",
                    on_bad_lines="skip"
                )
            except Exception:
                continue
        else:
            df = data.copy()

        if df.empty:
            continue

        # 1. Normalização de Cabeçalhos
        df.columns = [col.strip() for col in df.columns]

        # 2. Renomeação Robusta
        rename_map = {
            "Flona/UF": "flona_uf",
            "Flona": "flona",
            "Unidade da Federação": "uf",
            "Ano": "ano",
            "Volume (m³)": "volume_m3",
            "Volume": "volume_m3",
            "Emprego": "emprego",
            "Empregos": "emprego"
        }
        df = df.rename(columns=rename_map)

        # 3. Tratamento de Colunas Combinadas (Ex: JAMARI / RO)
        if "flona_uf" in df.columns:
            split_data = df["flona_uf"].astype(str).str.split("/", expand=True)
            df["flona"] = split_data[0].str.strip()
            if split_data.shape[1] > 1:
                df["uf"] = split_data[1].str.strip()
            df = df.drop(columns=["flona_uf"])

        # 4. Limpeza de Linhas de Metadados/Resumo
        if "flona" in df.columns:
            # Remove linhas que contêm "Total", "Média" ou avisos de "Fonte"
            mask_limpeza = df["flona"].astype(str).str.contains("Total|Média|Fonte|Nota", case=False, na=False)
            df = df[~mask_limpeza]

        # 5. Padronização de Texto (UF e FLONA)
        if "uf" in df.columns:
            df["uf"] = df["uf"].astype(str).str.upper().str.strip().replace(estado_para_uf)
        
        if "flona" in df.columns:
            df["flona"] = df["flona"].astype(str).str.upper().str.strip()

        # 6. Conversão Numérica Corrigida
        for col in ["volume_m3", "emprego", "ano"]:
            if col in df.columns:
                val = df[col].astype(str).str.strip()
                
                # Regra: Se tem vírgula, o ponto é milhar (1.234,56 -> 1234.56)
                # Regra: Se NÃO tem vírgula mas tem ponto, o ponto é milhar (1.234 -> 1234)
                val = val.apply(lambda x: x.replace('.', '') if ',' in x else x)
                val = val.apply(lambda x: x.replace('.', '') if '.' in x and ',' not in x else x)
                val = val.str.replace(',', '.', regex=False)
                
                # Extrai apenas a parte numérica (remove "m3" ou outros textos residuais)
                val = val.str.extract(r'(\d+\.?\d*)')[0]
                
                df[col] = pd.to_numeric(val, errors="coerce")

        # 7. Filtro de sanidade: Remove linhas sem dados numéricos essenciais
        df = df.dropna(subset=["volume_m3", "emprego", "ano"], how="all")

        df_list.append(df)

    if not df_list:
        return pd.DataFrame()

    # Consolidação Final
    df_all = pd.concat(df_list, ignore_index=True)
    
    # Padronização de Tipos Finais
    if "ano" in df_all.columns:
        df_all["ano"] = df_all["ano"].astype("Int64")
        
    # Limpeza de nulos em strings que viraram "NAN" ou "NONE"
    for col in ["uf", "flona"]:
        if col in df_all.columns:
            df_all[col] = df_all[col].replace(['NAN', 'NONE', 'nan', 'None', '<NA>'], None)

    # 8. ID Global
    df_all.reset_index(drop=True, inplace=True)
    df_all.insert(0, 'id', df_all.index + 1)

    return df_all