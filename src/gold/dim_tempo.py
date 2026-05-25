import pandas as pd

def silver_to_gold_dim_tempo(agua_df: pd.DataFrame, pevs_df: pd.DataFrame, cfem_df: pd.DataFrame) -> pd.DataFrame:
    """
    Gera a dimensão tempo a partir dos datasets da Silver Layer.

    Args:
        agua_df: DataFrame da produção de água mineral (Silver).
        pevs_df: DataFrame PEVS (Silver).
        cfem_df: DataFrame CFEM (Silver).

    Returns:
        DataFrame da dimensão tempo (Gold)
    """

    # Coleta apenas a coluna "ano" de cada dataset
    anos = pd.concat([
        agua_df["ano"],
        pevs_df["ano"],
        cfem_df["ano"]
    ]).dropna().astype("int64")

    # Determina intervalo de anos
    ano_min = anos.min()
    ano_max = anos.max()

    # Gera todos os meses do intervalo
    periodos = pd.period_range(start=f"{ano_min}-01", end=f"{ano_max}-12", freq="M")

    # Cria DataFrame base com ano e mês
    dim_tempo = pd.DataFrame({
        "ano": periodos.year,
        "mes": periodos.month,
    })

    # Colunas derivadas
    dim_tempo["ano_mes"] = periodos.astype(str)   # "YYYY-MM"
    dim_tempo["decada"] = (dim_tempo["ano"] // 10) * 10
    dim_tempo["tempo_id"] = dim_tempo["ano"] * 100 + dim_tempo["mes"]

    # Ordena e remove duplicados
    dim_tempo = dim_tempo[["tempo_id", "ano", "mes", "ano_mes", "decada"]]\
        .sort_values("tempo_id")\
        .drop_duplicates(subset="tempo_id")\
        .reset_index(drop=True)

    return dim_tempo