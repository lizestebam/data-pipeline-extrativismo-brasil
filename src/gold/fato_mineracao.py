import pandas as pd
import unicodedata

def normalize_text(text: str) -> str:
    """Normaliza strings para correspondência com a dimensão de substâncias."""
    return unicodedata.normalize('NFKD', str(text)) \
                      .encode('ascii', errors='ignore') \
                      .decode('utf-8') \
                      .strip() \
                      .upper()

def silver_to_gold_fato_mineracao(
    cfem_df: pd.DataFrame,
    producao_beneficiada_df: pd.DataFrame,
    producao_bruta_df: pd.DataFrame,
    dim_tempo: pd.DataFrame,
    dim_municipio: pd.DataFrame,
    dim_substancia: pd.DataFrame
) -> pd.DataFrame:
    """
    Gera a tabela fato_mineracao a partir da Silver Layer,
    normalizando substâncias e evitando duplicação de municípios por UF.
    Água mineral é excluída daqui.
    """

    # ---------------------------------------------------
    # Normaliza nomes de substâncias
    # ---------------------------------------------------
    cfem_df['substancia_norm'] = cfem_df['substancia'].apply(normalize_text)
    producao_beneficiada_df['substancia_norm'] = producao_beneficiada_df['substancia_mineral'].apply(normalize_text)
    producao_bruta_df['substancia_norm'] = producao_bruta_df['substancia_mineral'].apply(normalize_text)

    # ---------------------------------------------------
    # CFEM
    # ---------------------------------------------------
    cfem = cfem_df.copy()
    cfem["tempo_id"] = cfem["ano"] * 100 + cfem["mes"]
    cfem = cfem.merge(
        dim_substancia,
        left_on="substancia_norm",
        right_on="substancia_nome",
        how="left"
    )
    cfem = cfem.merge(
        dim_municipio,
        left_on=["municipio", "uf"],
        right_on=["municipio_nome", "uf_sigla"],
        how="left"
    )
    cfem_fato = cfem[["tempo_id", "municipio_id", "substancia_id", "quantidade_comercializada", "valor_recolhido"]].copy()
    cfem_fato.rename(columns={
        "quantidade_comercializada": "quantidade",
        "valor_recolhido": "valor_rs"
    }, inplace=True)
    cfem_fato["quantidade"] = cfem_fato["quantidade"].fillna(0)
    cfem_fato["valor_rs"] = cfem_fato["valor_rs"].fillna(0)

    # ---------------------------------------------------
    # Produção beneficiada
    # ---------------------------------------------------
    pb = producao_beneficiada_df.copy()
    pb["mes"] = 1
    pb["tempo_id"] = pb["ano"] * 100 + pb["mes"]
    pb = pb.merge(
        dim_substancia,
        left_on="substancia_norm",
        right_on="substancia_nome",
        how="left"
    )
    pb = pb.merge(
        dim_municipio,
        left_on="uf",
        right_on="uf_sigla",
        how="left"
    )
    pb_fato = pb[["tempo_id", "municipio_id", "substancia_id", "valor_rs"]].copy()
    pb_fato["quantidade"] = 0  # não temos quantidade exata
    pb_fato["valor_rs"] = pb_fato["valor_rs"].fillna(0)

    # ---------------------------------------------------
    # Produção bruta
    # ---------------------------------------------------
    pb2 = producao_bruta_df.copy()
    pb2["mes"] = 1
    pb2["tempo_id"] = pb2["ano"] * 100 + pb2["mes"]
    pb2 = pb2.merge(
        dim_substancia,
        left_on="substancia_norm",
        right_on="substancia_nome",
        how="left"
    )
    pb2 = pb2.merge(
        dim_municipio,
        left_on="uf",
        right_on="uf_sigla",
        how="left"
    )
    pb2_fato = pb2[["tempo_id", "municipio_id", "substancia_id", "valor_rs"]].copy()
    pb2_fato["quantidade"] = 0
    pb2_fato["valor_rs"] = pb2_fato["valor_rs"].fillna(0)

    # ---------------------------------------------------
    # Concatenar todos os fatos de mineração
    # ---------------------------------------------------
    fato_mineracao = pd.concat([cfem_fato, pb_fato, pb2_fato], ignore_index=True)

    # Agrupar por chaves (soma valores)
    fato_mineracao = fato_mineracao.groupby(
        ["tempo_id", "municipio_id", "substancia_id"], as_index=False
    ).sum(numeric_only=True)

    return fato_mineracao