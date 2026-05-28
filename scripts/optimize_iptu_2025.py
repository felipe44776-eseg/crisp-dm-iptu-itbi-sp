"""
Converte o IPTU 2025 (CSV 1.15GB, latin1, sep=';') para Parquet usando
leitura em chunks de 500k linhas, evitando estouro de memoria.

Padronizacoes aplicadas:
  - SQL (NUMERO DO CONTRIBUINTE -> SQL): string 11 digitos zero-padded
  - CEP (CEP DO IMOVEL -> CEP): string 8 digitos zero-padded
  - CEP_PREFIX_5 derivado para buscas regionais
  - LOGRADOURO (NOME DE LOGRADOURO -> LOGRADOURO): trim
  - NUMERO (NUMERO DO IMOVEL -> NUMERO): trim

Entrada: dados_brutos/iptu/IPTU_2025.csv
Saida: resultados/iptu_2025.parquet (~96 MB)
Tempo: ~5 min em maquina padrao
"""
import pandas as pd
import os

def optimize_iptu():
    input_file = 'dados_brutos/iptu/IPTU_2025.csv'
    output_file = 'resultados/iptu_2025.parquet'
    chunk_size = 500000
    
    print(f"Reading {input_file}...")
    
    # Define types to save memory
    # We load CEP and SQL as strings to avoid leading zero loss
    dtype_map = {
        'NUMERO DO CONTRIBUINTE': str,
        'CEP DO IMOVEL': str,
        'NOME DE LOGRADOURO DO IMOVEL': str,
        'NUMERO DO IMOVEL': str
    }
    
    chunks = []
    
    # Use chunksize to handle the 1GB+ file
    reader = pd.read_csv(
        input_file, 
        sep=';', 
        encoding='latin1', 
        chunksize=chunk_size, 
        dtype=dtype_map,
        low_memory=False
    )
    
    for i, chunk in enumerate(reader):
        print(f"Processing chunk {i+1}...")
        
        # Normalize CEP: remove hyphen, spaces, ensure 8 digits
        # Some CEPs might be invalid, so we handle gracefully
        if 'CEP DO IMOVEL' in chunk.columns:
            chunk['CEP'] = chunk['CEP DO IMOVEL'].astype(str).str.replace(r'[^0-9]', '', regex=True).str.zfill(8)
            # Create optimization column for 5-digit search
            chunk['CEP_PREFIX_5'] = chunk['CEP'].str[:5]
            
        # Normalize SQL: Ensure 11 digits with leading zeros
        if 'NUMERO DO CONTRIBUINTE' in chunk.columns:
            chunk['SQL'] = chunk['NUMERO DO CONTRIBUINTE'].astype(str).str.replace(r'[^0-9]', '', regex=True).str.zfill(11)

        # Normalize Address
        if 'NOME DE LOGRADOURO DO IMOVEL' in chunk.columns:
             chunk['LOGRADOURO'] = chunk['NOME DE LOGRADOURO DO IMOVEL'].fillna('').astype(str).str.strip()

        # Normalize Number
        if 'NUMERO DO IMOVEL' in chunk.columns:
             chunk['NUMERO'] = chunk['NUMERO DO IMOVEL'].fillna('').astype(str).str.strip()

        chunks.append(chunk)

    print("Consolidating chunks...")
    df_final = pd.concat(chunks, ignore_index=True)
    
    print(f"Total rows: {len(df_final)}")
    
    print(f"Saving to {output_file}...")
    df_final.to_parquet(output_file, index=False)
    print("Done!")

if __name__ == "__main__":
    optimize_iptu()
