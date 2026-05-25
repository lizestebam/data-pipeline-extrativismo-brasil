import pandas as pd
from io import BytesIO
import unicodedata

def bronze_to_silver_producao_bruta(data_list):
    """
    Transforma dataset(s) raw de produção mineral bruta (ROM) da ANM
    em formato silver.

    Args:
        data_list: lista de BytesIO ou DataFrames

    Returns:
        DataFrame transformado (silver)
    """
    df_list = []

    # Função para limpar números
    def clean_numeric(series, fill_zero=False):
        s = pd.to_numeric(
            series.astype(str).str.replace(",", ".", regex=False).str.strip(),
            errors="coerce"
        )
        if fill_zero:
            s = s.fillna(0)
        return s.round(2)

    # Função para padronizar strings (remove acentos e espaços)
    def normalize_text(s):
        if pd.isna(s):
            return pd.NA
        s = str(s).strip()
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
        return s.lower()

    # Mapeamento para tipo de movimentação
    mapping = {
        "producao_rom": "producao_rom",
        "contido": "contido",
        "venda": "venda_valor",
        "valor_venda": "venda_valor",
        "transformacao": "transformacao_consumo_mina",
        "valor_transformacao": "transformacao_valor",
        "transferencia": "transferencia_transformacao",
        "valor_transferencia": "transferencia_valor"
    }

    def map_mov(col_name):
        col_name = col_name.lower()
        for k, v in mapping.items():
            if k in col_name:
                return v
        return None

    for data in data_list:
        # Leitura
        if isinstance(data, pd.DataFrame):
            df = data.copy()
            if df.empty:
                continue
        else:
            if hasattr(data, "read"):
                obj_body = data.read()
            else:
                obj_body = data

            if not obj_body or not obj_body.strip():
                continue

            if isinstance(obj_body, str):
                obj_body = obj_body.encode("latin1")

            try:
                df = pd.read_csv(BytesIO(obj_body), encoding="latin1", sep=",", engine="python", on_bad_lines="skip")
            except Exception:
                continue

        # Padroniza nomes de colunas
        df = df.rename(columns={
            "Ano base": "ano",
            "UF": "uf",
            "Classe Substância": "classe_substancia",
            "Substância Mineral": "substancia_mineral",
            "Quantidade Produção - Minério ROM (t)": "quantidade_producao_rom",
            "Quantidade Contido": "quantidade_contido",
            "Quantidade Venda (t)": "quantidade_venda",
            "Valor Venda (R$)": "valor_venda",
            "Quantidade Transformação / Consumo / Utilização (t)": "quantidade_transformacao",
            "Valor Transformação / Consumo / Utilização nesta mina (R$)": "valor_transformacao",
            "Quantidade Transferência para Transformação / Utilização / Consumo (t)": "quantidade_transferencia",
            "Valor Transferência para Transformação / Utilização / Consumo (R$)": "valor_transferencia"
        })

        numeric_cols = [
            "quantidade_producao_rom",
            "quantidade_contido",
            "quantidade_venda",
            "valor_venda",
            "quantidade_transformacao",
            "valor_transformacao",
            "quantidade_transferencia",
            "valor_transferencia"
        ]
        str_cols = ["uf", "classe_substancia", "substancia_mineral"]

        # Limpeza
        for col in numeric_cols:
            if col in df.columns:
                df[col] = clean_numeric(df[col])  # Não força zeros
        for col in str_cols:
            if col in df.columns:
                df[col] = df[col].apply(normalize_text)

        # padronizacao UF
        if "uf" in df.columns:
            df["uf"] = df["uf"].str.upper()
            
        # Transformar para long
        id_vars = ["ano", "uf", "classe_substancia", "substancia_mineral"]
        df_long = pd.melt(
            df,
            id_vars=id_vars,
            value_vars=[c for c in numeric_cols if c in df.columns],
            var_name="tipo_movimentacao_temp",
            value_name="valor_rs"
        )
        df_long["tipo_movimentacao"] = df_long["tipo_movimentacao_temp"].apply(map_mov)
        df_long = df_long.drop(columns=["tipo_movimentacao_temp"])

        df_list.append(df_long)

    if not df_list:
        return pd.DataFrame()

    # Concatena e cria ID global
    df_all = pd.concat(df_list, ignore_index=True)
    df_all.reset_index(inplace=True)
    df_all.rename(columns={"index": "id"}, inplace=True)
    df_all["id"] = df_all["id"] + 1

    return df_all