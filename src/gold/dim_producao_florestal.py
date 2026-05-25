import pandas as pd
import unicodedata

def silver_to_gold_dim_producao_florestal(pevs_df: pd.DataFrame) -> pd.DataFrame:
    """
    Gera a dimensão Produção Florestal a partir do dataset PEVS (IBGE).

    Args:
        pevs_df: DataFrame da Silver Layer contendo dados do PEVS (IBGE).

    Returns:
        DataFrame da dimensão Produção Florestal (Gold)
    """

    # Seleciona colunas essenciais e remove duplicados
    df = pevs_df[['produto', 'tipo_produto', 'tipo_floresta', 'parte_da_planta', 'especie_florestal']] \
           .drop_duplicates()

    # Padroniza nomes (remove acentos, espaços, maiúsculas e caracteres extras)
    for col in df.columns:
        df[col] = df[col].apply(
            lambda x: (unicodedata.normalize('NFKD', str(x))
                                  .encode('ascii', errors='ignore')
                                  .decode('utf-8')
                                  .strip()
                                  .upper()
                                  .replace('-', ' ')
                                  .replace('(', '')
                                  .replace(')', ''))
        )

    # Cria ID sequencial
    df['id_dim'] = range(1, len(df) + 1)

    # Organiza colunas com id_dim primeiro
    dim_florestal = df[['id_dim', 'produto', 'tipo_produto', 'tipo_floresta', 'parte_da_planta', 'especie_florestal']] \
                    .sort_values('id_dim') \
                    .reset_index(drop=True)

    return dim_florestal