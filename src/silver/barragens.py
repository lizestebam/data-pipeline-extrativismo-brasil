import pandas as pd
import numpy as np
import re
import unicodedata

def dms_to_decimal(coord: str) -> float:
    """Converte coordenadas no formato DMS (-20°06'36.810'') para decimal."""
    if pd.isna(coord):
        return np.nan
    pattern = r"(-?\d+)°(\d+)'([\d\.]+)"
    match = re.search(pattern, str(coord))
    if not match:
        return np.nan
    degrees, minutes, seconds = map(float, match.groups())
    decimal = abs(degrees) + minutes / 60 + seconds / 3600
    return -decimal if degrees < 0 else decimal

def remove_acentos(texto: str) -> str:
    """Remove acentos de strings."""
    if pd.isna(texto):
        return texto
    return ''.join(c for c in unicodedata.normalize('NFKD', texto) if not unicodedata.combining(c))

def bronze_to_silver_barragens(data_list: list) -> pd.DataFrame:
    """
    Transforma dataset(s) raw de barragens em formato silver.
    Mantém apenas colunas relevantes para análise intermediária.
    """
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

    # Padronização de nomes das colunas
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .map(remove_acentos)
        .str.replace(" ", "_", regex=False)
        .str.replace(r"[()/%]", "", regex=True)
    )

    if "id" in df.columns:
        df = df.rename(columns={"id": "barragem_id"})

    # Valores padronizados
    df.replace([
        "Não se aplica a esse tipo de barragem",
        "Não se aplica"
    ], np.nan, inplace=True)

    # Conversão de coordenadas
    for col in ["latitude", "longitude"]:
        if col in df.columns:
            df[f"{col}_decimal"] = df[col].apply(dms_to_decimal)

    # Datas principais (construção e operação)
    date_columns = [
        "data_de_inicio_de_construcao",
        "data_de_inicio_de_operacao"
    ]
    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=True)

    # Colunas numéricas essenciais
    numeric_columns = [
        "altura_maxima_atual_m",
        "comprimento_atual_da_crista_m",
        "volume_atual_do_reservatorio_m3",
        "capacidade_total_do_reservatorio_m3",
        "numero_de_pessoas_possivelmente_afetadas_a_jusante"
    ]
    for col in numeric_columns:
        if col in df.columns:
            df[col] = (
                df[col].astype(str)
                .str.replace(",", ".", regex=False)
                .str.replace(" ", "", regex=False)
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Padronização final de strings
    str_cols = df.select_dtypes(include="object").columns
    for col in str_cols:
        df[col] = df[col].str.strip()

    # Mantém classe de risco se existir
    if "classe_de_risco" in df.columns:
        df["classe_de_risco"] = df["classe_de_risco"].str.upper().str.strip()

    # Seleção final de colunas relevantes para silver
    silver_columns = [
        "barragem_id",
        "nome",
        "municipio",
        "uf",
        "latitude_decimal",
        "longitude_decimal",
        "altura_maxima_atual_m",
        "comprimento_atual_da_crista_m",
        "volume_atual_do_reservatorio_m3",
        "capacidade_total_do_reservatorio_m3",
        "numero_de_pessoas_possivelmente_afetadas_a_jusante",
        "classe_de_risco",
        "data_de_inicio_de_construcao",
        "data_de_inicio_de_operacao"
    ]
    df = df[[col for col in silver_columns if col in df.columns]]

    return df