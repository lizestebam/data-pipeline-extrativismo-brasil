import pandas as pd
from io import BytesIO
import re

def bronze_to_silver_cnfp(data_list, expected_cols=22):
    """
    Transforma datasets raw de CNFP em formato silver.
    Corrige Encoding (UTF-8-SIG), remove BOM e limpa caracteres invisíveis.
    """
    df_list = []

    for idx, data in enumerate(data_list):
        # 1. Leitura do dado
        if not isinstance(data, pd.DataFrame):
            if hasattr(data, "read"):
                obj_body = data.read()
            else:
                obj_body = data

            if not obj_body or (isinstance(obj_body, (str, bytes)) and not obj_body.strip()):
                continue

            # --- CORREÇÃO DEFINITIVA DE ENCODING ---
            # 'utf-8-sig' é a chave aqui: ele remove o BOM (ï»¿) e trata os acentos
            try:
                # Se for string, tentamos garantir que seja tratada como bytes para o read_csv
                content = obj_body if isinstance(obj_body, bytes) else obj_body.encode("utf-8")
                df = pd.read_csv(
                    BytesIO(content),
                    sep=";",
                    quotechar='"',
                    engine="python",
                    on_bad_lines="skip",
                    encoding="utf-8-sig" 
                )
                
                # Validação: se o nome ainda contém 'Ã', forçamos latin1
                if df.empty or df['nome'].astype(str).str.contains('Ã').sum() > (len(df) * 0.5):
                    raise UnicodeDecodeError("utf-8", b"", 0, 1, "Artefatos detectados")
            except:
                df = pd.read_csv(
                    BytesIO(obj_body if isinstance(obj_body, bytes) else obj_body.encode("latin1")),
                    sep=";",
                    quotechar='"',
                    engine="python",
                    on_bad_lines="skip",
                    encoding="latin1"
                )
        else:
            df = data.copy()
            if df.empty:
                continue

        # --- LIMPEZA DE CABEÇALHOS ---
        # Remove o BOM caso ele tenha passado e normaliza espaços
        df.columns = [col.replace('ï»¿', '').strip().lower() for col in df.columns]

        # 2. Padronização de nomes de colunas
        rename_map = {
            "shape_leng": "perimetro", 
            "shape_area": "area",
            "area_ha": "area_ha"
        }
        df = df.rename(columns=rename_map)

        # 3. Limpeza de strings (Tratando os campos "vazios" da amostra)
        str_cols = df.select_dtypes(include=['object']).columns
        for col in str_cols:
            df[col] = (
                df[col].astype(str)
                # Remove quebras de linha, tabs e espaços múltiplos (causadores do erro na amostra)
                .str.replace(r'[\r\n\t]+', ' ', regex=True)
                .str.strip()
                # Substitui strings vazias ou "fantasmas" por None real
                .replace(['nan', 'None', 'NaN', 'null', '', ' '], None)
            )

        # 4. Tratamento Robusto de Data (anocriacao)
        if "anocriacao" in df.columns:
            # Extrai apenas os 4 dígitos do ano, removendo .0 de floats
            df["anocriacao"] = (
                df["anocriacao"]
                .astype(str)
                .str.extract(r'(\d{4})')[0]
            )
            df["anocriacao"] = pd.to_datetime(df["anocriacao"], errors="coerce", format="%Y")

        # 5. Limpeza de valores numéricos
        numeric_cols = ["perimetro", "area", "area_ha", "geocodigo"]
        for col in numeric_cols:
            if col in df.columns:
                # Remove pontos de milhar (se houver) e troca vírgula por ponto
                val = df[col].astype(str).str.strip()
                val = val.apply(lambda x: x.replace('.', '') if ',' in x else x)
                val = val.str.replace(',', '.', regex=False)
                df[col] = pd.to_numeric(val, errors="coerce")

        df_list.append(df)

    if not df_list:
        return pd.DataFrame()

    # 6. Consolidação Final
    df_all = pd.concat(df_list, ignore_index=True)

    # Criação de ID único global (Inicia em 1)
    df_all.reset_index(drop=True, inplace=True)
    df_all.insert(0, 'id', df_all.index + 1)

    return df_all