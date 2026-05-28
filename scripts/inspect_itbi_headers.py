"""
Inspeciona headers de cada arquivo ITBI (2022-2026) e cada aba mensal.
Gera relatorio em 01_itbi_headers_report.md.
"""
import pandas as pd
import re
import glob
import os
import json
from pathlib import Path

INPUT_DIR = 'dados_brutos/itbi'
REPORT_MD = '01_itbi_headers_report.md'  # docs ficam no root
SHEET_PATTERN = re.compile(r'^[A-Za-z]{3}-\d{2,4}$', re.IGNORECASE)

def main():
    files = sorted(glob.glob(os.path.join(INPUT_DIR, '*.xlsx')))
    print(f"Encontrados {len(files)} arquivos ITBI")

    report = {}
    for fp in files:
        fname = os.path.basename(fp)
        print(f"\n=== {fname} ===")
        xl = pd.ExcelFile(fp)
        sheets_info = []
        for sh in xl.sheet_names:
            match = bool(SHEET_PATTERN.match(sh))
            try:
                df = xl.parse(sh, nrows=3)
                cols = df.columns.tolist()
                n_cols = len(cols)
                first_col_is_header = any(k in str(cols[0]) for k in ['Cadastro', 'SQL', 'N°'])
            except Exception as e:
                cols = []
                n_cols = 0
                first_col_is_header = None
            sheets_info.append({
                'sheet': sh,
                'match_mensal': match,
                'n_cols': n_cols,
                'has_header': first_col_is_header,
                'colunas': cols,
            })
            print(f"  {sh}: match={match}, cols={n_cols}, header={first_col_is_header}")
        report[fname] = sheets_info

    # Relatorio markdown
    with open(REPORT_MD, 'w', encoding='utf-8') as f:
        f.write(f"# Relatorio de Headers - ITBI 2022-2026\n\n")
        f.write(f"**Diretorio:** `{INPUT_DIR}/`\n")
        f.write(f"**Arquivos:** {len(files)}\n\n")
        f.write("## Heterogeneidade de Schema (visao geral)\n\n")
        f.write("Comparacao de colunas entre primeiro mes de cada ano.\n\n")
        for fname, sheets in report.items():
            mensal = [s for s in sheets if s['match_mensal']]
            if mensal:
                f.write(f"### {fname}\n")
                f.write(f"- Abas mensais: {len(mensal)}\n")
                f.write(f"- Primeira aba: `{mensal[0]['sheet']}` ({mensal[0]['n_cols']} colunas, header detectado: {mensal[0]['has_header']})\n")
                f.write(f"- Colunas:\n")
                for c in mensal[0]['colunas']:
                    f.write(f"  - `{c}`\n")
                f.write("\n")

        f.write("## Inventario Completo de Abas\n\n")
        for fname, sheets in report.items():
            f.write(f"### {fname}\n\n")
            f.write("| Aba | Match Mensal | N Colunas | Header Detectado |\n")
            f.write("|---|---|---|---|\n")
            for s in sheets:
                f.write(f"| `{s['sheet']}` | {s['match_mensal']} | {s['n_cols']} | {s['has_header']} |\n")
            f.write("\n")

    print(f"\nRelatorio salvo em {REPORT_MD}")
    Path('resultados/itbi_headers.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    print("JSON salvo em resultados/itbi_headers.json")

if __name__ == '__main__':
    main()
