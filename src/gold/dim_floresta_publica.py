import pandas as pd
import unicodedata

def normalize_string(s):
    if pd.isna(s):
        return s
    return (unicodedata.normalize('NFKD', str(s))
            .encode('ascii', errors='ignore')
            .decode('utf-8')
            .strip()
            .upper()
            .replace('-', ' ')
            .replace('(', '')
            .replace(')', '')
    )

def silver_to_gold_dim_floresta_publica(cnfp_df: pd.DataFrame) -> pd.DataFrame:
    """
    Gera a dimensão Floresta Pública a partir do dataset CNFP da Silver Layer.

    Args:
        cnfp_df: DataFrame da Silver Layer contendo informações das florestas públicas.

    Returns:
        DataFrame da dimensão Floresta Pública (Gold)
    """

    # =============================
    # SELEÇÃO DE COLUNAS
    # =============================
    df = cnfp_df[[
        "id",
        "codigo",
        "nome",
        "categoria",
        "protecao",
        "tipo",
        "governo",
        "comunitari",
        "classe",
        "orgao",
        "sobreposic",
        "atolegal",
        "estagio",
        "bioma",
        "observacao"
    ]].drop_duplicates(subset=["id"]).copy()

    # =============================
    # NORMALIZAÇÃO DE STRINGS
    # =============================
    string_cols = [
        "nome",
        "categoria",
        "protecao",
        "tipo",
        "governo",
        "comunitari",
        "classe",
        "orgao",
        "sobreposic",
        "atolegal",
        "estagio",
        "bioma"
    ]

    for col in string_cols:
        df[col] = df[col].apply(normalize_string)

    # =============================
    # TRATAMENTO DE NULOS
    # =============================
    categorical_cols = [
        "categoria",
        "protecao",
        "tipo",
        "governo",
        "comunitari",
        "classe",
        "orgao",
        "sobreposic",
        "atolegal",
        "estagio",
        "bioma"
    ]

    for col in categorical_cols:
        df[col] = df[col].fillna("DESCONHECIDO")

    df["observacao"] = df["observacao"].fillna("")

    # =============================
    # RENOMEAR COLUNAS
    # =============================
    df = df.rename(columns={
        "id": "floresta_publica_id",
        "bioma": "bioma_norm",
        "categoria": "categoria_norm"
    })

    # =============================
    # ORGANIZAÇÃO FINAL
    # =============================
    df = df[[
        "floresta_publica_id",
        "codigo",
        "nome",
        "categoria_norm",
        "protecao",
        "tipo",
        "governo",
        "comunitari",
        "classe",
        "orgao",
        "sobreposic",
        "atolegal",
        "estagio",
        "bioma_norm",
        "observacao"
    ]].sort_values("floresta_publica_id").reset_index(drop=True)

    df["floresta_publica_id"] = df["floresta_publica_id"].astype("int64")

    return df