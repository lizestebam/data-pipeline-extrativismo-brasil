import pandas as pd
import unicodedata

def bronze_to_silver_agua_mineral_producao(data_list):
    """
    Transforma dataset(s) raw de produção de água mineral em formato silver.

    Args:
        data_list: lista de BytesIO ou DataFrames já lidos do MinIO

    Returns:
        DataFrame transformado (silver)
    """

    # Função para normalizar strings (remover acentos, espaços e deixar minúsculas)
    def normalize_text(s):
        if pd.isna(s):
            return pd.NA
        s = str(s).strip()
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
        return s.lower()

    # Lista para armazenar DataFrames
    df_list = []

    for data in data_list:
        if isinstance(data, pd.DataFrame):
            df_list.append(data.copy())
        else:
            data.seek(0)
            df_list.append(pd.read_csv(data, encoding="latin1", sep=",", on_bad_lines="skip"))

    if not df_list:
        return pd.DataFrame()

    df = pd.concat(df_list, ignore_index=True)

    # Normaliza nomes de colunas
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace(r"[()/$]", "", regex=True)
        .map(normalize_text)
    )

    # Renomeia ano_base para ano
    if "ano_base" in df.columns:
        df = df.rename(columns={"ano_base": "ano"})

    # Identifica colunas de quantidade e valor
    quantidade_cols = [c for c in df.columns if "quantidade" in c]
    valor_cols = [c for c in df.columns if "valor" in c]

    # Função de limpeza numérica
    def clean_numeric(col):
        return pd.to_numeric(
            col.astype(str).str.replace(",", ".").str.replace(" ", ""),
            errors="coerce"
        )

    for col in quantidade_cols + valor_cols:
        if col in df.columns:
            df[col] = clean_numeric(df[col])

    # Transformação para formato longo
    df_quant = df.melt(
        id_vars=["ano", "uf"],
        value_vars=quantidade_cols,
        var_name="embalagem",
        value_name="quantidade_litros"
    )

    df_valor = df.melt(
        id_vars=["ano", "uf"],
        value_vars=valor_cols,
        var_name="embalagem_valor",
        value_name="valor_rs"
    )

    # Padroniza nomes das embalagens
    df_quant["embalagem"] = df_quant["embalagem"].str.replace("quantidade_litros_", "", regex=False).map(normalize_text)
    df_valor["embalagem_valor"] = df_valor["embalagem_valor"].str.replace("valor_r_", "", regex=False).map(normalize_text)

    # Merge quantidade + valor
    df_silver = pd.merge(
        df_quant,
        df_valor,
        left_on=["ano", "uf", "embalagem"],
        right_on=["ano", "uf", "embalagem_valor"],
        how="left"
    ).drop(columns=["embalagem_valor"])

    # Padronização final de strings
    df_silver["uf"] = df_silver["uf"].map(normalize_text).str.upper()
    df_silver["embalagem"] = df_silver["embalagem"].map(normalize_text)

    # Tratamento de outliers (opcional, usando percentis 1%-99%)
    for col in ["quantidade_litros", "valor_rs"]:
        if col in df_silver.columns:
            q_low = df_silver[col].quantile(0.01)
            q_high = df_silver[col].quantile(0.99)
            df_silver[col] = df_silver[col].clip(lower=q_low, upper=q_high)

    return df_silver