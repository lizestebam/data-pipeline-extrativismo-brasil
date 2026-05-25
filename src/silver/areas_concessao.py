import pandas as pd
from io import BytesIO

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

def bronze_to_silver_areas_concessao(data_list):
    """
    Transforma dataset(s) raw de concessões florestais em formato silver.
    
    Args:
        data_list: lista de BytesIO ou DataFrames
    
    Returns:
        DataFrame transformado (silver)
    """
    df_list = []

    for data in data_list:
        if not isinstance(data, pd.DataFrame):
            obj_body = data.read() if hasattr(data, "read") else data
            if not obj_body or not obj_body.strip():
                continue
            if isinstance(obj_body, str):
                obj_body = obj_body.encode("latin1")
            try:
                df = pd.read_csv(BytesIO(obj_body), encoding="latin1", sep=";", engine="python", on_bad_lines="skip")
            except Exception:
                continue
        else:
            df = data.copy()
            if df.empty:
                continue

        # Padronização de nomes de colunas
        df = df.rename(columns={
            "Unidade da Federação": "uf",
            "Flona": "flona",
            "Flona/UF": "flona_uf",
            "UMF": "umf",
            "Nome área": "nome_area",
            "Concessionário": "concessionario",
            "Assinatura Contrato": "data_contrato",
            "Ano Assinatura": "ano_contrato",
            " Área (ha) ": "area_ha",
            " Área (ha)": "area_ha",
            "Área (ha)": "area_ha"
        })

        # Separar flona e uf
        if "flona_uf" in df.columns:
            split_cols = df["flona_uf"].astype(str).str.split("/", expand=True)
            if split_cols.shape[1] == 2:
                df["flona"] = df["flona"].fillna(split_cols[0].str.strip())
                df["uf"] = df["uf"].fillna(split_cols[1].str.strip())
                df = df.drop(columns=["flona_uf"])

        # Conversão de data
        if "data_contrato" in df.columns:
            df["data_contrato"] = pd.to_datetime(df["data_contrato"], format="%d/%m/%Y", errors="coerce")

        # Conversão de área
        if "area_ha" in df.columns:
            df["area_ha"] = pd.to_numeric(df["area_ha"].astype(str).str.replace(",", ".", regex=False).str.strip(), errors="coerce")

        # Padronização de strings
        for col in ["flona", "uf", "concessionario", "nome_area"]:
            if col in df.columns:
                df[col] = df[col].astype(str).str.upper().str.strip()

        # Padronização de UFs
        if "uf" in df.columns:
            df["uf"] = df["uf"].replace(estado_para_uf)

        df_list.append(df)

    if not df_list:
        return pd.DataFrame()

    df_all = pd.concat(df_list, ignore_index=True)
    df_all.reset_index(inplace=True)
    df_all.rename(columns={"index": "id"}, inplace=True)
    df_all["id"] = df_all["id"] + 1
    return df_all