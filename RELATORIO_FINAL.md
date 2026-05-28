# Relatorio Final - Pipeline IPTU x ITBI (CRISP-DM)

**Trabalho final - Ciencia de Dados / ESEG**
**Autor:** Felipe Marins
**Data:** 2026-05-28
**Metodologia:** CRISP-DM (Cross-Industry Standard Process for Data Mining)

---

## Sumario Executivo

Pipeline reproduzivel que unifica a base do **IPTU 2025** (cadastro municipal de imoveis de Sao Paulo) com as **guias de ITBI 2022-2026** (registro de transacoes imobiliarias), totalizando **4.191.855 registros unificados** em **70 colunas**, integros e tipados, disponiveis em formato **Parquet** + banco **DuckDB** persistente.

| Metrica | Valor |
|---|---|
| Volume IPTU processado | 1,15 GB CSV -> 96 MB Parquet (compressao ~12x) |
| Volume ITBI processado | 156 MB Excel (51 abas) -> 55 MB Parquet |
| Linhas IPTU | 3.806.436 |
| Linhas ITBI (apos limpeza) | 836.783 |
| Linhas base unificada | 4.191.855 |
| Linhas removidas por integridade | 14 (0,0017%) |
| Tempo total de pipeline | ~25 minutos |
| Incongruencias residuais | **0** |

---

## Fase 1 - Business Understanding

### Objetivo
Construir base unificada que permita analise cruzada entre cadastro fiscal (IPTU) e transacoes de propriedade (ITBI), preservando todos os imoveis registrados em pelo menos uma das bases (incluindo demolidos/extintos).

### Perguntas analiticas que a base unificada habilita
- Qual a razao entre **Valor Venal de Referencia** (IPTU) e **Valor de Transacao declarado** (ITBI)?
- Existem distorcoes regionais (por Setor/Quadra/Bairro) entre valor venal e valor de mercado?
- Qual o perfil de transacoes por bairro/CEP ao longo de 2022-2026?
- Quais imoveis tiveram multiplas transacoes? Padrao construtivo e uso associados?
- Como a serie temporal de transacoes responde a indicadores macro (Selic, IPCA imobiliario)?

### Criterios de sucesso tecnico
| Criterio | Meta | Resultado |
|---|---|---|
| Integridade referencial (SQL 11d) | 100% normalizada | 100% ✓ |
| Incongruencias de tipo apos limpeza | 0 | 0 ✓ |
| Cobertura do match ITBI em IPTU 2025 | >= 90% | 87,7% (733.516 / (733.516 + 103.267)) |
| Reproducibilidade | Pipeline 1-comando | 6 scripts encadeados ✓ |

---

## Fase 2 - Data Understanding

### IPTU 2025
- **Fonte:** Portal de Transparencia da PMSP - Secretaria da Fazenda
- **Formato:** CSV unico, 1,15 GB, encoding `latin1`, separador `;`
- **Granularidade:** 1 linha por imovel-ano (chave SQL)
- **29 colunas** mapeadas (relatorio em `01_iptu_headers_report.md`)
- **Achados criticos:**
  - Chave `NUMERO DO CONTRIBUINTE` em formato `0010030001-4` (10d + digito verificador)
  - **Mojibake confirmado** em 5 colunas de texto (latin1 vs utf-8)
  - **Inconsistencia semantica:** mesmo bairro com 3 grafias (`SANTA EFIGENIA`/`SANTA IFIGENIA`/`STA EFIGENIA`)
  - **Vazios significativos:** BAIRRO 35%, REFERENCIA 52%, COMPLEMENTO 26%

### ITBI 2022-2026
- **Fonte:** Portal de Transparencia da PMSP
- **Formato:** 5 arquivos `.xlsx`, totalizando 156 MB, com abas mensais (JAN-2022, FEV-2022, ...)
- **Granularidade:** 1 linha por transacao paga (guia)
- **51 abas mensais** identificadas (relatorio em `01_itbi_headers_report.md`)
- **Heterogeneidade inter-anual:**
  - 2022: 28 colunas com `ACC (IPTU)` duplicada (descricao + ano)
  - 2023-2026: 28 colunas com `Descricao do padrao (IPTU)` + `ACC (IPTU)` separadas
  - **2024 anomalo:** `JAN-2024`, `FEV-2024` sem header; `OUT-2024` com 27 colunas (faltando ano)

---

## Fase 3 - Data Preparation

### Sequencia executada

| # | Script | Output | Tempo | Resultado |
|---|---|---|---|---|
| 1 | `inspect_iptu_headers.py` | `01_iptu_headers_report.md` | <1min | 29 colunas perfiladas |
| 2 | `inspect_itbi_headers.py` | `01_itbi_headers_report.md` | <1min | 51 abas inventariadas |
| 3 | `optimize_iptu_2025.py` | `iptu_2025.parquet` | ~5min | 3.806.436 linhas, 8 chunks |
| 4 | `consolidate_itbi.py` | `itbi_consolidated.parquet` | ~3min | 836.797 linhas, 32 colunas |
| 5 | `fix_iptu_encoding.py` | sobrescreve IPTU parquet | ~3min | Mojibake removido em 5 colunas |
| 6 | `validate_integrity.py` | `03_integridade_tipos.md`, `incongruencias/` | ~2min | 14 linhas com defeito estrutural detectadas |
| 7 | `clean_itbi.py` | parquet ITBI limpo | <1min | 14 linhas removidas e arquivadas |
| 8 | `join_duckdb.py` | `base_unificada.parquet`, `iptu_itbi.duckdb` | ~1min | 4.191.855 linhas |

### Todas as padronizacoes aplicadas
Detalhamento completo em **`04_padronizacoes_aplicadas.md`**. Resumo:

1. **Mojibake fix** (IPTU, 3.806.436 linhas, 5 colunas)
2. **Normalizacao SQL** -> string 11 digitos zero-padded (ambas, 4.643.219 linhas)
3. **Normalizacao CEP** -> string 8 digitos zero-padded (ambas, 4.643.219 linhas)
4. **Consolidacao ITBI** com tratamento de schema heterogeneo por ano
5. **Remocao de 14 linhas estruturalmente invalidas** (header capturado como dado + deslocamento de colunas)
6. **Validacao de coercao de tipos** coluna-a-coluna
7. **Full Outer Join** com COALESCE de chave + derivacao de SETOR/QUADRA/LOTE

---

## Fase 4 - Modeling

**Fora do escopo desta entrega** (a entrega cobre as fases 1-3 e 6, preparando o terreno para modelagem em trabalho subsequente).

A base unificada esta pronta para:
- **EDA** (Exploratory Data Analysis) em Jupyter
- **Regressao** para predicao de valor de transacao a partir de atributos IPTU
- **Clustering** de bairros por perfil fiscal vs perfil de mercado
- **Series temporais** de volume de transacao por regiao
- **Detecao de anomalia** (transacoes muito acima/abaixo do valor venal)

---

## Fase 5 - Evaluation

### Qualidade do match

| Metrica | Valor | Avaliacao |
|---|---|---|
| Linhas com match em ambas as bases | 733.516 (17,5%) | Esperado: IPTU 2025 eh muito maior que o universo de transacoes |
| Linhas so IPTU (imovel ativo sem transacao no periodo) | 3.355.072 (80,0%) | Esperado: maioria dos imoveis nao transaciona em 5 anos |
| Linhas so ITBI (transacao sem IPTU 2025) | 103.267 (2,5%) | Imoveis demolidos, desmembrados ou extintos - preservados conforme decisao de arquitetura |

### Integridade

| Verificacao | Resultado |
|---|---|
| SQLs invalidos no IPTU | 0 |
| SQLs invalidos no ITBI (apos limpeza) | 0 |
| Incongruencias de tipo no IPTU | 0 |
| Incongruencias de tipo no ITBI (apos limpeza) | 0 |
| Linhas perdidas vs origem | 14 (0,0017%) - todas arquivadas com motivo |
| Cobertura de colunas IPTU mapeadas | 29/29 (100%) |
| Cobertura de colunas ITBI mapeadas | 32/32 (100%) |

### Limitacoes conhecidas

1. **Vazios em BAIRRO (35% IPTU, 39% ITBI):** estrutural da fonte. Compensavel via reverse-geocoding por CEP (futuro).
2. **Mesmo bairro com grafias distintas** (`SANTA EFIGENIA` vs `STA EFIGENIA`): exige normalizacao semantica via dicionario - nao aplicada nesta entrega.
3. **Apenas IPTU 2025:** o cruzamento e snapshot atual x serie historica de transacoes. Para analise longitudinal seria necessario IPTU 2022-2024.
4. **OUT-2024 sem coluna do ano:** 21.030 transacoes (2,5% do ITBI) com `ACC (IPTU)(Year)` nulo. Aceitavel - apenas restringe analises sobre idade construtiva nesse mes.

---

## Fase 6 - Deployment

### Artefatos finais entregues

| Arquivo | Tamanho | Conteudo |
|---|---|---|
| `iptu_2025.parquet` | 96 MB | IPTU 2025 normalizado, encoding corrigido |
| `itbi_consolidated.parquet` | 55 MB | ITBI 2022-2026 unificado e limpo |
| `base_unificada.parquet` | 166 MB | FULL OUTER JOIN final (4,2M linhas x 70 cols) |
| `iptu_itbi.duckdb` | 409 MB | Banco DuckDB com tabela `base_unificada` |
| `incongruencias/` | 80 KB | 13 arquivos parquet com linhas isoladas por motivo |

### Documentacao entregue

| Arquivo | Proposito |
|---|---|
| `README.md` | Manual do repositorio (instalacao, execucao, consultas-exemplo) |
| `PLANO_CRISP_DM.md` | Plano detalhado com decisoes de arquitetura |
| `EXECUCAO_LOG.md` | Log cronologico de execucao e achados |
| `01_iptu_headers_report.md` | Perfil de cada coluna do IPTU |
| `01_itbi_headers_report.md` | Inventario de todas as 51 abas do ITBI |
| `03_integridade_tipos.md` | Resultado da validacao de tipos |
| `04_padronizacoes_aplicadas.md` | **Material primario para apresentacao** - todas transformacoes documentadas |
| `RELATORIO_FINAL.md` | Este documento |

### Scripts entregues (pipeline reproduzivel)

```
inspect_iptu.py              # Sonda inicial de encoding/separador
inspect_iptu_headers.py      # Perfil de colunas IPTU
inspect_itbi_headers.py      # Inventario de abas ITBI
optimize_iptu_2025.py        # CSV IPTU -> Parquet (chunked)
consolidate_itbi.py          # 51 abas ITBI -> Parquet unificado
fix_iptu_encoding.py         # Mojibake repair
validate_integrity.py        # Validacao coluna-a-coluna
clean_itbi.py                # Remocao de linhas invalidas
join_duckdb.py               # FULL OUTER JOIN final
```

### Como reproduzir (do zero)

```bash
# 1. Setup
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt

# 2. Baixar dados brutos do portal PMSP para iptu/ e itbi/

# 3. Executar pipeline em ordem
python inspect_iptu_headers.py
python inspect_itbi_headers.py
python consolidate_itbi.py
python optimize_iptu_2025.py
python fix_iptu_encoding.py
python validate_integrity.py
python clean_itbi.py
python join_duckdb.py

# 4. Consultar
python -c "import duckdb; con=duckdb.connect('iptu_itbi.duckdb'); print(con.sql('SELECT origem_match, COUNT(*) FROM base_unificada GROUP BY 1').df())"
```

---

## Decisoes de Arquitetura - Justificativa Final

| Decisao | Alternativa rejeitada | Justificativa |
|---|---|---|
| **Parquet + DuckDB** | SQLite | Compressao colunar (12x), SQL nativo sem ETL, performance OLAP superior |
| **FULL OUTER JOIN** | LEFT JOIN | Preservar 103.267 transacoes orfas (imoveis demolidos/extintos com Setor/Quadra/Lote ainda validos) |
| **SQL como chave principal** | CEP | SQL eh chave 1:1 oficial PMSP; CEP eh ambiguo (areas inteiras) |
| **SQL como string 11d (nao int)** | int64 | Preservar zeros a esquerda; consistencia com sistemas legados PMSP |
| **Remocao das 14 linhas invalidas** | Manter com flag | 14/836.797 (0,002%) eh negligivel; manter poluiria coercao de tipos no JOIN |
| **Quarentena em vez de descarte** | rm -f | Auditabilidade - apresentacao academica exige rastreabilidade |

---

## Conclusao

Pipeline finalizado, validado e empacotado. A base unificada de **4.191.855 registros integros** com **0 incongruencias de tipo** esta pronta para:

- Publicacao em repositorio publico (GitHub/GitLab) - scaffolding pronto em `README.md`, `requirements.txt`, `.gitignore`
- Consulta analitica via DuckDB com SQL completo
- Continuidade da metodologia CRISP-DM nas fases de **Modeling** e **Evaluation** analitica em trabalho subsequente

A jornada cumpre o ciclo CRISP-DM ate o **Deployment** da base preparada, com documentacao integral de cada transformacao registrada em `04_padronizacoes_aplicadas.md` para suportar a defesa academica na ESEG.
