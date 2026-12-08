# test_init_db_sql.py | Vitalia Kit v0.0.1 | 06-12-2026 21:05(GMT-04:00)
"""Testes [TEST:NEW] e [TEST:MIGRATION] para scripts/init_db.sql (conhecimento_cmc201)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL_FILE = ROOT / "scripts" / "init_db.sql"


def test_init_db_sql_contains_hybrid_schema_and_indexes() -> None:
    sql = SQL_FILE.read_text(encoding="utf-8")
    assert "CREATE EXTENSION IF NOT EXISTS vector;" in sql
    assert "CREATE TABLE IF NOT EXISTS conhecimento_cmc201" in sql
    assert "VECTOR(768)" in sql
    assert "content_hash CHAR(64) NOT NULL UNIQUE" in sql
    assert "source_url TEXT NOT NULL" in sql
    assert "to_tsvector" in sql and "'portuguese'" in sql
    assert "USING hnsw" in sql
    assert "USING gin" in sql
    assert "(ativo, bloco, topico_edital)" in sql
    assert "CHECK (bloco IN ('BASICOS', 'GERAIS', 'ESPECIFICOS'))" in sql


def test_init_db_sql_supports_page_tracking_migration() -> None:
    """[TEST:MIGRATION] Garante colunas pagina_inicio/pagina_fim e migracao idempotente."""
    sql = SQL_FILE.read_text(encoding="utf-8")
    assert "pagina_inicio INTEGER" in sql
    assert "pagina_fim INTEGER" in sql
    assert "ADD COLUMN IF NOT EXISTS pagina_inicio INTEGER" in sql
    assert "ADD COLUMN IF NOT EXISTS pagina_fim INTEGER" in sql

