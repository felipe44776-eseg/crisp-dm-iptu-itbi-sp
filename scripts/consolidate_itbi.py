"""
Consolida as 51 abas mensais de ITBI (2022-2026) em um unico Parquet.

Trata 3 tipos de heterogeneidade inter-anual:
  1. 2022: coluna ACC (IPTU) duplicada -> renomeia segunda para ACC (IPTU)(Year)
  2. 2023-2026: Descricao do padrao (IPTU) + ACC (IPTU) separadas -> normaliza
  3. Abas sem header (JAN-2024, FEV-2024, OUT-2024): aplica schema padrao
     - OUT-2024 tem 27 cols (falta ano) -> ACC(IPTU)(Year) fica NaN para esse mes

Padronizacoes:
  - SQL: 11 digitos zero-padded + derivacoes SETOR (SQL[:3]) e QUADRA (SQL[3:6])
  - CEP: 8 digitos zero-padded
  - Adiciona metadata source_sheet e source_file para rastreabilidade

Entrada: dados_brutos/itbi/*.xlsx (5 arquivos, ~156 MB)
Saida: resultados/itbi_consolidated.parquet (~55 MB, 836k linhas)
Tempo: ~3 min

OBS: linhas estruturalmente invalidas (header capturado como dado e
deslocamento de coluna) sao removidas posteriormente por clean_itbi.py.
"""
import pandas as pd
import os
import glob
import re
import numpy as np

def consolidate_data():
    input_dir = 'dados_brutos/itbi'
    output_file = 'resultados/itbi_consolidated.parquet'
    
    # Target columns as requested
    final_columns = [
        'N° do Cadastro (SQL)', 'Nome do Logradouro', 'Número', 'Complemento', 'Bairro', 
        'Referência', 'CEP', 'Natureza de Transação', 'Valor de Transação (declarado pelo contribuinte)', 
        'Data de Transação', 'Valor Venal de Referência', 'Proporção Transmitida (%)', 
        'Valor Venal de Referência (proporcional)', 'Base de Cálculo adotada', 'Tipo de Financiamento', 
        'Valor Financiado', 'Cartório de Registro', 'Matrícula do Imóvel', 'Situação do SQL', 
        'Área do Terreno (m2)', 'Testada (m)', 'Fração Ideal', 'Área Construída (m2)', 
        'Uso (IPTU)', 'Descrição do uso (IPTU)', 'Padrão (IPTU)', 
        'ACC (IPTU)', 'ACC (IPTU)(Year)', 
        'source_sheet', 'source_file'
    ]
    
    # Standard header (based on 2025 structure) used for headerless files
    # Note: 2025 has 'Descrição do padrão (IPTU)' at col 26 and 'ACC (IPTU)' at col 27 (Year)
    standard_headers = [
        'N° do Cadastro (SQL)', 'Nome do Logradouro', 'Número', 'Complemento', 'Bairro', 
        'Referência', 'CEP', 'Natureza de Transação', 'Valor de Transação (declarado pelo contribuinte)', 
        'Data de Transação', 'Valor Venal de Referência', 'Proporção Transmitida (%)', 
        'Valor Venal de Referência (proporcional)', 'Base de Cálculo adotada', 'Tipo de Financiamento', 
        'Valor Financiado', 'Cartório de Registro', 'Matrícula do Imóvel', 'Situação do SQL', 
        'Área do Terreno (m2)', 'Testada (m)', 'Fração Ideal', 'Área Construída (m2)', 
        'Uso (IPTU)', 'Descrição do uso (IPTU)', 'Padrão (IPTU)', 
        'Descrição do padrão (IPTU)', 'ACC (IPTU)' 
    ]

    # Pattern to match sheet names like JAN-2022, FEV-22, etc.
    sheet_pattern = re.compile(r'^[A-Za-z]{3}-\d{2,4}$', re.IGNORECASE)
    
    all_files = glob.glob(os.path.join(input_dir, '*.xlsx'))
    print(f"Found {len(all_files)} Excel files in {input_dir}")
    
    data_frames = []
    
    for file_path in all_files:
        if os.path.getsize(file_path) == 0:
            print(f"Skipping empty file: {file_path}")
            continue

        print(f"Processing file: {file_path}")
        try:
            xl = pd.ExcelFile(file_path)
            
            for sheet_name in xl.sheet_names:
                if sheet_pattern.match(sheet_name):
                    print(f"  - Reading sheet: {sheet_name}")
                    try:
                        # 1. First attempt to read with default header
                        df = xl.parse(sheet_name)
                        
                        # 2. Check if the read dataframe has proper headers
                        # If the first column name matches a known header part, it's likely correct.
                        # If not (e.g. it's a number like 100800297), it's missing headers.
                        first_col_name = str(df.columns[0])
                        has_header = "Cadastro" in first_col_name or "SQL" in first_col_name

                        if not has_header:
                            print(f"    -> Detected missing header in {sheet_name}, reloading with standard headers.")
                            # Reload with header=None to get data, then assign standard headers
                            df = xl.parse(sheet_name, header=None)
                            
                            # Ensure we don't exceed column count match
                            if len(df.columns) == len(standard_headers):
                                df.columns = standard_headers
                            else:
                                print(f"    WARNING: Column count mismatch. File has {len(df.columns)}, expected {len(standard_headers)}. Using default indices.")
                                # Assign as many as possible
                                count = min(len(df.columns), len(standard_headers))
                                df.columns = standard_headers[:count] + [f"Extra_{i}" for i in range(count, len(df.columns))]

                        # 3. Rename columns to match the target schema
                        # Case A: 2022 Style (ACC (IPTU) duplicates)
                        # Pandas likely renamed second one to 'ACC (IPTU).1'
                        if 'ACC (IPTU).1' in df.columns:
                            # 2022: ACC (IPTU) -> Description, ACC (IPTU).1 -> Year
                            df.rename(columns={'ACC (IPTU).1': 'ACC (IPTU)(Year)'}, inplace=True)
                            # 'ACC (IPTU)' is already the description here
                            
                        # Case B: 2023/2025 Style
                        # 'Descrição do padrão (IPTU)' is the description
                        # 'ACC (IPTU)' is the Year
                        elif 'Descrição do padrão (IPTU)' in df.columns:
                            df.rename(columns={
                                'Descrição do padrão (IPTU)': 'ACC (IPTU)', # Map description to ACC (IPTU)
                                'ACC (IPTU)': 'ACC (IPTU)(Year)'            # Map original ACC to Year
                            }, inplace=True)
                        
                        # Add metadata
                        df['source_sheet'] = sheet_name
                        df['source_file'] = os.path.basename(file_path)
                        
                        # 4. Filter to keep ONLY the requested columns
                        # Use reindex to ignore extra columns and fill missing ones with NaN
                        df = df.reindex(columns=final_columns)
                        
                        data_frames.append(df)
                    except Exception as e:
                        print(f"    Error reading sheet {sheet_name}: {e}")
                else:
                    print(f"  - Skipping sheet (no match): {sheet_name}")
                    
        except Exception as e:
            print(f"Error processing file {file_path}: {e}")
            
    if data_frames:
        print("\nConsolidating data...")
        final_df = pd.concat(data_frames, ignore_index=True)
        
        # Convert object columns to string
        for col in final_df.columns:
            if final_df[col].dtype == 'object':
                final_df[col] = final_df[col].astype(str)
        
        # PRE-CALCULATE COLUMNS FOR FAST FILTERING
        if 'N° do Cadastro (SQL)' in final_df.columns:
            print("Normalizing SQL and pre-calculating Setor/Quadra...")
            final_df['N° do Cadastro (SQL)'] = final_df['N° do Cadastro (SQL)'].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(11)
            final_df['SETOR'] = final_df['N° do Cadastro (SQL)'].str[:3]
            final_df['QUADRA'] = final_df['N° do Cadastro (SQL)'].str[3:6]
            
        if 'CEP' in final_df.columns:
            print("Normalizing CEP...")
            final_df['CEP'] = final_df['CEP'].astype(str).str.replace(r'\.0$', '', regex=True).str.replace(r'[^0-9]', '', regex=True).str.zfill(8)

        print(f"Total rows: {len(final_df)}")
        print(f"Total columns: {len(final_df.columns)}")
        print("Columns:", final_df.columns.tolist())
        
        # Save
        print(f"Saving to {output_file}...")
        final_df.to_parquet(output_file, index=False)
        print("Done!")
        
    else:
        print("No matching data found.")

if __name__ == "__main__":
    consolidate_data()
