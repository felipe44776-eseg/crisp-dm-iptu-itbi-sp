"""
Remove linhas estruturalmente invalidas do resultados/itbi_consolidated.parquet:
  Tipo A: header capturado como dado (valor da coluna SQL literalmente == 'N° do Cadastro (SQL)')
  Tipo B: deslocamento de colunas (Valor de Transacao nao-numerico)
Arquiva em resultados/incongruencias/itbi_linhas_removidas.parquet com motivo.
Sobrescreve resultados/itbi_consolidated.parquet limpo.
"""
import pandas as pd
from pathlib import Path

INPUT = 'resultados/itbi_consolidated.parquet'
OUTPUT = 'resultados/itbi_consolidated.parquet'
ARCHIVE = Path('resultados/incongruencias') / 'itbi_linhas_removidas.parquet'

SQL_COL = 'N° do Cadastro (SQL)'
VAL_COL = 'Valor de Transação (declarado pelo contribuinte)'

def main():
    print(f"Carregando {INPUT}...")
    df = pd.read_parquet(INPUT)
    n_inicial = len(df)
    print(f"Linhas iniciais: {n_inicial:,}")

    # Tipo A: header como dado
    mask_header = df[SQL_COL].astype(str).str.strip() == SQL_COL
    n_a = int(mask_header.sum())
    print(f"  Tipo A (header como dado): {n_a} linhas")

    # Tipo B: Valor de Transacao nao-numerico
    cleaned_val = df[VAL_COL].astype(str).str.strip().str.replace(',', '.', regex=False)
    cleaned_val = cleaned_val.replace({'nan': pd.NA, '': pd.NA, 'NaN': pd.NA})
    mask_shift = df[VAL_COL].notna() & cleaned_val.notna() & pd.to_numeric(cleaned_val, errors='coerce').isna()
    # Exclui as ja marcadas como tipo A
    mask_shift = mask_shift & ~mask_header
    n_b = int(mask_shift.sum())
    print(f"  Tipo B (deslocamento de coluna): {n_b} linhas")

    # Arquivar removidas com motivo
    removed = df[mask_header | mask_shift].copy()
    removed['_motivo_remocao'] = ''
    removed.loc[mask_header, '_motivo_remocao'] = 'header_capturado_como_dado'
    removed.loc[mask_shift, '_motivo_remocao'] = 'deslocamento_de_coluna_origem'

    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    removed.to_parquet(ARCHIVE, index=False)
    print(f"\n{len(removed)} linhas arquivadas em {ARCHIVE}")
    print("Origem das remocoes:")
    print(removed.groupby(['source_file', 'source_sheet', '_motivo_remocao']).size().to_string())

    # Sobrescrever parquet limpo
    df_clean = df[~(mask_header | mask_shift)].copy()
    n_final = len(df_clean)
    print(f"\nLinhas finais: {n_final:,} (removidas: {n_inicial - n_final})")

    df_clean.to_parquet(OUTPUT, index=False)
    print(f"Parquet limpo salvo em {OUTPUT}")

if __name__ == '__main__':
    main()
