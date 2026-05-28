"""
Corrige mojibake (latin1 mal-decodificado como utf-8) em colunas de texto
do IPTU 2025. Sobrescreve resultados/iptu_2025.parquet com encoding corrigido.

Problema: o CSV original esta em latin1. Quando exportado para Parquet,
sequencias multi-byte UTF-8 (ex: 'ã' = 0xC3 0xA3) ficam codificadas como
dois caracteres latin1 (ex: 'Ã£'). Esta correcao re-decodifica.

Otimizacao: aplica fix apenas em unique values e mapeia de volta - reduz
tempo de O(N) para O(unique).

Colunas tratadas: TIPO DE USO DO IMOVEL, TIPO DE PADRAO DA CONSTRUCAO,
NOME DE LOGRADOURO DO IMOVEL, BAIRRO DO IMOVEL, LOGRADOURO.

Entrada/Saida: resultados/iptu_2025.parquet (sobrescrito)
Tempo: ~3 min
"""
import pandas as pd

def fix_text(text):
    if not isinstance(text, str):
        return text
    try:
        # The data was read as Latin1, so valid UTF-8 bytes like 'Ã£' (for 'ã')
        # became two Latin1 chars. We reverse this.
        return text.encode('latin1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        # If it wasn't Mojibake (e.g. it was actually valid Latin1), keep it as is
        return text

def fix_encoding():
    parquet_file = 'resultados/iptu_2025.parquet'
    print(f"Loading {parquet_file}...")
    df = pd.read_parquet(parquet_file)
    
    text_cols = [
        'TIPO DE USO DO IMOVEL', 
        'TIPO DE PADRAO DA CONSTRUCAO', 
        'NOME DE LOGRADOURO DO IMOVEL',
        'BAIRRO DO IMOVEL',
        'LOGRADOURO' # The one we created
    ]
    
    print("Fixing encoding (Mojibake repair)...")
    for col in text_cols:
        if col in df.columns:
            print(f" - Processing {col}...")
            # Apply fix only to unique values to save time, then map back
            unique_vals = df[col].unique()
            mapping = {val: fix_text(val) for val in unique_vals}
            df[col] = df[col].map(mapping)
            
    print("Saving fixed file...")
    df.to_parquet(parquet_file, index=False)
    print("Done! Encoding fixed.")

if __name__ == "__main__":
    fix_encoding()
