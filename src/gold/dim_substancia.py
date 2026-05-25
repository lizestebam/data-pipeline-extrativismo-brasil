import pandas as pd
import unicodedata

def silver_to_gold_dim_substancia(cfem_df: pd.DataFrame, pb_df: pd.DataFrame, pbene_df: pd.DataFrame) -> pd.DataFrame:
    """
    Gera a dimensão Substância a partir dos datasets da Silver Layer,
    removendo duplicidades e padronizando nomes.
    """

    # Coleta substâncias de todos os datasets
    all_substancias = pd.concat([
        cfem_df['substancia'].dropna(),
        pb_df['substancia_mineral'].dropna(),
        pbene_df['substancia_mineral'].dropna()
    ], ignore_index=True)

    # Padroniza nomes
    all_substancias = all_substancias.apply(
        lambda x: unicodedata.normalize('NFKD', str(x))
                          .encode('ascii', errors='ignore')
                          .decode('utf-8')
                          .strip()
                          .upper()
    )

    # --- ALTERAÇÃO: Remoção de prefixos para unificação ---
    termos_remover = [r"^MINERIO DE ", r"^MINERIO ", r"^CONCENTRADO DE "]
    for termo in termos_remover:
        all_substancias = all_substancias.str.replace(termo, "", regex=True)
    
    all_substancias = all_substancias.str.strip()
    # ------------------------------------------------------

    # Remove duplicatas
    all_substancias = all_substancias.drop_duplicates().reset_index(drop=True)

    # Cria DataFrame com ID sequencial
    dim_substancia = pd.DataFrame({
        'substancia_id': range(1, len(all_substancias) + 1),
        'substancia_nome': all_substancias
    })

    # Ordena por nome
    dim_substancia = dim_substancia.sort_values('substancia_nome').reset_index(drop=True)

    return dim_substancia