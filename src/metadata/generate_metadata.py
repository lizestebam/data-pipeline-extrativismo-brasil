import pandas as pd


def extract_column_stats(df: pd.DataFrame) -> list:
    """
    Extrai estatísticas básicas de cada coluna de um DataFrame.

    Retorna uma lista de dicionários contendo:
    - nome da coluna
    - tipo
    - quantidade de valores nulos
    - min e max para colunas numéricas
    """

    columns_metadata = []

    for col in df.columns:

        column_info = {
            "coluna": col,
            "tipo": str(df[col].dtype),
            "nulos": int(df[col].isnull().sum())
        }

        # Estatísticas adicionais para colunas numéricas
        if pd.api.types.is_numeric_dtype(df[col]):
            column_info["min"] = float(df[col].min())
            column_info["max"] = float(df[col].max())

        columns_metadata.append(column_info)

    return columns_metadata


def generate_table_metadata(
    df: pd.DataFrame,
    table_name: str,
    layer: str
) -> pd.DataFrame:
    """
    Gera metadados de uma tabela específica.

    Parâmetros
    ----------
    df : pd.DataFrame
        DataFrame da tabela analisada
    table_name : str
        Nome da tabela
    layer : str
        Camada do data lake (bronze, silver ou gold)

    Retorna
    -------
    pd.DataFrame
        DataFrame contendo metadata da tabela
    """

    row_count = len(df)

    columns_metadata = extract_column_stats(df)

    metadata_rows = []

    for col_meta in columns_metadata:

        metadata_rows.append({
            "layer": layer,
            "tabela": table_name,
            "coluna": col_meta["coluna"],
            "tipo": col_meta["tipo"],
            "row_count": row_count,
            "nulos": col_meta["nulos"],
            "min": col_meta.get("min"),
            "max": col_meta.get("max")
        })

    return pd.DataFrame(metadata_rows)


def metadata_from_dataframe(
    df: pd.DataFrame,
    table_name: str,
    layer: str
) -> pd.DataFrame:
    """
    Interface principal para gerar metadata de uma tabela.

    Exemplo de uso
    --------------
    metadata = metadata_from_dataframe(
        df=fato_mineracao,
        table_name="fato_mineracao",
        layer="gold"
    )
    """

    metadata_df = generate_table_metadata(
        df=df,
        table_name=table_name,
        layer=layer
    )

    return metadata_df