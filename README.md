# Unificacao IPTU x ITBI - Sao Paulo (CRISP-DM)

Pipeline de engenharia de dados para unificar a base do **IPTU 2025** com as guias de **ITBI 2022-2026** da Prefeitura de Sao Paulo, seguindo a metodologia **CRISP-DM**.

Trabalho final da disciplina de Ciencia de Dados - **ESEG (Escola Superior de Engenharia e Gestao)**.

**Repositorio:** https://github.com/felipe44776-eseg/crisp-dm-iptu-itbi-sp

---

## Bases Finalizadas (Download Direto via Git LFS)

Os 3 arquivos abaixo estao versionados no repositorio via Git LFS. Voce pode baixa-los individualmente sem clonar o repo inteiro:

| Arquivo | Linhas | Tamanho | Download |
|---|---|---|---|
| **Base Unificada (entrega principal)** | 4.191.855 | 166 MB | [`base_unificada.parquet`](https://github.com/felipe44776-eseg/crisp-dm-iptu-itbi-sp/raw/master/resultados/base_unificada.parquet) |
| IPTU 2025 (normalizado + encoding corrigido) | 3.806.436 | 96 MB | [`iptu_2025.parquet`](https://github.com/felipe44776-eseg/crisp-dm-iptu-itbi-sp/raw/master/resultados/iptu_2025.parquet) |
| ITBI 2022-2026 (consolidado + limpo) | 836.783 | 55 MB | [`itbi_consolidated.parquet`](https://github.com/felipe44776-eseg/crisp-dm-iptu-itbi-sp/raw/master/resultados/itbi_consolidated.parquet) |

> **Visualizacao com banner LFS** (mostra que sao arquivos grandes versionados via LFS):
> - https://github.com/felipe44776-eseg/crisp-dm-iptu-itbi-sp/blob/master/resultados/base_unificada.parquet
> - https://github.com/felipe44776-eseg/crisp-dm-iptu-itbi-sp/blob/master/resultados/iptu_2025.parquet
> - https://github.com/felipe44776-eseg/crisp-dm-iptu-itbi-sp/blob/master/resultados/itbi_consolidated.parquet

---

## Objetivo

Construir uma base unificada que permita analises cruzadas entre:
- **IPTU** (Imposto Predial e Territorial Urbano): cadastro anual do imovel (atributos fisicos, padrao construtivo, valor venal).
- **ITBI** (Imposto sobre Transmissao de Bens Imoveis): registro de transacoes imobiliarias (compra/venda, valor declarado, financiamento).

Chave de juncao: **`SQL`** (Numero de Cadastro do Imovel, 11 digitos com zero a esquerda).

Tipo de join: **FULL OUTER JOIN** - nenhum SQL e descartado. ITBIs sem IPTU 2025 (imoveis demolidos/extintos) sao preservados pois Setor/Quadra/Lote ainda sao informacao valida.

---

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.11 |
| Manipulacao | pandas 2.2 |
| Armazenamento | Apache Parquet (via pyarrow) |
| Engine analitica | DuckDB 1.5 (SQL nativo sobre Parquet) |
| Leitura Excel | openpyxl |
| Versionamento de dados | Git LFS |

---

## Estrutura do Repositorio

```
.
|-- README.md                          # Este arquivo
|-- PLANO_CRISP_DM.md                  # Plano detalhado seguindo as 6 fases CRISP-DM
|-- EXECUCAO_LOG.md                    # Log cronologico de decisoes e achados
|-- RELATORIO_FINAL.md                 # Relatorio final consolidado (entrega ESEG)
|-- 01_iptu_headers_report.md          # Saida da fase de exploracao - IPTU
|-- 01_itbi_headers_report.md          # Saida da fase de exploracao - ITBI
|-- 03_integridade_tipos.md            # Saida da validacao coluna-a-coluna
|-- 04_padronizacoes_aplicadas.md      # MATERIAL PRIMARIO para apresentacao ESEG
|
|-- requirements.txt                   # Dependencias Python
|-- .gitignore                         # Exclui dados brutos e artefatos pesados
|-- .gitattributes                     # Regras Git LFS (*.parquet)
|
|-- scripts/                           # Codigo Python (executar a partir do root)
|   |-- inspect_iptu.py                # Sonda encoding/separador do CSV IPTU
|   |-- inspect_iptu_headers.py        # Perfil de colunas do IPTU (amostra 5k)
|   |-- inspect_itbi_headers.py        # Inventario de abas e schemas do ITBI
|   |-- optimize_iptu_2025.py          # IPTU: CSV 1.15GB -> Parquet (chunked)
|   |-- consolidate_itbi.py            # ITBI: consolida 51 abas mensais -> Parquet
|   |-- fix_iptu_encoding.py           # IPTU: corrige mojibake latin1->utf8
|   |-- validate_integrity.py          # Validacao de tipos coluna-a-coluna
|   |-- clean_itbi.py                  # Remove 14 linhas estruturalmente invalidas
|   `-- join_duckdb.py                 # FULL OUTER JOIN via DuckDB
|
|-- resultados/                        # Artefatos produzidos pelo pipeline
|   |-- base_unificada.parquet         # [Git LFS] Entrega principal
|   |-- iptu_2025.parquet              # [Git LFS] IPTU normalizado e corrigido
|   |-- itbi_consolidated.parquet      # [Git LFS] ITBI consolidado e limpo
|   |-- iptu_itbi.duckdb               # [ignorado] DuckDB persistente, regeneravel
|   |-- *.json                         # [ignorado] JSONs auxiliares
|   |-- log_*.txt                      # [ignorado] Logs de execucao
|   `-- incongruencias/                # [Git LFS] Linhas isoladas pela validacao
|
`-- dados_brutos/                      # [ignorado] Dados brutos da PMSP (baixar manualmente)
    |-- iptu/                          # IPTU_2025.csv (~1.15 GB)
    `-- itbi/                          # GUIAS-DE-ITBI-PAGAS-{ANO}.xlsx (5 arquivos)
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

Este repo usa **Git LFS** para versionar os arquivos `.parquet` gerados pelo pipeline (~333 MB no total). Sem LFS, voce recebe apenas ponteiros - nao os dados.

Instalar uma vez:
```bash
# Windows (Chocolatey):  choco install git-lfs
# macOS (Homebrew):      brew install git-lfs
# Linux:                 apt-get install git-lfs   (ou equivalente)

git lfs install
```

Apos isso, `git clone` ja baixa os parquets automaticamente. Se voce clonou antes de instalar LFS, rode `git lfs pull` no diretorio do repo.

### 3. Dados Brutos (download manual, opcional)

Os arquivos brutos NAO sao versionados (somam ~1.3 GB, excedem cota gratuita LFS). Voce so precisa baixa-los se quiser **re-executar o pipeline do zero**; caso queira apenas usar a base unificada, pule esta etapa - os parquets ja estao no LFS.

| Base | URL | Salvar em |
|---|---|---|
| IPTU 2025 | https://www.prefeitura.sp.gov.br/cidade/secretarias/fazenda/acesso_a_informacao/index.php?p=31501 | `dados_brutos/iptu/IPTU_2025.csv` |
| ITBI 2022-2026 | https://www.prefeitura.sp.gov.br/cidade/secretarias/fazenda/acesso_a_informacao/index.php?p=31501 | `dados_brutos/itbi/GUIAS-DE-ITBI-PAGAS-{ANO}.xlsx` |

*Links sao referenciais; verificar o portal de transparencia da SF/PMSP para localizacao atual.*

---

## Como Executar

> **Importante:** rode todos os scripts **a partir do diretorio raiz do repo** (`python scripts/<nome>.py`). Os paths sao relativos a esse diretorio.

### Opcao A - Usar a base ja pronta (rapido)

Apos `git clone` (com LFS habilitado), os parquets ja estao disponiveis em `resultados/`. Voce so precisa regenerar o banco DuckDB (~1 min):

```bash
pip install -r requirements.txt
python scripts/join_duckdb.py   # gera resultados/iptu_itbi.duckdb a partir dos parquets do LFS
```

Pronto. A base unificada esta em `resultados/base_unificada.parquet` (ou via DuckDB).

### Opcao B - Re-executar o pipeline do zero

Requer baixar os dados brutos (passo 3 dos pre-requisitos):

```bash
# Fase 1 - Inspecao (rapido, < 1 min) - opcional, gera relatorios de perfilamento
python scripts/inspect_iptu_headers.py    # -> 01_iptu_headers_report.md
python scripts/inspect_itbi_headers.py    # -> 01_itbi_headers_report.md

# Fase 2 - Consolidacao das bases (paralelizavel)
python scripts/consolidate_itbi.py        # ~3 min   -> resultados/itbi_consolidated.parquet
python scripts/optimize_iptu_2025.py      # ~5 min   -> resultados/iptu_2025.parquet

# Fase 3 - Correcao e validacao
python scripts/fix_iptu_encoding.py       # ~3 min   -> sobrescreve IPTU parquet (mojibake)
python scripts/validate_integrity.py      # ~2 min   -> 03_integridade_tipos.md + resultados/incongruencias/
python scripts/clean_itbi.py              # ~1 min   -> remove 14 linhas invalidas
python scripts/validate_integrity.py      # ~2 min   -> confirma 0 incongruencias

# Fase 4 - Juncao final
python scripts/join_duckdb.py             # ~1 min   -> resultados/base_unificada.parquet + iptu_itbi.duckdb
```

### Descricao detalhada de cada script

| Script | O que faz | Entrada | Saida |
|---|---|---|---|
| `scripts/inspect_iptu.py` | Sonda encoding/separador do CSV (5 linhas) | `dados_brutos/iptu/IPTU_2025.csv` | print no console |
| `scripts/inspect_iptu_headers.py` | Perfila 29 colunas do IPTU em amostra de 5k linhas | `dados_brutos/iptu/IPTU_2025.csv` | `01_iptu_headers_report.md`, `resultados/iptu_headers.json` |
| `scripts/inspect_itbi_headers.py` | Inventaria 51 abas ITBI e detecta heterogeneidade | `dados_brutos/itbi/*.xlsx` | `01_itbi_headers_report.md`, `resultados/itbi_headers.json` |
| `scripts/optimize_iptu_2025.py` | Le CSV em chunks de 500k, normaliza SQL/CEP, salva Parquet | `dados_brutos/iptu/IPTU_2025.csv` | `resultados/iptu_2025.parquet` |
| `scripts/consolidate_itbi.py` | Le 51 abas, trata 3 layouts diferentes, normaliza SQL/CEP | `dados_brutos/itbi/*.xlsx` | `resultados/itbi_consolidated.parquet` |
| `scripts/fix_iptu_encoding.py` | Repara mojibake latin1->utf8 em 5 colunas de texto | `resultados/iptu_2025.parquet` | sobrescreve mesmo parquet |
| `scripts/validate_integrity.py` | Tenta coercao de tipo coluna-a-coluna, isola incongruencias | ambos parquets em `resultados/` | `03_integridade_tipos.md`, `resultados/incongruencias/*.parquet` |
| `scripts/clean_itbi.py` | Remove 14 linhas com defeito estrutural (header como dado + shift) | `resultados/itbi_consolidated.parquet` | sobrescreve + arquivo de motivos |
| `scripts/join_duckdb.py` | FULL OUTER JOIN via DuckDB com COALESCE de chave SQL | ambos parquets | `resultados/base_unificada.parquet`, `resultados/iptu_itbi.duckdb` |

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
| Versionamento de dados | **Git LFS** | Mantem o repo Git leve enquanto disponibiliza os 333 MB de parquets para clone direto |

---

## O que foi feito com a base de dados (resumo)

1. **IPTU bruto (1.15 GB CSV, latin1)**: lido em chunks de 500k linhas, normalizado (`SQL` 11 digitos, `CEP` 8 digitos), exportado para Parquet, e teve mojibake corrigido em 5 colunas de texto.
2. **ITBI bruto (5 .xlsx, 51 abas mensais)**: consolidado em um unico Parquet com tratamento de 3 layouts diferentes (2022 com `ACC` duplicada / 2023+ com `Descricao do padrao` separada / 2024 com abas sem header e 1 mes com 27 cols em vez de 28).
3. **Validacao coluna-a-coluna**: detectou 14 linhas estruturalmente invalidas no ITBI (3 com header capturado como dado + 11 com deslocamento de coluna na fonte). Removidas e arquivadas com motivo em `resultados/incongruencias/`.
4. **Re-validacao**: 0 incongruencias residuais em ambas as bases.
5. **Join**: FULL OUTER JOIN via DuckDB usando `SQL` como chave, com `COALESCE` para preservar imoveis demolidos/extintos (`SO_ITBI`). Gerou coluna `origem_match` para rastreabilidade.

Detalhamento completo em [`04_padronizacoes_aplicadas.md`](04_padronizacoes_aplicadas.md).

---

## Saidas do Pipeline

| Arquivo | Descricao | Tamanho | Onde |
|---|---|---|---|
| `resultados/iptu_2025.parquet` | IPTU 2025 normalizado + encoding corrigido (3.806.436 linhas) | 96 MB | **Git LFS** |
| `resultados/itbi_consolidated.parquet` | ITBI 2022-2026 unificado e limpo (836.783 linhas) | 55 MB | **Git LFS** |
| `resultados/base_unificada.parquet` | FULL OUTER JOIN final (4.191.855 linhas x 70 colunas) | 166 MB | **Git LFS** |
| `resultados/iptu_itbi.duckdb` | Banco DuckDB com tabela `base_unificada` | 409 MB | Local apenas (regenerar via `join_duckdb.py`) |
| `resultados/incongruencias/*.parquet` | 14 linhas estruturalmente invalidas isoladas + diagnosticos | 80 KB | **Git LFS** |

### Distribuicao do match

| origem_match | Linhas | % | Significado |
|---|---|---|---|
| `SO_IPTU` | 3.355.072 | 80,04% | Imovel ativo sem transacao no periodo |
| `AMBOS` | 733.516 | 17,50% | Imovel com IPTU 2025 + transacao ITBI |
| `SO_ITBI` | 103.267 | 2,46% | Transacao sem IPTU 2025 (imovel demolido/desmembrado) |

---

## Consultando a Base Unificada

```python
import duckdb

con = duckdb.connect('resultados/iptu_itbi.duckdb')

# Exemplo 1: distribuicao do match
con.sql("""
    SELECT origem_match, COUNT(*) AS n
    FROM base_unificada
    GROUP BY origem_match
""").show()

# Exemplo 2: imoveis em Setor 001 com transacao em 2025
con.sql("""
    SELECT SQL_KEY, SETOR_K, QUADRA_K, LOTE_K,
           "Valor de Transação (declarado pelo contribuinte)" AS valor_itbi,
           "VALOR DO M2 DO TERRENO" AS valor_iptu_m2
    FROM base_unificada
    WHERE SETOR_K = '001'
      AND EXTRACT(YEAR FROM "Data de Transação"::TIMESTAMP) = 2025
""").df()
```

Tambem e possivel consultar diretamente os Parquets sem abrir o DuckDB persistente:

```python
import duckdb
duckdb.sql("SELECT COUNT(*) FROM 'resultados/base_unificada.parquet'").show()
```

---

## Metodologia CRISP-DM Aplicada

| Fase | Onde esta documentado |
|---|---|
| 1. Business Understanding | `PLANO_CRISP_DM.md` §1, `RELATORIO_FINAL.md` Fase 1 |
| 2. Data Understanding | `01_iptu_headers_report.md`, `01_itbi_headers_report.md` |
| 3. Data Preparation | `04_padronizacoes_aplicadas.md`, `03_integridade_tipos.md` |
| 4. Modeling | *fora do escopo desta entrega (preparacao)* |
| 5. Evaluation | `RELATORIO_FINAL.md` Fase 5 |
| 6. Deployment | Este `README.md` + Git LFS + `resultados/iptu_itbi.duckdb` |

---

## Autor

**Felipe Marins** - felipe_44776@aluno.eseg.edu.br
ESEG - Escola Superior de Engenharia e Gestao
2026

---

## Licenca

Dados brutos sao publicos, sob licenca da Prefeitura de Sao Paulo (Dados Abertos).
Codigo deste repositorio: livre uso academico.
