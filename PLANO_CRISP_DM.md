# Plano de Ação — Análise IPTU × ITBI (CRISP-DM)

**Projeto:** Unificação e Análise de Bases Fiscais Municipais (São Paulo)
**Autor:** Felipe Marins — ESEG
**Data de início:** 2026-05-28
**Metodologia:** CRISP-DM (Cross-Industry Standard Process for Data Mining)

---

## 0. Inventário Inicial da Pasta

| Recurso | Caminho | Tamanho | Observações |
|---|---|---|---|
| IPTU 2025 | `iptu/IPTU_2025.csv` | 1.15 GB | CSV único; encoding `latin1`; separador `;` |
| ITBI 2022 | `itbi/GUIAS-DE-ITBI-PAGAS-2022.xlsx` | 31 MB | Múltiplas abas mensais (JAN-2022…) |
| ITBI 2023 | `itbi/GUIAS-DE-ITBI-PAGAS-2023.xlsx` | 34 MB | Estrutura de colunas diferente do 2022 |
| ITBI 2024 | `itbi/GUIAS-DE-ITBI-PAGAS-2024.xlsx` | 31 MB | — |
| ITBI 2025 | `itbi/GUIAS-DE-ITBI-PAGAS-2025.xlsx` | 44 MB | — |
| ITBI 2026 | `itbi/GUIAS-DE-ITBI-PAGAS-2026.xlsx` | 9.6 MB | Ano parcial |
| Script | `inspect_iptu.py` | — | Sonda encoding/separador do IPTU |
| Script | `optimize_iptu_2025.py` | — | CSV → Parquet com chunks de 500k linhas + normalização SQL/CEP |
| Script | `fix_iptu_encoding.py` | — | Repara mojibake (latin1→utf-8) em colunas de texto |
| Script | `consolidate_itbi.py` | — | Consolida todas as abas mensais ITBI em parquet único |

---

## 1. Business Understanding (CRISP-DM Fase 1)

### 1.1 Objetivo de Negócio
Construir uma base unificada IPTU × ITBI para permitir análises cruzadas entre o cadastro imobiliário municipal (IPTU — fotografia anual do imóvel) e as transações imobiliárias registradas (ITBI — eventos de transferência).

### 1.2 Perguntas Analíticas Potenciais (a refinar)
- Qual a relação entre `Valor Venal de Referência` (IPTU) e `Valor de Transação` (ITBI)?
- Existem distorções regionais (por Setor/Quadra/Bairro) entre valor venal e valor de mercado?
- Qual o volume e perfil de transações por bairro/CEP?
- Há imóveis com múltiplas transações? Padrões de uso/padrão construtivo associados?

### 1.3 Critério de Sucesso Técnico
- Base unificada com integridade referencial via `SQL` (11 dígitos).
- ≥95% das transações ITBI com match no IPTU (meta inicial; ajustar após exploração).
- Tipagem consistente, encoding UTF-8, nulos tratados explicitamente.

---

## 2. Data Understanding (CRISP-DM Fase 2)

### 2.1 IPTU
- **Granularidade:** 1 linha por imóvel-ano (cadastro SQL).
- **Encoding:** `latin1` no CSV; tem mojibake conhecido em colunas de texto (corrigido pelo `fix_iptu_encoding.py`).
- **Headers críticos confirmados:**
  - `NUMERO DO CONTRIBUINTE` → normalizado para `SQL` (11 dígitos)
  - `CEP DO IMOVEL` → normalizado para `CEP` (8 dígitos) + `CEP_PREFIX_5`
  - `NOME DE LOGRADOURO DO IMOVEL` → `LOGRADOURO`
  - `NUMERO DO IMOVEL` → `NUMERO`
  - `TIPO DE USO DO IMOVEL`, `TIPO DE PADRAO DA CONSTRUCAO`, `BAIRRO DO IMOVEL`
- **Ação obrigatória:** inspeção completa de headers (NÃO carregar tudo na memória; usar `nrows=100` ou ler primeiras linhas via streaming).

### 2.2 ITBI
- **Granularidade:** 1 linha por transação (guia de ITBI paga).
- **Encoding:** texto vem limpo dos `.xlsx` (sem mojibake).
- **Fragmentação:** 5 arquivos × ~12 abas mensais cada = ~60 abas a consolidar.
- **Heterogeneidade estrutural conhecida (do `consolidate_itbi.py`):**
  - 2022: coluna `ACC (IPTU)` duplicada (descrição + ano)
  - 2023/2025: colunas separadas `Descrição do padrão (IPTU)` + `ACC (IPTU)` (ano)
  - Algumas abas vêm SEM header → fallback para headers padrão.
- **Chave de join:** `N° do Cadastro (SQL)` → normalizar para `SQL` (11 dígitos).

### 2.3 Chaves de Join Identificadas
| Campo lógico | IPTU (origem) | ITBI (origem) | Normalização |
|---|---|---|---|
| **SQL** (PK) | `NUMERO DO CONTRIBUINTE` | `N° do Cadastro (SQL)` | string, 11 dígitos, zero-pad |
| CEP (FK secundária) | `CEP DO IMOVEL` | `CEP` | string, 8 dígitos, zero-pad |
| SETOR (derivado) | `SQL[:3]` | `SQL[:3]` | derivado pós-normalização |
| QUADRA (derivado) | `SQL[3:6]` | `SQL[3:6]` | derivado pós-normalização |

---

## 3. Data Preparation (CRISP-DM Fase 3) — **Plano Executivo**

### Etapa 3.1 — Inspeção Não-Destrutiva do IPTU
1. Rodar `inspect_iptu.py` (já existente) para confirmar encoding/sep.
2. Estender: ler `nrows=1000` com `dtype=str` e listar **TODAS** as colunas + tipos inferidos + cardinalidade.
3. Salvar amostra (`iptu_sample_1000.parquet`) para iteração rápida.
4. **Output:** `01_iptu_headers_report.md`

### Etapa 3.2 — IPTU: CSV → Parquet (chunked)
1. Executar `optimize_iptu_2025.py` (já preparado; chunks de 500k).
2. **Validação pós-carga:** contagem total de linhas vs. `wc -l` do CSV.
3. **Output:** `iptu_2025.parquet`

### Etapa 3.3 — IPTU: Correção de Encoding
1. Executar `fix_iptu_encoding.py` sobre o parquet gerado.
2. **Validação:** amostrar valores únicos em `BAIRRO DO IMOVEL` antes/depois.
3. **Output:** `iptu_2025.parquet` (sobrescrito, encoding corrigido)

### Etapa 3.4 — ITBI: Consolidação Multi-Arquivo/Multi-Aba
1. Executar `consolidate_itbi.py` (já trata variação anual de schema).
2. **Validação:** soma de linhas por (ano × mês) deve casar com contagem direta das abas.
3. **Output:** `itbi_consolidated.parquet`

### Etapa 3.5 — Conformação de Tipos (pré-join)
Tabela de tipagem-alvo para colunas críticas:

| Coluna | Tipo final | Tratamento |
|---|---|---|
| `SQL` | `string` (11 chars) | `zfill(11)`, regex `[^0-9]` removido |
| `CEP` | `string` (8 chars) | `zfill(8)`, regex `[^0-9]` removido |
| `Data de Transação` (ITBI) | `datetime64[ns]` | parse com `dayfirst=True` |
| Valores monetários | `float64` | substituir `,` por `.`, remover `R$` |
| Áreas (m²) | `float64` | idem monetário |
| Categóricas (uso, padrão, bairro) | `category` | normalizar caixa + trim |

### Etapa 3.6 — Validação Coluna-a-Coluna (registro auditável)
Para cada coluna, gerar em `validation_report.json`:
```
{
  "coluna": "...",
  "dtype": "...",
  "n_total": N,
  "n_nulos": N,
  "n_unicos": N,
  "amostra_valores": [...],
  "min", "max" (se numérico),
  "alertas": ["mojibake detectado", "valores fora de range", ...]
}
```
**Output:** `02_validation_per_column.md` + `validation_report.json`

### Etapa 3.7 — Join SQL via DuckDB (FULL OUTER JOIN)
**Decisão confirmada:** **FULL OUTER JOIN**. Nenhum SQL pode ser descartado. ITBIs sem IPTU correspondente em 2025 permanecem na base (imóveis demolidos/extintos ainda carregam informação válida de Setor/Quadra/Lote).

1. Engine: **DuckDB sobre Parquet** (SQL nativo, sem ETL extra).
2. Query base:
```sql
CREATE TABLE base_unificada AS
SELECT
    COALESCE(iptu.SQL, itbi.SQL) AS SQL,
    SUBSTR(COALESCE(iptu.SQL, itbi.SQL), 1, 3) AS SETOR,
    SUBSTR(COALESCE(iptu.SQL, itbi.SQL), 4, 3) AS QUADRA,
    SUBSTR(COALESCE(iptu.SQL, itbi.SQL), 7, 3) AS LOTE,
    iptu.* EXCLUDE (SQL),
    itbi.* EXCLUDE (SQL),
    CASE
        WHEN iptu.SQL IS NOT NULL AND itbi.SQL IS NOT NULL THEN 'AMBOS'
        WHEN iptu.SQL IS NOT NULL THEN 'SO_IPTU'
        WHEN itbi.SQL IS NOT NULL THEN 'SO_ITBI'
    END AS origem_match
FROM 'iptu_2025.parquet' iptu
FULL OUTER JOIN 'itbi_consolidated.parquet' itbi USING (SQL);
```
3. **Métricas de qualidade do join (registrar no relatório):**
   - `AMBOS`: SQL presente em IPTU 2025 + tem transação ITBI
   - `SO_IPTU`: imóvel ativo sem transação no período (esperado: maioria)
   - `SO_ITBI`: imóvel com transação mas sem IPTU 2025 (demolido/desmembrado/extinto)
   - Distribuição de transações por SQL (média/mediana/máx — análise 1:N)
4. **Output:** `base_unificada.parquet` + `iptu_itbi.duckdb`

### Etapa 3.8 — Integridade de Tipos por Coluna (anti-incongruência)
Validação rigorosa para detectar casos como **"ano do imóvel com string no lugar de inteiro"**.

Para cada coluna numérica/data esperada, rodar:
1. Tentativa de conversão `pd.to_numeric(errors='coerce')` ou `pd.to_datetime(errors='coerce')`.
2. Linhas onde a conversão falhou → isoladas em `incongruencias/{coluna}.parquet` com SQL + valor original + motivo.
3. Decisão por coluna:
   - **Numéricas (valores, áreas, anos):** strings não-conversíveis → NaN + log; valor original preservado em coluna `_raw`.
   - **Datas:** parse tolerante (`dayfirst=True`); falha → NaT + log.
   - **Categóricas:** normalizar caixa, trim, remover acentos duplicados; valores únicos < 50 → `category`.
   - **SQL/CEP:** **NUNCA descartar** — apenas marcar `flag_sql_invalido` / `flag_cep_invalido`.

**Output:** `incongruencias/` (uma pasta por coluna problemática) + `03_integridade_tipos.md`

---

## 4. Modeling & Evaluation (CRISP-DM Fases 4-5)

**Fora do escopo desta entrega de preparação**, mas a base estará pronta para:
- Análise exploratória (EDA) em notebook Jupyter
- Modelagem preditiva (ex.: prever valor de transação a partir de atributos IPTU)
- Geoestatística (se acoplar geocoding por CEP+logradouro)

---

## 5. Deployment (CRISP-DM Fase 6) — Entregáveis Finais

| Artefato | Formato | Caminho |
|---|---|---|
| Base IPTU limpa | Parquet | `iptu_2025.parquet` |
| Base ITBI consolidada | Parquet | `itbi_consolidated.parquet` |
| Base unificada (join) | Parquet | `base_unificada.parquet` |
| Banco analítico | DuckDB | `iptu_itbi.duckdb` (opcional) |
| Plano de execução | Markdown | `PLANO_CRISP_DM.md` (este arquivo) |
| Log de execução | Markdown | `EXECUCAO_LOG.md` |
| Relatório de headers IPTU | Markdown | `01_iptu_headers_report.md` |
| Validação coluna-a-coluna | Markdown + JSON | `02_validation_per_column.md` + `validation_report.json` |
| Relatório final CRISP-DM | Markdown | `RELATORIO_FINAL.md` |

---

## 6. Cronograma Sugerido (sequencial, dependências entre etapas)

| Ordem | Etapa | Duração estimada | Bloqueador |
|---|---|---|---|
| 1 | 3.1 Inspeção IPTU | 5 min | — |
| 2 | 3.2 IPTU → Parquet | 10–20 min | 3.1 |
| 3 | 3.3 Fix encoding IPTU | 5 min | 3.2 |
| 4 | 3.4 Consolidação ITBI | 10 min | — (paralelo a IPTU) |
| 5 | 3.5 Conformação tipos | 10 min | 3.3 + 3.4 |
| 6 | 3.6 Validação coluna-a-coluna | 15 min | 3.5 |
| 7 | 3.7 Join DuckDB | 5 min | 3.6 |
| 8 | 3.8 Quarentena divergências | 10 min | 3.7 |
| 9 | Relatório final | 20 min | tudo acima |

---

## 7. Decisões Confirmadas (2026-05-28)

- [x] **Formato final:** **Parquet + DuckDB** ✓
- [x] **Escopo temporal:** IPTU 2025 × ITBI 2022–2026, cardinalidade **1:N** (1 imóvel × N transações). Consolidar ITBI **primeiro**, depois join.
- [x] **Chave de join principal:** `SQL` (11 dígitos, zero-pad).
- [x] **Tipo de join:** **FULL OUTER JOIN**. Nenhum SQL pode ser descartado — ITBIs sem IPTU 2025 são mantidos (Setor/Quadra/Lote ainda são informação válida).
- [x] **Documentação:** todas as padronizações aplicadas devem ser registradas em `04_padronizacoes_aplicadas.md` para a apresentação final.
- [x] **Integridade de tipos:** checagem obrigatória coluna-a-coluna com isolamento de incongruências (ex.: string em coluna de ano) em `incongruencias/`.
- [ ] **Geocoding:** fora do escopo atual — postergado para Fase 2.

---

## 7.1 Documentação Obrigatória de Padronizações (entrega para apresentação)

Arquivo `04_padronizacoes_aplicadas.md` deve registrar, para cada transformação:

| Item | Antes | Depois | Justificativa | Linhas afetadas |
|---|---|---|---|---|
| Encoding IPTU texto | mojibake (`SÃƒO PAULO`) | UTF-8 (`SÃO PAULO`) | leitura latin1 → re-decode utf-8 | N |
| SQL IPTU | `1234567` (inteiro) | `'00001234567'` (string 11d) | preservar zeros à esquerda + chave de join | N |
| SQL ITBI | `'1.0023e+10'` | `'10023000000'` (string 11d) | normalização de notação científica | N |
| CEP | `'01310-100'` ou `'1310100'` | `'01310100'` (string 8d) | join secundário consistente | N |
| Data ITBI | `'15/03/2024'` (str) | `datetime64[ns]` | filtragem temporal | N |
| Valores R$ | `'R$ 1.500,00'` | `1500.00` (float64) | agregações numéricas | N |
| Áreas m² | `'120,50'` | `120.50` (float64) | cálculos numéricos | N |
| ITBI schema 2022 | `ACC (IPTU)` duplicada | `ACC (IPTU)` + `ACC (IPTU)(Year)` | uniformização inter-anual | N |
| Categóricas | livre + caixa mista | trim + upper + `category` | dedup e memória | N |

---

## 8. Princípios de Execução

1. **Não destrutivo:** todos os arquivos originais em `iptu/` e `itbi/` permanecem intocados.
2. **Reprodutibilidade:** cada etapa = script Python versionável + log markdown.
3. **Auditabilidade:** validações persistidas em JSON estruturado.
4. **Performance:** chunked reading sempre que > 500MB; Parquet para todo armazenamento intermediário; DuckDB para queries analíticas.
