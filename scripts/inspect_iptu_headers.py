"""
Inspeciona headers e perfil de colunas do IPTU 2025 sem carregar o arquivo todo.
Le 5000 linhas, gera relatorio em 01_iptu_headers_report.md.
"""
import pandas as pd
import json
from pathlib import Path

INPUT = 'dados_brutos/iptu/IPTU_2025.csv'
SAMPLE_ROWS = 5000
REPORT_MD = '01_iptu_headers_report.md'  # docs ficam no root

def main():
    print(f"Lendo {SAMPLE_ROWS} linhas de {INPUT}...")
    df = pd.read_csv(
        INPUT,
        sep=';',
        encoding='latin1',
        nrows=SAMPLE_ROWS,
        dtype=str,
        low_memory=False,
    )

    print(f"Linhas lidas: {len(df)}")
    print(f"Colunas: {len(df.columns)}")

    rows = []
    for col in df.columns:
        series = df[col]
        n_null = series.isna().sum()
        n_empty = (series.astype(str).str.strip() == '').sum()
        n_unique = series.nunique(dropna=True)
        sample = series.dropna().astype(str).str.strip().replace('', pd.NA).dropna().unique()[:5].tolist()

        # tentativa de inferir tipo
        non_null = series.dropna().astype(str).str.strip()
        non_null = non_null[non_null != '']
        inferred = 'string'
        if len(non_null) > 0:
            try:
                pd.to_numeric(non_null.str.replace(',', '.', regex=False))
                inferred = 'numeric'
            except (ValueError, TypeError):
                try:
                    pd.to_datetime(non_null, dayfirst=True, errors='raise')
                    inferred = 'datetime'
                except (ValueError, TypeError):
                    inferred = 'string'

        rows.append({
            'coluna': col,
            'tipo_inferido': inferred,
            'n_null': int(n_null),
            'n_vazio': int(n_empty),
            'n_unico': int(n_unique),
            'amostra': sample,
        })

    with open(REPORT_MD, 'w', encoding='utf-8') as f:
        f.write(f"# Relatorio de Headers - IPTU 2025\n\n")
        f.write(f"**Arquivo:** `{INPUT}`\n")
        f.write(f"**Linhas amostradas:** {len(df)}\n")
        f.write(f"**Total de colunas:** {len(df.columns)}\n")
        f.write(f"**Encoding:** latin1 | **Separador:** `;`\n\n")
        f.write("## Perfil por Coluna\n\n")
        f.write("| # | Coluna | Tipo Inferido | Nulos | Vazios | Unicos | Amostra |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for i, r in enumerate(rows, 1):
            amostra_str = ' / '.join(str(x)[:30] for x in r['amostra'])
            f.write(f"| {i} | `{r['coluna']}` | {r['tipo_inferido']} | {r['n_null']} | {r['n_vazio']} | {r['n_unico']} | {amostra_str} |\n")

    print(f"Relatorio salvo em {REPORT_MD}")

    summary = {
        'arquivo': INPUT,
        'linhas_amostradas': len(df),
        'total_colunas': len(df.columns),
        'colunas': rows,
    }
    Path('resultados/iptu_headers.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    print("JSON salvo em resultados/iptu_headers.json")

if __name__ == '__main__':
    main()
