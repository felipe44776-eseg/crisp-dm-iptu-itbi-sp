# Log de Execução — Projeto CRISP-DM IPTU × ITBI

Registro cronológico do que foi executado, decidido e observado.

---

## 2026-05-28 — Sessão 1: Planejamento

### Ações
- Mapeamento da pasta `C:\users\supor\documents\eseg\Datas1`.
- Leitura dos 4 scripts Python preexistentes (`inspect_iptu.py`, `optimize_iptu_2025.py`, `fix_iptu_encoding.py`, `consolidate_itbi.py`).
- Identificação de chave de join: `SQL` 11 dígitos (presente em ambas as bases após normalização).
- Identificação de chave secundária: `CEP` 8 dígitos.

### Decisões
- **Plano CRISP-DM criado:** `PLANO_CRISP_DM.md`.
- **Recomendação de formato:** Parquet (armazenamento) + DuckDB (queries SQL). Aguardando confirmação do usuário.
- **Princípio:** não tocar nos arquivos originais; todo output em raiz ou subpasta dedicada.

### Observações Técnicas
- IPTU 2025 = 1.15 GB → exige chunked reading (já implementado no script).
- ITBI 2022 tem layout diferente de 2023+ (coluna `ACC (IPTU)` duplicada) — já tratado em `consolidate_itbi.py`.
- Encoding `latin1` no IPTU CSV gera mojibake nas colunas de texto — já tratado em `fix_iptu_encoding.py`.

### Pendências (próxima sessão)
- [x] Usuário confirmou formato: **Parquet + DuckDB**.
- [x] Usuário confirmou join: **FULL OUTER JOIN**, SQL como chave principal, ITBI consolidado primeiro.
- [x] Usuário exigiu documentação completa de padronizações para apresentação final.
- [x] Usuário exigiu checagem rigorosa de incongruência de tipos (ex.: string em coluna de ano).

---

## 2026-05-28 — Sessão 2: Início da Execução

### Decisões aplicadas ao plano
- Seção 3.7 reescrita: `LEFT JOIN` → `FULL OUTER JOIN` com `COALESCE(iptu.SQL, itbi.SQL)`.
- Adicionada coluna derivada `origem_match` (`AMBOS` / `SO_IPTU` / `SO_ITBI`).
- Adicionada extração de `LOTE` (`SQL[6:9]`) além de Setor/Quadra.
- Seção 3.8 reformulada: detecção de incongruências por coluna com isolamento (não descarte).
- Nova Seção 7.1: tabela de padronizações para entrega de apresentação.

### Ordem de execução acordada
1. Consolidar ITBI primeiro (Etapa 3.4)
2. Processar IPTU (Etapas 3.1 → 3.3)
3. Validação coluna-a-coluna em ambos (Etapas 3.5 + 3.6 + 3.8)
4. FULL OUTER JOIN (Etapa 3.7)
5. Relatório final

### Inspeção concluída — Achados Críticos

**IPTU (29 colunas, amostra 5000 linhas):**
- Chave: `NUMERO DO CONTRIBUINTE` formato `0010030001-4` (10d + dígito verificador) → vira 11d limpo. ✓
- Mojibake confirmado em colunas de texto (`SANTA EFIGENIA`, `PrÃ©dio`, `nÃ£o`).
- Inconsistência semântica: mesmo bairro grafado de 3 formas (`SANTA EFIGENIA`, `SANTA IFIGENIA`, `STA EFIGENIA`) — exige normalização posterior.
- Vazios significativos: `BAIRRO DO IMOVEL` 33% vazio, `REFERENCIA DO IMOVEL` 48% vazio.
- Colunas numéricas com zero-padding legado (`00013`, `0000136`) — preservar como string ou converter? Decisão: converter para int após validação.
- 8 colunas potencialmente categóricas (uso, padrão, tipo de terreno) — candidatas a `category` dtype.

**ITBI (51 abas mensais distribuídas em 5 arquivos):**
- 2022: ACC duplicada (`ACC (IPTU)` desc + `ACC (IPTU).1` ano) — tratado pelo script existente.
- 2023/2025/2026: `Descrição do padrão (IPTU)` separada de `ACC (IPTU)` ano — tratado.
- **2024 ANÔMALO:**
  - `JAN-2024`: 28 colunas, **sem header** → fallback de schema padrão funciona.
  - `OUT-2024`: **27 colunas, sem header** → falta a coluna `ACC (IPTU)` (ano da construção). Será preenchida com NaN para esse mês. Verificado que as outras 27 colunas batem com o layout padrão (campo ausente é apenas o ano).
- Conclusão: `consolidate_itbi.py` existente trata tudo corretamente. OK para executar.

**Diagnóstico técnico final pré-execução pesada:**
- Total esperado de abas a consolidar: 51.
- Tempo estimado: ITBI ~5 min, IPTU ~15-20 min (1.15GB chunked), fix encoding ~3 min.

---

## 2026-05-28 — Sessão 3: Execução Completa

### Pipeline executado com sucesso

| Etapa | Output | Métrica |
|---|---|---|
| `optimize_iptu_2025.py` | `iptu_2025.parquet` | 3.806.436 linhas, 96 MB (de 1.15 GB CSV) |
| `consolidate_itbi.py` | `itbi_consolidated.parquet` | 836.797 linhas, 55 MB (de 156 MB xlsx) |
| `fix_iptu_encoding.py` | sobrescreve IPTU | Mojibake removido em 5 colunas |
| `validate_integrity.py` (1ª rodada) | `03_integridade_tipos.md` | Detectou 14 linhas com defeito estrutural no ITBI |
| `clean_itbi.py` | sobrescreve ITBI | 14 linhas removidas, arquivadas em `incongruencias/itbi_linhas_removidas.parquet` |
| `validate_integrity.py` (2ª rodada) | confirmação | **0 incongruências em ambas as bases** |
| `join_duckdb.py` | `base_unificada.parquet` + `iptu_itbi.duckdb` | 4.191.855 linhas, 70 colunas |

### Achados de qualidade (ITBI)

**14 linhas estruturalmente inválidas** detectadas e removidas:
- **3 linhas tipo A** (header capturado como dado): JAN-2024, FEV-2024, OUT-2024
- **11 linhas tipo B** (deslocamento de coluna na origem): espalhadas em 8 meses entre 2023-2026

Impacto: 0,0017% do total — negligível estatisticamente, crítico para integridade de tipos no join.

### Distribuição final do match (FULL OUTER JOIN)

| origem_match | Linhas | % |
|---|---|---|
| SO_IPTU (imóvel ativo sem transação) | 3.355.072 | 80,04% |
| AMBOS (com IPTU + transação) | 733.516 | 17,50% |
| SO_ITBI (transação sem IPTU 2025) | 103.267 | 2,46% |

### Multiplicidade 1:N
- SQLs com mais de 1 transação: 60.811
- Máx transações em um único SQL: **1.937** (provável grande condomínio)
- Média de transações por SQL ativo: 1,79

### Entregáveis para o repo
- 8 scripts Python reprodutíveis
- 9 documentos markdown (PLANO, LOG, RELATORIO, 4 relatórios técnicos, README)
- 4 artefatos de dados (3 parquets + 1 duckdb)
- 13 arquivos de incongruências isoladas
- `requirements.txt`, `.gitignore`, README pronto para `git init && git push`

### Pipeline encerrado em 2026-05-28 ~12:35
