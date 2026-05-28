# Padronizacoes Aplicadas - Pipeline IPTU x ITBI

Documento de referencia para a apresentacao final na ESEG. Lista, item a item, toda transformacao de dados aplicada entre a forma bruta e a base unificada, com **antes**, **depois**, **justificativa** e **volumetria**.

**Pipeline:**
`raw CSV/XLSX` -> `optimize_iptu_2025.py` / `consolidate_itbi.py` -> `fix_iptu_encoding.py` -> `validate_integrity.py` -> `clean_itbi.py` -> `join_duckdb.py` -> `base_unificada.parquet`

---

## 1. Encoding e Mojibake (IPTU)

| Item | Detalhe |
|---|---|
| **Origem** | CSV bruto em `latin1` |
| **Problema** | Quando exportado para Parquet, sequencias multi-byte de UTF-8 (ex: `'ã'` = `0xC3 0xA3`) ficaram codificadas como dois caracteres latin1 (`'Ã£'`) |
| **Antes** | `BAIRRO: 'SÃƒO PAULO'`, `TIPO DE USO: 'PrÃ©dio de apartamento'` |
| **Depois** | `BAIRRO: 'SAO PAULO'`, `TIPO DE USO: 'Predio de apartamento'` |
| **Tecnica** | `text.encode('latin1').decode('utf-8')` aplicado por unique-value (otimizacao) |
| **Colunas afetadas** | `TIPO DE USO DO IMOVEL`, `TIPO DE PADRAO DA CONSTRUCAO`, `NOME DE LOGRADOURO DO IMOVEL`, `BAIRRO DO IMOVEL`, `LOGRADOURO` |
| **Linhas processadas** | 3.806.436 |
| **Script** | `fix_iptu_encoding.py` |

---

## 2. Normalizacao da Chave SQL (Numero de Cadastro)

| Item | Detalhe |
|---|---|
| **IPTU - antes** | `NUMERO DO CONTRIBUINTE: '0010030001-4'` (formato com hifen e digito verificador) |
| **ITBI - antes** | `N° do Cadastro (SQL): 10030001` (inteiro, sem zeros a esquerda) ou notacao cientifica |
| **Depois (ambas)** | `SQL: '00100300014'` (string 11 digitos zero-padded) |
| **Tecnica** | `str.replace(r'[^0-9]', '').zfill(11)` |
| **Justificativa** | Padrao oficial PMSP para chave de imovel. Necessario para o JOIN funcionar e para preservar zeros a esquerda |
| **Derivacao** | A partir do SQL limpo, criadas colunas `SETOR = SQL[0:3]`, `QUADRA = SQL[3:6]`, `LOTE_K = SQL[6:11]` (no JOIN final) |
| **Linhas IPTU** | 3.806.436 |
| **Linhas ITBI** | 836.783 |
| **Scripts** | `optimize_iptu_2025.py` (IPTU), `consolidate_itbi.py` (ITBI) |

---

## 3. Normalizacao do CEP

| Item | Detalhe |
|---|---|
| **Antes (IPTU)** | `CEP DO IMOVEL: '01310-001'` (com hifen) |
| **Antes (ITBI)** | `CEP: 1310001` (inteiro, sem zero a esquerda) ou `'01310-001'` |
| **Depois** | `CEP: '01310001'` (string 8 digitos zero-padded) |
| **Tecnica** | `str.replace(r'[^0-9]', '').zfill(8)` |
| **Derivacao adicional** | `CEP_PREFIX_5 = CEP[0:5]` (para buscas por regiao - apenas no IPTU) |
| **Linhas afetadas** | 3.806.436 (IPTU) + 836.783 (ITBI) |
| **Scripts** | `optimize_iptu_2025.py`, `consolidate_itbi.py` |

---

## 4. Consolidacao do ITBI - Heterogeneidade Inter-Anual

| Ano | Layout original | Tratamento |
|---|---|---|
| 2022 | 28 colunas. Coluna `ACC (IPTU)` aparece DUPLICADA (pandas adiciona sufixo `.1`): `[..., 'Padrão (IPTU)', 'ACC (IPTU)', 'ACC (IPTU).1']`. Primeira = descricao do padrao; segunda = ano | `'ACC (IPTU).1'` renomeada para `'ACC (IPTU)(Year)'` |
| 2023 | 28 colunas. Layout corrigido: `[..., 'Padrão (IPTU)', 'Descrição do padrão (IPTU)', 'ACC (IPTU)']` onde `ACC (IPTU)` agora eh o ano | `'Descrição do padrão (IPTU)'` -> `'ACC (IPTU)'` (descricao); `'ACC (IPTU)'` -> `'ACC (IPTU)(Year)'` |
| 2024 | Idem 2023, MAS: `JAN-2024` e `FEV-2024` sem header (28 cols), `OUT-2024` sem header E com 27 cols (faltando a coluna do ano) | Fallback: detecta ausencia de header e atribui schema padrao. Linhas onde a primeira linha do Excel ERA o header foram removidas posteriormente |
| 2025 | Idem 2023 | Sem tratamento especial |
| 2026 (parcial) | Idem 2023 | Sem tratamento especial |

**Total consolidado:** 51 abas mensais x 5 arquivos = **836.797 linhas** (antes da limpeza estrutural)

**Script:** `consolidate_itbi.py`

---

## 5. Remocao de Linhas Estruturalmente Invalidas (ITBI)

Apos validacao coluna-a-coluna, foram identificadas **14 linhas** com problemas estruturais inerentes a fonte. Removidas do parquet principal e arquivadas em `incongruencias/itbi_linhas_removidas.parquet`.

### Tipo A: Header capturado como dado (3 linhas)

Em sheets sem header (JAN-2024, FEV-2024, OUT-2024), a primeira linha do Excel ERA o header, mas foi tratada como dado pelo pandas. Resultado: linhas onde TODOS os campos contem o texto literal do nome da coluna.

| Identificacao | Criterio | Quantidade |
|---|---|---|
| Heuristica | `N° do Cadastro (SQL)` literalmente igual a `'N° do Cadastro (SQL)'` | 3 |

### Tipo B: Deslocamento de colunas na origem (11 linhas)

Linhas onde o arquivo Excel da PMSP tem **defeito de alinhamento**: valores deslocados de uma coluna em relacao ao header. Exemplo concreto:

```
Esperado: Valor de Transacao = 850000.00
Encontrado: Valor de Transacao = 'HELENO LOURENCO DA SILVA'  (nome do comprador!)
            Data de Transacao = '2-Escritura publica de compra e venda'  (texto da natureza!)
```

| Identificacao | Criterio | Quantidade |
|---|---|---|
| Heuristica | `Valor de Transação` nao-numerico apos limpeza | 11 |

### Distribuicao das remocoes por arquivo/mes

```
GUIAS-DE-ITBI-PAGAS-2023.xlsx  FEV-2023   1  (shift)
                               OUT-2023   1  (shift)
GUIAS-DE-ITBI-PAGAS-2024.xlsx  JAN-2024   1  (header como dado)
                               FEV-2024   1  (header como dado)
                               OUT-2024   1  (header como dado)
GUIAS-DE-ITBI-PAGAS-2025.xlsx  ABR-2025   1  (shift)
                               JUN-2025   2  (shift)
                               SET-2025   1  (shift)
                               OUT-2025   1  (shift)
                               NOV-2025   2  (shift)
GUIAS-DE-ITBI-PAGAS-2026.xlsx  FEV-2026   1  (shift)
                               MAR-2026   1  (shift)
```

**Impacto:** 14 / 836.797 = **0,0017%** dos registros. Negligivel estatisticamente, mas critico para integridade de tipos no JOIN.

**Script:** `clean_itbi.py`

---

## 6. Tratamento de Vazios e Nulos

| Coluna | Base | Vazios | % | Politica |
|---|---|---|---|---|
| `BAIRRO DO IMOVEL` | IPTU | 1.341.381 | 35,2% | Preservado como NaN. Nao imputado: o Setor/Quadra ja localiza o imovel via SQL |
| `REFERENCIA DO IMOVEL` | IPTU | 1.964.771 | 51,6% | Preservado como NaN (campo descritivo opcional) |
| `COMPLEMENTO DO IMOVEL` | IPTU | 970.462 | 25,5% | Preservado (campo opcional - terrenos nao tem) |
| `NUMERO DO IMOVEL` | IPTU | 84.318 | 2,2% | Preservado (terrenos sem numeracao oficial) |
| `Bairro` | ITBI | 324.169 | 38,7% | Preservado |
| `Referencia` | ITBI | 485.556 | 58,0% | Preservado |
| `Complemento` | ITBI | 99.760 | 11,9% | Preservado |
| `Tipo de Financiamento` | ITBI | 482.156 | 57,6% | Preservado (compras a vista nao tem financiamento) |
| `ACC (IPTU)(Year)` | ITBI | 154.290 | 18,4% | Maioria vem de OUT-2024 (mes sem coluna do ano) e de transacoes sobre terrenos sem construcao |

---

## 7. Conformacao de Tipos (validate_integrity.py)

Validacao de coercao tipos coluna-a-coluna. **Apos limpeza estrutural: 0 incongruencias em ambas as bases.**

### IPTU - Tipos validados
- Numericas (`int`/`float`): `ANO DO EXERCICIO`, `FRACAO IDEAL`, `AREA DO TERRENO`, `AREA CONSTRUIDA`, `VALOR DO M2 DO TERRENO`, `VALOR DO M2 DE CONSTRUCAO`, `ANO DA CONSTRUCAO CORRIGIDO`, etc.
- Data: `DATA DO CADASTRAMENTO`
- String: chaves e endereco
- Categoricas (candidatas): `TIPO DE USO`, `TIPO DE PADRAO`, `TIPO DE TERRENO`

### ITBI - Tipos validados
- Numericas: `Valor de Transação`, `Valor Venal de Referência`, `Proporção Transmitida (%)`, `Base de Cálculo`, `Valor Financiado`, `Área do Terreno`, `Testada`, `Fração Ideal`, `Área Construída`, `ACC (IPTU)(Year)`
- Data: `Data de Transação`
- Categoricas (candidatas): `Natureza de Transação`, `Tipo de Financiamento`, `Cartório de Registro`, `Situação do SQL`, `Uso (IPTU)`, `Padrão (IPTU)`

---

## 8. Join Final (FULL OUTER)

| Item | Detalhe |
|---|---|
| **Engine** | DuckDB 1.5 (SQL nativo sobre Parquet) |
| **Tipo de join** | `FULL OUTER JOIN ON iptu.SQL = itbi."N° do Cadastro (SQL)"` |
| **Chave coalesced** | `SQL_KEY = COALESCE(iptu.SQL, itbi."N° do Cadastro (SQL)")` |
| **Derivacoes** | `SETOR_K = SQL_KEY[1:3]`, `QUADRA_K = SQL_KEY[4:6]`, `LOTE_K = SQL_KEY[7:11]` |
| **Coluna de procedencia** | `origem_match IN ('AMBOS', 'SO_IPTU', 'SO_ITBI')` |
| **Justificativa do FULL OUTER** | ITBI sem IPTU 2025 representa imovel demolido/extinto/desmembrado - Setor/Quadra/Lote permanecem informacao valida |
| **Linhas finais** | 4.191.855 |
| **Colunas finais** | 70 |
| **Saidas** | `base_unificada.parquet` + `iptu_itbi.duckdb` |

### Distribuicao do match

| origem_match | Linhas | % | Significado |
|---|---|---|---|
| SO_IPTU | 3.355.072 | 80,04% | Imovel ativo sem transacao no periodo 2022-2026 |
| AMBOS | 733.516 | 17,50% | Imovel com IPTU 2025 + transacao ITBI |
| SO_ITBI | 103.267 | 2,46% | Transacao sem IPTU 2025 (imovel demolido/desmembrado) |
| **TOTAL** | **4.191.855** | 100% | |

### Multiplicidade 1:N

- SQLs com mais de 1 transacao: 60.811
- Maximo de transacoes em um unico SQL: 1.937 (provavelmente grande condominio com vendas em escala)
- Media de transacoes por SQL ativo: 1,79

---

## Resumo Executivo das Transformacoes

| # | Etapa | Tipo | Linhas afetadas |
|---|---|---|---|
| 1 | Mojibake fix | Correcao de encoding | 3.806.436 (IPTU) |
| 2 | Normalizacao SQL | Padronizacao de chave | 4.643.219 (ambas) |
| 3 | Normalizacao CEP | Padronizacao de chave | 4.643.219 (ambas) |
| 4 | Consolidacao ITBI | Unificacao de schema | 836.797 (51 abas) |
| 5 | Remocao linhas invalidas | Integridade estrutural | -14 (ITBI) |
| 6 | Validacao de tipos | Auditoria | 4.643.205 |
| 7 | Full Outer Join | Unificacao | 4.191.855 (resultado) |
