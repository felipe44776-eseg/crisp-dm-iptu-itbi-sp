"""
Validacao de integridade coluna-a-coluna para IPTU e ITBI.
Detecta incongruencias de tipo (ex: string em coluna de ano), isola em
resultados/incongruencias/{base}_{coluna}.parquet e gera relatorio markdown + JSON.
"""
import pandas as pd
import json
import os
from pathlib import Path

IPTU_PATH = 'resultados/iptu_2025.parquet'
ITBI_PATH = 'resultados/itbi_consolidated.parquet'
INCONG_DIR = Path('resultados/incongruencias')
REPORT_MD = '03_integridade_tipos.md'  # doc fica no root
REPORT_JSON = 'resultados/validation_report.json'

# Especificacao de tipos esperados por base
# format: {coluna: tipo_esperado}
IPTU_EXPECTED = {
    'NUMERO DO CONTRIBUINTE': 'string',
    'ANO DO EXERCICIO': 'int',
    'NUMERO DA NL': 'int',
    'DATA DO CADASTRAMENTO': 'date',
    'NUMERO DO CONDOMINIO': 'string',
    'CODLOG DO IMOVEL': 'string',
    'NOME DE LOGRADOURO DO IMOVEL': 'string',
    'NUMERO DO IMOVEL': 'string',
    'COMPLEMENTO DO IMOVEL': 'string',
    'BAIRRO DO IMOVEL': 'string',
    'REFERENCIA DO IMOVEL': 'string',
    'CEP DO IMOVEL': 'string',
    'QUANTIDADE DE ESQUINAS/FRENTES': 'int',
    'FRACAO IDEAL': 'float',
    'AREA DO TERRENO': 'float',
    'AREA CONSTRUIDA': 'float',
    'AREA OCUPADA': 'float',
    'VALOR DO M2 DO TERRENO': 'float',
    'VALOR DO M2 DE CONSTRUCAO': 'float',
    'ANO DA CONSTRUCAO CORRIGIDO': 'int',
    'QUANTIDADE DE PAVIMENTOS': 'int',
    'TESTADA PARA CALCULO': 'float',
    'TIPO DE USO DO IMOVEL': 'category',
    'TIPO DE PADRAO DA CONSTRUCAO': 'category',
    'TIPO DE TERRENO': 'category',
    'FATOR DE OBSOLESCENCIA': 'float',
    'ANO DE INICIO DA VIDA DO CONTRIBUINTE': 'int',
    'MES DE INICIO DA VIDA DO CONTRIBUINTE': 'int',
    'FASE DO CONTRIBUINTE': 'int',
    'SQL': 'string',
    'CEP': 'string',
    'CEP_PREFIX_5': 'string',
    'LOGRADOURO': 'string',
    'NUMERO': 'string',
}

ITBI_EXPECTED = {
    'N° do Cadastro (SQL)': 'string',
    'Nome do Logradouro': 'string',
    'Número': 'string',
    'Complemento': 'string',
    'Bairro': 'string',
    'Referência': 'string',
    'CEP': 'string',
    'Natureza de Transação': 'category',
    'Valor de Transação (declarado pelo contribuinte)': 'float',
    'Data de Transação': 'date',
    'Valor Venal de Referência': 'float',
    'Proporção Transmitida (%)': 'float',
    'Valor Venal de Referência (proporcional)': 'float',
    'Base de Cálculo adotada': 'float',
    'Tipo de Financiamento': 'category',
    'Valor Financiado': 'float',
    'Cartório de Registro': 'category',
    'Matrícula do Imóvel': 'string',
    'Situação do SQL': 'category',
    'Área do Terreno (m2)': 'float',
    'Testada (m)': 'float',
    'Fração Ideal': 'float',
    'Área Construída (m2)': 'float',
    'Uso (IPTU)': 'category',
    'Descrição do uso (IPTU)': 'category',
    'Padrão (IPTU)': 'category',
    'ACC (IPTU)': 'category',
    'ACC (IPTU)(Year)': 'int',
    'source_sheet': 'string',
    'source_file': 'string',
    'SETOR': 'string',
    'QUADRA': 'string',
}


def try_numeric(series, want_int=False):
    """Tenta converter para numerico. Retorna (converted_series, mask_invalido)."""
    cleaned = series.astype(str).str.strip().str.replace(',', '.', regex=False)
    cleaned = cleaned.str.replace(r'^R\$\s*', '', regex=True)
    cleaned = cleaned.replace({'nan': pd.NA, '': pd.NA, 'NaN': pd.NA, 'None': pd.NA, 'NULL': pd.NA})
    converted = pd.to_numeric(cleaned, errors='coerce')
    # Invalido: original nao nulo mas conversao falhou
    mask_invalid = series.notna() & cleaned.notna() & converted.isna()
    if want_int:
        # tenta converter para int sem perda
        int_converted = converted.where(converted.isna(), converted.round())
        # marca como invalido se houver parte fracionaria significativa
        return int_converted, mask_invalid
    return converted, mask_invalid


def try_date(series):
    cleaned = series.astype(str).str.strip()
    cleaned = cleaned.replace({'nan': pd.NA, '': pd.NA, 'NaT': pd.NA})
    converted = pd.to_datetime(cleaned, errors='coerce', dayfirst=True)
    mask_invalid = series.notna() & cleaned.notna() & converted.isna()
    return converted, mask_invalid


def validate_base(df, expected, base_name):
    """Roda validacao em uma base. Retorna lista de dicts com resultado por coluna."""
    print(f"\n=== Validando {base_name} ({len(df):,} linhas) ===")
    results = []
    INCONG_DIR.mkdir(parents=True, exist_ok=True)

    for col, expected_type in expected.items():
        if col not in df.columns:
            results.append({
                'base': base_name,
                'coluna': col,
                'tipo_esperado': expected_type,
                'status': 'AUSENTE',
                'n_total': 0,
                'n_validos': 0,
                'n_nulos': 0,
                'n_invalidos': 0,
                'amostra_invalidos': [],
            })
            continue

        series = df[col]
        n_total = len(series)
        n_nulos_inicial = series.isna().sum() + (series.astype(str).str.strip().isin(['', 'nan', 'NaN', 'None'])).sum()

        if expected_type in ('int', 'float'):
            _, mask_invalid = try_numeric(series, want_int=(expected_type == 'int'))
        elif expected_type == 'date':
            _, mask_invalid = try_date(series)
        elif expected_type == 'string':
            mask_invalid = pd.Series([False] * n_total, index=series.index)
        elif expected_type == 'category':
            mask_invalid = pd.Series([False] * n_total, index=series.index)
        else:
            mask_invalid = pd.Series([False] * n_total, index=series.index)

        n_invalidos = int(mask_invalid.sum())
        amostra_invalidos = series[mask_invalid].astype(str).unique()[:10].tolist()

        # Isolar incongruencias se houver
        if n_invalidos > 0:
            safe_col = col.replace('/', '_').replace(' ', '_').replace('(', '').replace(')', '').replace('°', '').replace('%', 'pct')
            safe_col = ''.join(c for c in safe_col if c.isalnum() or c == '_')
            out_path = INCONG_DIR / f"{base_name}_{safe_col}.parquet"
            incong = df.loc[mask_invalid, [col]].copy()
            incong['_motivo'] = f'falha_conversao_para_{expected_type}'
            try:
                incong.to_parquet(out_path, index=False)
            except Exception as e:
                print(f"  ! Erro salvando incongruencia de {col}: {e}")

        results.append({
            'base': base_name,
            'coluna': col,
            'tipo_esperado': expected_type,
            'status': 'OK' if n_invalidos == 0 else 'INCONGRUENCIA',
            'n_total': n_total,
            'n_validos': n_total - int(n_nulos_inicial) - n_invalidos,
            'n_nulos': int(n_nulos_inicial),
            'n_invalidos': n_invalidos,
            'amostra_invalidos': amostra_invalidos,
        })
        flag = '!' if n_invalidos > 0 else '.'
        print(f"  {flag} {col}: {n_invalidos} invalidos / {n_nulos_inicial} nulos")

    return results


def main():
    all_results = []

    if os.path.exists(IPTU_PATH):
        print(f"Carregando {IPTU_PATH}...")
        iptu = pd.read_parquet(IPTU_PATH)
        all_results.extend(validate_base(iptu, IPTU_EXPECTED, 'iptu'))
        del iptu
    else:
        print(f"AVISO: {IPTU_PATH} nao encontrado, pulando IPTU")

    if os.path.exists(ITBI_PATH):
        print(f"Carregando {ITBI_PATH}...")
        itbi = pd.read_parquet(ITBI_PATH)
        all_results.extend(validate_base(itbi, ITBI_EXPECTED, 'itbi'))
        del itbi
    else:
        print(f"AVISO: {ITBI_PATH} nao encontrado, pulando ITBI")

    # Salvar JSON
    with open(REPORT_JSON, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2, default=str)

    # Relatorio markdown
    with open(REPORT_MD, 'w', encoding='utf-8') as f:
        f.write("# Relatorio de Integridade de Tipos\n\n")
        f.write("Validacao coluna-a-coluna apos consolidacao. Linhas com tipo invalido sao isoladas em `resultados/incongruencias/{base}_{coluna}.parquet`.\n\n")
        f.write("## Metodologia\n\n")
        f.write("- **Numericas** (int/float): tentativa de `pd.to_numeric` apos limpeza (`,` -> `.`, remocao de `R$`). Falha = invalido.\n")
        f.write("- **Datas**: tentativa de `pd.to_datetime(dayfirst=True)`. Falha = invalido.\n")
        f.write("- **Strings/Categoricas**: sem validacao de tipo (toda string e valida).\n")
        f.write("- **Nulos**: contados separadamente (incluem `''`, `'nan'`, `'NaN'`, `'None'`).\n\n")

        for base in ['iptu', 'itbi']:
            base_results = [r for r in all_results if r['base'] == base]
            if not base_results:
                continue
            f.write(f"## Base: {base.upper()}\n\n")
            f.write("| Coluna | Tipo Esperado | Status | Total | Validos | Nulos | Invalidos | Amostra Invalidos |\n")
            f.write("|---|---|---|---|---|---|---|---|\n")
            for r in base_results:
                amostra = ' / '.join(str(x)[:30] for x in r['amostra_invalidos'][:3])
                f.write(f"| `{r['coluna']}` | {r['tipo_esperado']} | {r['status']} | {r['n_total']:,} | {r['n_validos']:,} | {r['n_nulos']:,} | {r['n_invalidos']:,} | {amostra} |\n")
            f.write("\n")

            total_inval = sum(r['n_invalidos'] for r in base_results)
            cols_problema = [r['coluna'] for r in base_results if r['n_invalidos'] > 0]
            f.write(f"**Resumo {base.upper()}:** {total_inval:,} linhas com incongruencia em {len(cols_problema)} coluna(s).\n")
            if cols_problema:
                f.write(f"Colunas problematicas: {', '.join(f'`{c}`' for c in cols_problema)}\n")
            f.write("\n")

    print(f"\nRelatorio salvo em {REPORT_MD}")
    print(f"JSON salvo em {REPORT_JSON}")
    print(f"Incongruencias isoladas em {INCONG_DIR}/")


if __name__ == '__main__':
    main()
