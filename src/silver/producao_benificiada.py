import pandas as pd
from io import BytesIO
import unicodedata

def bronze_to_silver_producao_beneficiada(data_list):
    """
    Transforma dataset(s) raw de produção mineral beneficiada da ANM
    em formato silver.
    
    Args:
        data_list: lista de BytesIO ou DataFrames
    
    Returns:
        DataFrame transformado (silver)
    """

    def normalize_text(s):
        if pd.isna(s):
            return pd.NA
        s = str(s).strip()
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
        return s.lower()

    df_list = []

    for data in data_list:
        # Lê CSV se for BytesIO; se for DataFrame, copia
        if not isinstance(data, pd.DataFrame):
            if hasattr(data, "read"):
                obj_body = data.read()
            else:
                obj_body = data

            if not obj_body or not obj_body.strip():
                continue  # arquivo vazio

            if isinstance(obj_body, str):
                obj_body = obj_body.encode("latin1")

            try:
                df = pd.read_csv(
                    BytesIO(obj_body),
                    encoding="latin1",
                    sep=",",
                    engine="python",
                    on_bad_lines="skip"
                )
            except Exception:
                continue  # pula arquivos inválidos
        else:
            df = data.copy()
            if df.empty:
                continue

        # Padronização de nomes de colunas
        df = df.rename(columns={
            "Ano base": "ano",
            "UF": "uf",
            "Classe Substância": "classe_substancia",
            "Substância Mineral": "substancia_mineral",
            "Quantidade Produção": "quantidade_producao",
            "Unidade de Medida - Produção": "unidade_medida",
            "Quantidade Contido": "quantidade_contido",
            "Quantidade Venda": "quantidade_venda",
            "Valor Venda (R$)": "valor_venda",
            "Quantidade Consumo/Utilização na Usina": "quantidade_consumo",
            "Valor Consumo / Utilização na Usina (R$)": "valor_consumo",
            "Quantidade Transferência para Transformação / Utilização / Consumo": "quantidade_transferencia",
            "Valor Transferência para Transformação / Utilização / Consumo (R$)": "valor_transferencia"
        })

        # Limpeza numérica
        numeric_cols = [
            "quantidade_producao",
            "quantidade_contido",
            "quantidade_venda",
            "valor_venda",
            "quantidade_consumo",
            "valor_consumo",
            "quantidade_transferencia",
            "valor_transferencia"
        ]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(
                    df[col].astype(str).str.replace(",", ".", regex=False).str.strip(),
                    errors="coerce"
                ).round(2)

        # Padronização de strings
        str_cols = ["uf", "classe_substancia", "substancia_mineral", "unidade_medida"]
        for col in str_cols:
            if col in df.columns:
                df[col] = df[col].apply(normalize_text)

        if "uf" in df.columns:
            df["uf"] = df["uf"].str.upper()

        # Transformar para long format
        id_vars = ["ano", "uf", "classe_substancia", "substancia_mineral", "unidade_medida"]
        df_long = pd.melt(
            df,
            id_vars=id_vars,
            value_vars=[c for c in numeric_cols if c in df.columns],
            var_name="tipo_movimentacao_temp",
            value_name="valor"
        )

        # Mapeamento via dicionário
        mapping = {
            "producao": "producao",
            "contido": "contido",
            "venda": "venda",
            "valor_venda": "venda_valor",
            "consumo": "consumo_usina",
            "valor_consumo": "consumo_valor",
            "transferencia": "transferencia",
            "valor_transferencia": "transferencia_valor"
        }

        def map_mov(col_name):
            col_name = col_name.lower()
            for k, v in mapping.items():
                if k in col_name:
                    return v
            return None

        df_long["tipo_movimentacao"] = df_long["tipo_movimentacao_temp"].apply(map_mov)
        df_long["valor_rs"] = df_long["valor"]
        df_long = df_long.drop(columns=["tipo_movimentacao_temp", "valor"])

        df_list.append(df_long)

    if not df_list:
        return pd.DataFrame()

    # Concatena todos os DataFrames
    df_all = pd.concat(df_list, ignore_index=True)

    # Criação de ID único global
    df_all.reset_index(inplace=True)
    df_all.rename(columns={"index": "id"}, inplace=True)
    df_all["id"] = df_all["id"] + 1  # começa em 1

    return df_all