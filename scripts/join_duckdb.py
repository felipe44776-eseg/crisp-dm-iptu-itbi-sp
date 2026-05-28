"""
FULL OUTER JOIN entre IPTU 2025 e ITBI consolidado via DuckDB.
Gera resultados/base_unificada.parquet e resultados/iptu_itbi.duckdb persistente.
"""
import duckdb
import os

IPTU = 'resultados/iptu_2025.parquet'
ITBI = 'resultados/itbi_consolidated.parquet'
OUT_PARQUET = 'resultados/base_unificada.parquet'
OUT_DUCKDB = 'resultados/iptu_itbi.duckdb'

def main():
    if not os.path.exists(IPTU):
        raise FileNotFoundError(f"{IPTU} nao encontrado. Rode optimize_iptu_2025.py + fix_iptu_encoding.py primeiro.")
    if not os.path.exists(ITBI):
        raise FileNotFoundError(f"{ITBI} nao encontrado. Rode consolidate_itbi.py primeiro.")

    # Remove DB persistente se ja existir (para re-execucao limpa)
    for f in [OUT_DUCKDB, OUT_DUCKDB + '.wal']:
        if os.path.exists(f):
            os.remove(f)

    print(f"Abrindo conexao DuckDB persistente em {OUT_DUCKDB}...")
    con = duckdb.connect(OUT_DUCKDB)

    print("Registrando parquets como views...")
    con.execute(f"CREATE OR REPLACE VIEW iptu_raw AS SELECT * FROM read_parquet('{IPTU}')")
    con.execute(f"CREATE OR REPLACE VIEW itbi_raw AS SELECT * FROM read_parquet('{ITBI}')")

    # Renomeia o SQL do ITBI para alinhar com o IPTU
    # IPTU ja tem coluna 'SQL' criada pelo optimize_iptu_2025.py
    # ITBI tem 'N° do Cadastro (SQL)' renomeada para 'SQL' no consolidate_itbi.py? Vamos checar.
    print("Inspecionando colunas chave...")
    iptu_cols = [r[0] for r in con.execute("DESCRIBE iptu_raw").fetchall()]
    itbi_cols = [r[0] for r in con.execute("DESCRIBE itbi_raw").fetchall()]

    print(f"  IPTU tem coluna 'SQL': {'SQL' in iptu_cols}")
    print(f"  ITBI tem coluna 'SQL': {'SQL' in itbi_cols}")
    print(f"  ITBI tem 'N° do Cadastro (SQL)': {'N° do Cadastro (SQL)' in itbi_cols}")

    # No consolidate_itbi.py, a coluna ITBI eh 'N° do Cadastro (SQL)' normalizada para 11 digitos
    # mas o nome permanece. Vamos padronizar para 'SQL' no JOIN.
    itbi_sql_col = 'SQL' if 'SQL' in itbi_cols else 'N° do Cadastro (SQL)'

    print(f"\nExecutando FULL OUTER JOIN (chave: SQL)...")
    join_query = f"""
        CREATE OR REPLACE TABLE base_unificada AS
        WITH iptu AS (
            SELECT * FROM iptu_raw
        ),
        itbi AS (
            SELECT *, "{itbi_sql_col}" AS _itbi_sql FROM itbi_raw
        )
        SELECT
            COALESCE(iptu.SQL, itbi._itbi_sql) AS SQL_KEY,
            SUBSTR(COALESCE(iptu.SQL, itbi._itbi_sql), 1, 3) AS SETOR_K,
            SUBSTR(COALESCE(iptu.SQL, itbi._itbi_sql), 4, 3) AS QUADRA_K,
            SUBSTR(COALESCE(iptu.SQL, itbi._itbi_sql), 7, 5) AS LOTE_K,
            CASE
                WHEN iptu.SQL IS NOT NULL AND itbi._itbi_sql IS NOT NULL THEN 'AMBOS'
                WHEN iptu.SQL IS NOT NULL THEN 'SO_IPTU'
                WHEN itbi._itbi_sql IS NOT NULL THEN 'SO_ITBI'
            END AS origem_match,
            iptu.* EXCLUDE (SQL),
            itbi.* EXCLUDE (_itbi_sql)
        FROM iptu
        FULL OUTER JOIN itbi
            ON iptu.SQL = itbi._itbi_sql
    """
    con.execute(join_query)

    # Estatisticas
    print("\n=== Estatisticas do Join ===")
    stats = con.execute("""
        SELECT origem_match, COUNT(*) AS n
        FROM base_unificada
        GROUP BY origem_match
        ORDER BY n DESC
    """).fetchall()
    total = sum(n for _, n in stats)
    for origem, n in stats:
        pct = 100 * n / total if total else 0
        print(f"  {origem}: {n:,} ({pct:.2f}%)")
    print(f"  TOTAL: {total:,}")

    # Multiplicidade (SQLs com mais de 1 transacao ITBI)
    multi = con.execute("""
        SELECT
            COUNT(*) FILTER (WHERE n_trans > 1) AS sqls_multi_transacao,
            MAX(n_trans) AS max_trans_em_um_sql,
            AVG(n_trans) AS media_trans
        FROM (
            SELECT SQL_KEY, COUNT(*) AS n_trans
            FROM base_unificada
            WHERE origem_match IN ('AMBOS', 'SO_ITBI')
            GROUP BY SQL_KEY
        )
    """).fetchone()
    print(f"\n=== Multiplicidade 1:N ===")
    print(f"  SQLs com mais de 1 transacao: {multi[0]:,}")
    print(f"  Max transacoes em um unico SQL: {multi[1]}")
    print(f"  Media de transacoes por SQL ativo: {multi[2]:.2f}")

    # Exportar para parquet
    print(f"\nExportando para {OUT_PARQUET}...")
    con.execute(f"COPY base_unificada TO '{OUT_PARQUET}' (FORMAT PARQUET)")

    # Linhas totais
    n_final = con.execute("SELECT COUNT(*) FROM base_unificada").fetchone()[0]
    n_cols = len(con.execute("DESCRIBE base_unificada").fetchall())
    print(f"\nBase final: {n_final:,} linhas x {n_cols} colunas")

    con.close()
    print(f"DuckDB persistente: {OUT_DUCKDB}")
    print(f"Parquet exportado: {OUT_PARQUET}")


if __name__ == '__main__':
    main()
