"""
Sonda inicial do CSV IPTU: testa combinacoes de separador (`;`, `,`) e
encoding (`latin1`, `utf-8`) para identificar o formato correto antes
de qualquer processamento pesado. Le apenas 5 linhas.

Uso: python inspect_iptu.py
Saida: print no console com a primeira leitura bem-sucedida.
Resultado esperado nesta base: sep=';' + encoding='latin1' (padrao PMSP).
"""
import pandas as pd

file_path = 'dados_brutos/iptu/IPTU_2025.csv'

try:
    # Try reading with default settings first, reading only a few rows
    df = pd.read_csv(file_path, nrows=5, sep=';', encoding='latin1') # Common for BR govt data
    print("Successfully read with sep=';' and encoding='latin1'")
    print("Columns:", df.columns.tolist())
    print("First row:", df.iloc[0].to_dict())
except Exception as e:
    print(f"Failed with sep=';' and latin1: {e}")
    try:
        df = pd.read_csv(file_path, nrows=5, sep=';', encoding='utf-8')
        print("Successfully read with sep=';' and encoding='utf-8'")
        print("Columns:", df.columns.tolist())
    except Exception as e2:
        print(f"Failed with sep=';' and utf-8: {e2}")
        try:
            df = pd.read_csv(file_path, nrows=5, sep=',', encoding='utf-8')
            print("Successfully read with sep=',' and encoding='utf-8'")
            print("Columns:", df.columns.tolist())
        except Exception as e3:
            print(f"All attempts failed. Last error: {e3}")
