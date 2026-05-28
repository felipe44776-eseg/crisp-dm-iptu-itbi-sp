# Relatorio de Integridade de Tipos

Validacao coluna-a-coluna apos consolidacao. Linhas com tipo invalido sao isoladas em `incongruencias/{base}_{coluna}.parquet`.

## Metodologia

- **Numericas** (int/float): tentativa de `pd.to_numeric` apos limpeza (`,` -> `.`, remocao de `R$`). Falha = invalido.
- **Datas**: tentativa de `pd.to_datetime(dayfirst=True)`. Falha = invalido.
- **Strings/Categoricas**: sem validacao de tipo (toda string e valida).
- **Nulos**: contados separadamente (incluem `''`, `'nan'`, `'NaN'`, `'None'`).

## Base: IPTU

| Coluna | Tipo Esperado | Status | Total | Validos | Nulos | Invalidos | Amostra Invalidos |
|---|---|---|---|---|---|---|---|
| `NUMERO DO CONTRIBUINTE` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `ANO DO EXERCICIO` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `NUMERO DA NL` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `DATA DO CADASTRAMENTO` | date | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `NUMERO DO CONDOMINIO` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `CODLOG DO IMOVEL` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `NOME DE LOGRADOURO DO IMOVEL` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `NUMERO DO IMOVEL` | string | OK | 3,806,436 | 3,722,118 | 84,318 | 0 |  |
| `COMPLEMENTO DO IMOVEL` | string | OK | 3,806,436 | 2,835,974 | 970,462 | 0 |  |
| `BAIRRO DO IMOVEL` | string | OK | 3,806,436 | 2,465,055 | 1,341,381 | 0 |  |
| `REFERENCIA DO IMOVEL` | string | OK | 3,806,436 | 1,841,665 | 1,964,771 | 0 |  |
| `CEP DO IMOVEL` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `QUANTIDADE DE ESQUINAS/FRENTES` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `FRACAO IDEAL` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `AREA DO TERRENO` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `AREA CONSTRUIDA` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `AREA OCUPADA` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `VALOR DO M2 DO TERRENO` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `VALOR DO M2 DE CONSTRUCAO` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `ANO DA CONSTRUCAO CORRIGIDO` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `QUANTIDADE DE PAVIMENTOS` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `TESTADA PARA CALCULO` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `TIPO DE USO DO IMOVEL` | category | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `TIPO DE PADRAO DA CONSTRUCAO` | category | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `TIPO DE TERRENO` | category | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `FATOR DE OBSOLESCENCIA` | float | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `ANO DE INICIO DA VIDA DO CONTRIBUINTE` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `MES DE INICIO DA VIDA DO CONTRIBUINTE` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `FASE DO CONTRIBUINTE` | int | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `SQL` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `CEP` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `CEP_PREFIX_5` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `LOGRADOURO` | string | OK | 3,806,436 | 3,806,436 | 0 | 0 |  |
| `NUMERO` | string | OK | 3,806,436 | 3,722,118 | 84,318 | 0 |  |

**Resumo IPTU:** 0 linhas com incongruencia em 0 coluna(s).

## Base: ITBI

| Coluna | Tipo Esperado | Status | Total | Validos | Nulos | Invalidos | Amostra Invalidos |
|---|---|---|---|---|---|---|---|
| `N° do Cadastro (SQL)` | string | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Nome do Logradouro` | string | OK | 836,783 | 836,748 | 35 | 0 |  |
| `Número` | string | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Complemento` | string | OK | 836,783 | 737,023 | 99,760 | 0 |  |
| `Bairro` | string | OK | 836,783 | 512,614 | 324,169 | 0 |  |
| `Referência` | string | OK | 836,783 | 351,227 | 485,556 | 0 |  |
| `CEP` | string | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Natureza de Transação` | category | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Valor de Transação (declarado pelo contribuinte)` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Data de Transação` | date | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Valor Venal de Referência` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Proporção Transmitida (%)` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Valor Venal de Referência (proporcional)` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Base de Cálculo adotada` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Tipo de Financiamento` | category | OK | 836,783 | 354,627 | 482,156 | 0 |  |
| `Valor Financiado` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Cartório de Registro` | category | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Matrícula do Imóvel` | string | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Situação do SQL` | category | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Área do Terreno (m2)` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Testada (m)` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Fração Ideal` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Área Construída (m2)` | float | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Uso (IPTU)` | category | OK | 836,783 | 836,783 | 0 | 0 |  |
| `Descrição do uso (IPTU)` | category | OK | 836,783 | 834,448 | 2,335 | 0 |  |
| `Padrão (IPTU)` | category | OK | 836,783 | 836,783 | 0 | 0 |  |
| `ACC (IPTU)` | category | OK | 836,783 | 833,851 | 2,932 | 0 |  |
| `ACC (IPTU)(Year)` | int | OK | 836,783 | 682,493 | 154,290 | 0 |  |
| `source_sheet` | string | OK | 836,783 | 836,783 | 0 | 0 |  |
| `source_file` | string | OK | 836,783 | 836,783 | 0 | 0 |  |
| `SETOR` | string | OK | 836,783 | 836,783 | 0 | 0 |  |
| `QUADRA` | string | OK | 836,783 | 836,783 | 0 | 0 |  |

**Resumo ITBI:** 0 linhas com incongruencia em 0 coluna(s).

