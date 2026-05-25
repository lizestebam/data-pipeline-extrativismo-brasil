import pandas as pd
from io import BytesIO

def bronze_to_silver_cfem(data_list):
    """
    Transforma os datasets raw de arrecadação de CFEM em formato silver.
    
    Args:
        data_list: lista de BytesIO (arquivos CSV do MinIO)

    Returns:
        DataFrame transformado (silver)
    """

    def read_data(data):
        if isinstance(data, pd.DataFrame):
            return data.copy()
        elif isinstance(data, BytesIO):
            return pd.read_csv(data, encoding="latin1", sep=",")
        else:
            raise ValueError(f"Tipo de arquivo inválido: {type(data)}")

    def clean_numeric(df, cols):
        """Limpa e converte colunas numéricas."""
        for col in cols:
            if col in df.columns:
                df[col] = (
                    df[col]
                    .astype(str)
                    .str.replace(".", "", regex=False)
                    .str.replace(",", ".", regex=False)
                )
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df

    def clean_string(df, cols, case="upper"):
        """Limpa e padroniza colunas de texto."""
        for col in cols:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].str.upper() if case == "upper" else df[col].str.lower()
        return df

    # -----------------------------
    # Lê e concatena todos os arquivos
    # -----------------------------
    df = pd.concat([read_data(d) for d in data_list], ignore_index=True)

    # -----------------------------
    # Padronização de nomes de colunas
    # -----------------------------
    df = df.rename(columns={
        "Ano": "ano",
        "Mês": "mes",
        "AnoDoProcesso": "ano_processo",
        "Processo": "processo",
        "Tipo_PF_PJ": "tipo_pf_pj",
        "CPF_CNPJ": "cpf_cnpj",
        "Substância": "substancia",
        "UF": "uf",
        "Município": "municipio",
        "QuantidadeComercializada": "quantidade_comercializada",
        "UnidadeDeMedida": "unidade_medida",
        "ValorRecolhido": "valor_recolhido",
        "DataCriacao": "data_criacao"
    })

    # -----------------------------
    # Conversão de ano e mês
    # -----------------------------
    for col in ["ano", "mes"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # -----------------------------
    # Limpeza de valores numéricos
    # -----------------------------
    df = clean_numeric(df, ["quantidade_comercializada", "valor_recolhido", "ano_processo"])

    # Substitui zeros críticos por nulos apenas em ano_processo
    if "ano_processo" in df.columns:
        df.loc[df["ano_processo"] == 0, "ano_processo"] = pd.NA

    # -----------------------------
    # Conversão de datas
    # -----------------------------
    if "data_criacao" in df.columns:
        df["data_criacao"] = pd.to_datetime(df["data_criacao"], errors="coerce", dayfirst=True)

    # -----------------------------
    # Padronização de strings
    # -----------------------------
    df = clean_string(df, ["tipo_pf_pj"], case="lower")
    df = clean_string(df, ["substancia"], case="upper")

    if "substancia" in df.columns:
        # Agora buscamos termos em MAIÚSCULO
        termos_remover = [r"^MINERIO DE ", r"^MINERIO ", r"^CONCENTRADO DE "]
        for termo in termos_remover:
            df["substancia"] = df["substancia"].str.replace(termo, "", regex=True)
        df["substancia"] = df["substancia"].str.strip()

    # -----------------------------
    # Corrigir cpf_cnpj
    # -----------------------------
    if "cpf_cnpj" in df.columns:
        df["cpf_cnpj"] = df["cpf_cnpj"].replace({"nan": pd.NA, "None": pd.NA, "": pd.NA}).astype("string")
        df["cpf_cnpj"] = df["cpf_cnpj"].str.strip()

    # -----------------------------
    # Criar coluna ano_mes
    # -----------------------------
    if "ano" in df.columns and "mes" in df.columns:
        df["ano_mes"] = df["ano"].astype("Int64").astype(str) + "-" + df["mes"].astype("Int64").astype(str).str.zfill(2)

    # -----------------------------
    # Remover duplicatas
    # -----------------------------
    df = df.drop_duplicates()

    return df