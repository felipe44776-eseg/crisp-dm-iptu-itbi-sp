# Unificacao IPTU x ITBI - Sao Paulo (CRISP-DM)

Pipeline de engenharia de dados para unificar a base do **IPTU 2025** com as guias de **ITBI 2022-2026** da Prefeitura de Sao Paulo, seguindo a metodologia **CRISP-DM**.

Trabalho final da disciplina de Ciencia de Dados - **ESEG (Escola Superior de Engenharia e Gestao)**.

---

## Objetivo

Construir uma base unificada que permita analises cruzadas entre:
- **IPTU** (Imposto Predial e Territorial Urbano): cadastro anual do imovel (atributos fisicos, padrao construtivo, valor venal).
- **ITBI** (Imposto sobre Transmissao de Bens Imoveis): registro de transacoes imobiliarias (compra/venda, valor declarado, financiamento).

Chave de juncao: **`SQL`** (Numero de Cadastro do Imovel, 11 digitos com zero a esquerda).

---

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.11 |
| Manipulacao | pandas 2.2 |
| Armazenamento | Apache Parquet (via pyarrow) |
| Engine analitica | DuckDB 1.5 (SQL nativo sobre Parquet) |
| Leitura Excel | openpyxl |

---

## Estrutura do Repositorio

```
.
├── README.md                          # Este arquivo
├── PLANO_CRISP_DM.md                  # Plano detalhado seguindo as 6 fases CRISP-DM
├── EXECUCAO_LOG.md                    # Log cronologico de decisoes e achados
├── RELATORIO_FINAL.md                 # Relatorio final consolidado (entrega ESEG)
│
├── requirements.txt                   # Dependencias Python
├── .gitignore                         # Exclui dados brutos e artefatos pesados
│
├── inspect_iptu.py                    # Sonda encoding/separador do CSV IPTU
├── inspect_iptu_headers.py            # Perfil de colunas do IPTU (amostra 5k)
├── inspect_itbi_headers.py            # Inventario de abas e schemas do ITBI
│
├── consolidate_itbi.py                # ITBI: consolida 51 abas mensais -> parquet
├── optimize_iptu_2025.py              # IPTU: CSV 1.15GB -> parquet (chunked)
├── fix_iptu_encoding.py               # IPTU: corrige mojibake latin1->utf8
├── validate_integrity.py              # Validacao de tipos coluna-a-coluna
├── clean_itbi.py                      # Remove 14 linhas estruturalmente invalidas
├── join_duckdb.py                     # FULL OUTER JOIN via DuckDB
│
├── 01_iptu_headers_report.md          # Saida: perfil de colunas IPTU
├── 01_itbi_headers_report.md          # Saida: inventario ITBI
├── 03_integridade_tipos.md            # Saida: relatorio de validacao
├── 04_padronizacoes_aplicadas.md      # Saida: todas as transformacoes (apresentacao)
│
├── iptu/                              # [NAO VERSIONADO] CSV bruto IPTU
└── itbi/                              # [NAO VERSIONADO] xlsx brutos ITBI
```

---

## Pre-requisitos

### 1. Ambiente Python

```bash
python -m venv .venv
.venv\Scripts\activate    # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

### 2. Git LFS (para baixar os parquets ja processados)

Este repo usa **Git LFS** para versionar os 3 arquivos `.parquet` gerados pelo pipeline
(~317 MB no total). Sem LFS, voce recebe apenas ponteiros - nao os dados.

Instalar uma vez:
```bash
# Windows (Chocolatey):  choco install git-lfs
# macOS (Homebrew):      brew install git-lfs
# Linux:                 apt-get install git-lfs   (ou equivalente)

git lfs install
```

Apos isso, `git clone` ja baixa os parquets automaticamente. Se voce clonou antes
de instalar LFS, rode `git lfs pull` no diretorio do repo.

### 3. Dados Brutos (download manual, opcional)

Os arquivos brutos NAO sao versionados (somam ~1.3GB, excedem cota gratuita LFS).
Voce so precisa baixa-los se quiser **re-executar o pipeline do zero**; caso queira
apenas usar a base unificada, pule esta etapa - os parquets ja estao no LFS.

| Base | URL | Salvar em |
|---|---|---|
| IPTU 2025 | https://www.prefeitura.sp.gov.br/cidade/secretarias/fazenda/acesso_a_informacao/index.php?p=31501 | `iptu/IPTU_2025.csv` |
| ITBI 2022-2026 | https://www.prefeitura.sp.gov.br/cidade/secretarias/fazenda/acesso_a_informacao/index.php?p=31501 | `itbi/GUIAS-DE-ITBI-PAGAS-{ANO}.xlsx` |

*Links sao referenciais; verificar o portal de transparencia da SF/PMSP para localizacao atual.*

### O que esta versionado vs. ignorado

| Caminho | Status | Razao |
|---|---|---|
| `*.py`, `*.md`, `requirements.txt`, `.gitignore`, `.gitattributes` | Git (regular) | Codigo e documentacao |
| `iptu_2025.parquet`, `itbi_consolidated.parquet`, `base_unificada.parquet` | **Git LFS** | Resultados do pipeline, 317 MB total |
| `incongruencias/*.parquet` | **Git LFS** | Linhas isoladas durante validacao (auditavel) |
| `iptu/*.csv`, `itbi/*.xlsx` | Ignorado | Dados brutos (1.3GB - excede cota LFS) |
| `iptu_itbi.duckdb` | Ignorado | Regeneravel em ~1min via `join_duckdb.py` |
| `*.json`, `log_*.txt` | Ignorado | Outputs auxiliares regeneraveis |

---

## Como Executar

### Opcao A - Usar a base ja pronta (rapido)

Apos `git clone` (com LFS habilitado), os parquets ja estao disponiveis. Voce so
precisa regenerar o banco DuckDB (~1 min):

```bash
pip install -r requirements.txt
python join_duckdb.py   # gera iptu_itbi.duckdb a partir dos parquets do LFS
```

Pronto. A base unificada esta em `base_unificada.parquet` (ou via DuckDB).

### Opcao B - Re-executar o pipeline do zero

Requer baixar os dados brutos (passo 3 dos pre-requisitos):

```bash
# Fase 1 - Inspecao (rapido, < 1 min) - opcional, gera relatorios de perfilamento
python inspect_iptu_headers.py    # -> 01_iptu_headers_report.md
python inspect_itbi_headers.py    # -> 01_itbi_headers_report.md

# Fase 2 - Consolidacao das bases (paralelizavel)
python consolidate_itbi.py        # ~3 min   -> itbi_consolidated.parquet
python optimize_iptu_2025.py      # ~5 min   -> iptu_2025.parquet

# Fase 3 - Correcao e validacao
python fix_iptu_encoding.py       # ~3 min   -> sobrescreve iptu_2025.parquet (mojibake)
python validate_integrity.py      # ~2 min   -> incongruencias/ + 03_integridade_tipos.md
python clean_itbi.py              # ~1 min   -> remove 14 linhas invalidas, arquiva motivo
python validate_integrity.py      # ~2 min   -> confirma 0 incongruencias

# Fase 4 - Juncao final
python join_duckdb.py             # ~1 min   -> base_unificada.parquet + iptu_itbi.duckdb
```

### Descricao detalhada de cada script

| Script | O que faz | Entrada | Saida |
|---|---|---|---|
| `inspect_iptu.py` | Sonda encoding/separador do CSV (5 linhas) | `iptu/IPTU_2025.csv` | print no console |
| `inspect_iptu_headers.py` | Perfila 29 colunas do IPTU em amostra de 5k linhas | `iptu/IPTU_2025.csv` | `01_iptu_headers_report.md`, `iptu_headers.json` |
| `inspect_itbi_headers.py` | Inventaria 51 abas ITBI e detecta heterogeneidade | `itbi/*.xlsx` | `01_itbi_headers_report.md`, `itbi_headers.json` |
| `optimize_iptu_2025.py` | Le CSV em chunks de 500k, normaliza SQL/CEP, salva Parquet | `iptu/IPTU_2025.csv` | `iptu_2025.parquet` |
| `consolidate_itbi.py` | Le 51 abas, trata 3 layouts diferentes, normaliza SQL/CEP | `itbi/*.xlsx` | `itbi_consolidated.parquet` |
| `fix_iptu_encoding.py` | Repara mojibake latin1->utf8 em 5 colunas de texto | `iptu_2025.parquet` | sobrescreve `iptu_2025.parquet` |
| `validate_integrity.py` | Tenta coercao de tipo coluna-a-coluna, isola incongruencias | ambos parquets | `03_integridade_tipos.md`, `incongruencias/*.parquet` |
| `clean_itbi.py` | Remove 14 linhas com defeito estrutural (header como dado + shift) | `itbi_consolidated.parquet` | sobrescreve + `incongruencias/itbi_linhas_removidas.parquet` |
| `join_duckdb.py` | FULL OUTER JOIN via DuckDB com COALESCE de chave SQL | ambos parquets | `base_unificada.parquet`, `iptu_itbi.duckdb` |

---

## Decisoes de Arquitetura

| Decisao | Escolha | Justificativa |
|---|---|---|
| Formato de armazenamento | **Parquet** | Colunar, compressao ~10x, leitura analitica rapida |
| Engine analitica | **DuckDB** | SQL nativo sobre Parquet sem ETL; performance > SQLite em queries OLAP |
| Tipo de join | **FULL OUTER JOIN** | Preserva todos os SQLs; ITBI sem IPTU 2025 (imovel demolido/extinto) mantem info de Setor/Quadra/Lote |
| Chave principal | **SQL 11d** | Padrao oficial PMSP, presente em ambas as bases apos normalizacao |
| Tratamento de encoding | latin1 -> utf-8 (mojibake repair) | CSV IPTU vem latin1; geram-se sequencias como `SÃƒO PAULO` que precisam ser re-decodificadas |
| Heterogeneidade ITBI | Schema fallback por ano | 2022 tem ACC duplicada; 2024 tem mes sem header e mes com 27 colunas |

---

## Saidas do Pipeline

Apos execucao completa:

| Arquivo | Descricao | Tamanho | Onde |
|---|---|---|---|
| `iptu_2025.parquet` | IPTU 2025 normalizado + encoding corrigido (3.806.436 linhas) | 96 MB | **Git LFS** |
| `itbi_consolidated.parquet` | ITBI 2022-2026 unificado e limpo (836.783 linhas) | 55 MB | **Git LFS** |
| `base_unificada.parquet` | FULL OUTER JOIN final (4.191.855 linhas x 70 colunas) | 166 MB | **Git LFS** |
| `iptu_itbi.duckdb` | Banco DuckDB com tabela `base_unificada` | 409 MB | Local apenas (regenerar via `join_duckdb.py`) |
| `incongruencias/*.parquet` | 14 linhas estruturalmente invalidas isoladas | 80 KB | **Git LFS** |

### O que foi feito com a base de dados (resumo)

1. **IPTU bruto (1.15 GB CSV, latin1)**: lido em chunks, normalizado (SQL 11d, CEP 8d), exportado para Parquet, e teve mojibake corrigido.
2. **ITBI bruto (5 .xlsx, 51 abas mensais)**: consolidado em um unico Parquet com tratamento de 3 layouts diferentes (2022 ACC duplicada / 2023+ ACC separada / 2024 abas sem header).
3. **Validacao coluna-a-coluna**: detectou 14 linhas estruturalmente invalidas no ITBI (3 header capturado como dado + 11 deslocamento de coluna na fonte). Removidas e arquivadas com motivo em `incongruencias/`.
4. **Re-validacao**: 0 incongruencias residuais em ambas as bases.
5. **Join**: FULL OUTER JOIN via DuckDB usando SQL como chave, com `COALESCE` para preservar imoveis demolidos/extintos (so ITBI). Gerou coluna `origem_match` para rastreabilidade.

Detalhamento completo em `04_padronizacoes_aplicadas.md`.

---

## Consultando a Base Unificada

```python
import duckdb

con = duckdb.connect('iptu_itbi.duckdb')

# Exemplo 1: distribuicao do match
con.sql("""
    SELECT origem_match, COUNT(*) AS n
    FROM base_unificada
    GROUP BY origem_match
""").show()

# Exemplo 2: imoveis em Setor 001 com transacao em 2025
con.sql("""
    SELECT SQL, SETOR, QUADRA, LOTE,
           "Valor de Transação (declarado pelo contribuinte)" AS valor_itbi,
           "VALOR DO M2 DO TERRENO" AS valor_iptu_m2
    FROM base_unificada
    WHERE SETOR = '001'
      AND EXTRACT(YEAR FROM "Data de Transação") = 2025
""").df()
```

---

## Metodologia CRISP-DM Aplicada

| Fase | Onde esta documentado |
|---|---|
| 1. Business Understanding | `PLANO_CRISP_DM.md` §1 |
| 2. Data Understanding | `01_iptu_headers_report.md`, `01_itbi_headers_report.md` |
| 3. Data Preparation | `04_padronizacoes_aplicadas.md`, `03_integridade_tipos.md` |
| 4. Modeling | *fora do escopo desta entrega (preparacao)* |
| 5. Evaluation | `RELATORIO_FINAL.md` §5 |
| 6. Deployment | Este `README.md` + `iptu_itbi.duckdb` |

---

## Autor

**Felipe Marins** - felipec.marins@gmail.com
ESEG - Escola Superior de Engenharia e Gestao
2026

---

## Licenca

MIT - ver `LICENSE` se incluido.

Dados brutos sao publicos, sob licenca da Prefeitura de Sao Paulo (Dados Abertos).
