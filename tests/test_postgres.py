"""Tests for PostgreSQL backend behavior using mocks."""
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pydbmigrate.backends import get_backend
from pydbmigrate.backends.base import BaseBackend
from pydbmigrate.backends.postgres import PostgresBackend
from pydbmigrate.engine import MigrationEngine


class TestGetBackendFactory:
    """Test that get_backend dispatches to the correct backend class."""

    def test_sqlite_dsn(self):
        backend = get_backend("sqlite:///test.db")
        from pydbmigrate.backends.sqlite_backend import SQLiteBackend
        assert isinstance(backend, SQLiteBackend)

    def test_postgres_dsn(self):
        backend = get_backend("postgresql://localhost/testdb")
        assert isinstance(backend, PostgresBackend)

    def test_postgres_alt_dsn(self):
        backend = get_backend("postgres://localhost/testdb")
        assert isinstance(backend, PostgresBackend)

    def test_unsupported_dsn(self):
        with pytest.raises(ValueError, match="Unsupported DSN"):
            get_backend("ftp://something")


def _make_pg_backend():
    """Create a PostgresBackend with a mock connection pre-injected."""
    backend = PostgresBackend.__new__(PostgresBackend)
    backend.dsn = "postgresql://localhost/testdb"
    backend._schema = "public"
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    backend._conn = mock_conn
    return backend, mock_conn, mock_cursor


class TestPostgresBackend:
    """Test PostgresBackend methods with mock connection."""

    def test_connect_requires_psycopg2(self):
        backend = PostgresBackend("postgresql://localhost/testdb")
        backend._conn = None
        with pytest.raises(RuntimeError, match="psycopg2 is required"):
            backend.connect()

    def test_connect_reuses_connection(self):
        backend, mock_conn, _ = _make_pg_backend()
        assert backend.connect() is mock_conn

    def test_execute_without_params(self):
        backend, _, mock_cursor = _make_pg_backend()
        result = backend.execute("SELECT 1")
        mock_cursor.execute.assert_called_once_with("SELECT 1")
        assert result is mock_cursor

    def test_execute_with_params(self):
        backend, _, mock_cursor = _make_pg_backend()
        backend.execute("SELECT %s", ("value",))
        mock_cursor.execute.assert_called_once_with("SELECT %s", ("value",))

    def test_commit(self):
        backend, mock_conn, _ = _make_pg_backend()
        backend.commit()
        mock_conn.commit.assert_called_once()

    def test_rollback(self):
        backend, mock_conn, _ = _make_pg_backend()
        backend.rollback()
        mock_conn.rollback.assert_called_once()

    def test_table_exists_true(self):
        backend, _, mock_cursor = _make_pg_backend()
        mock_cursor.fetchone.return_value = (True,)
        assert backend.table_exists("users") is True

    def test_table_exists_false(self):
        backend, _, mock_cursor = _make_pg_backend()
        mock_cursor.fetchone.return_value = (False,)
        assert backend.table_exists("nonexistent") is False

    def test_upsert_migration_uses_on_conflict(self):
        backend, _, mock_cursor = _make_pg_backend()
        ts = datetime(2025, 1, 1, tzinfo=timezone.utc)
        backend.upsert_migration("20250101000000", "create_users", ts)

        executed_sql = mock_cursor.execute.call_args[0][0]
        assert "INSERT INTO _migrations" in executed_sql
        assert "ON CONFLICT" in executed_sql
        assert "EXCLUDED" in executed_sql
        # Verify uses %s placeholders, not ?
        assert "?" not in executed_sql
        assert "%s" in executed_sql

    def test_delete_migration_uses_percent_s(self):
        backend, _, mock_cursor = _make_pg_backend()
        backend.delete_migration("20250101000000", "create_users")

        executed_sql = mock_cursor.execute.call_args[0][0]
        assert "DELETE FROM _migrations" in executed_sql
        assert "?" not in executed_sql
        assert "%s" in executed_sql
        params = mock_cursor.execute.call_args[0][1]
        assert params == ("20250101000000", "create_users")

    def test_get_columns(self):
        backend, _, mock_cursor = _make_pg_backend()
        mock_cursor.fetchall.return_value = [
            ("id", "integer", "NO", None, None),
            ("name", "text", "YES", None, None),
        ]
        cols = backend.get_columns("users")
        assert len(cols) == 2
        assert cols[0]["name"] == "id"
        assert cols[0]["type"] == "integer"
        assert cols[0]["nullable"] is False
        assert cols[1]["nullable"] is True

    def test_ensure_migrations_table(self):
        backend, _, mock_cursor = _make_pg_backend()
        mock_conn = backend._conn
        backend.ensure_migrations_table()

        executed_sqls = [c[0][0] for c in mock_cursor.execute.call_args_list]
        create_calls = [s for s in executed_sqls if "CREATE TABLE" in s and "_migrations" in s]
        assert len(create_calls) == 1
        mock_conn.commit.assert_called()

    def test_get_applied_versions_empty(self):
        backend, _, mock_cursor = _make_pg_backend()
        mock_cursor.fetchall.return_value = []
        versions = backend.get_applied_versions()
        assert versions == set()

    def test_get_applied_versions_with_data(self):
        backend, _, mock_cursor = _make_pg_backend()
        mock_cursor.fetchall.return_value = [("20250101000000",), ("20250102000000",)]
        versions = backend.get_applied_versions()
        assert versions == {"20250101000000", "20250102000000"}


class TestPostgresExecuteScript:
    """Test multi-statement execution via execute_script."""

    def test_execute_script_splits_on_semicolons(self):
        backend, _, mock_cursor = _make_pg_backend()
        backend.execute_script(
            "CREATE TABLE users (id INTEGER PRIMARY KEY);\n"
            "CREATE INDEX idx_users ON users (id);"
        )
        assert mock_cursor.execute.call_count == 2

    def test_execute_script_handles_blank_line_separation(self):
        """Statements separated by blank lines without semicolons."""
        backend, _, mock_cursor = _make_pg_backend()
        backend.execute_script(
            "CREATE TABLE users (\n    id INTEGER PRIMARY KEY\n)\n\n"
            "CREATE INDEX idx_users ON users (id)"
        )
        assert mock_cursor.execute.call_count == 2

    def test_execute_script_single_statement(self):
        backend, _, mock_cursor = _make_pg_backend()
        backend.execute_script("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        assert mock_cursor.execute.call_count == 1

    def test_execute_script_empty(self):
        backend, _, mock_cursor = _make_pg_backend()
        backend.execute_script("")
        mock_cursor.execute.assert_not_called()

    def test_execute_script_mixed_semicolons_and_blank_lines(self):
        backend, _, mock_cursor = _make_pg_backend()
        backend.execute_script(
            "CREATE TABLE t1 (id INT);\n\n"
            "CREATE TABLE t2 (id INT);\n\n"
            "INSERT INTO t1 VALUES (1)"
        )
        assert mock_cursor.execute.call_count == 3


class TestEngineWithPostgresBackend:
    """Test engine behavior when backed by PostgresBackend (mocked connection)."""

    def _make_engine(self, tmpdir):
        """Create engine with a PostgresBackend that has a mock connection."""
        engine = MigrationEngine("postgresql://localhost/testdb", tmpdir)
        backend, mock_conn, mock_cursor = _make_pg_backend()
        engine._backend = backend
        return engine, backend, mock_conn, mock_cursor

    def test_engine_init_creates_migrations_table(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            engine, backend, mock_conn, mock_cursor = self._make_engine(tmpdir)
            engine.init()

            executed_sqls = [c[0][0] for c in mock_cursor.execute.call_args_list]
            create_calls = [s for s in executed_sqls if "CREATE TABLE" in s and "_migrations" in s]
            assert len(create_calls) >= 1
            engine.close()

    def test_engine_up_uses_on_conflict_for_postgres(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            migrations_dir.mkdir()
            (migrations_dir / "20250101000000_test.sql").write_text(
                "-- UP\nCREATE TABLE test (id INTEGER);\n-- DOWN\nDROP TABLE test;\n"
            )

            engine, backend, mock_conn, mock_cursor = self._make_engine(str(migrations_dir))
            # Make table_exists return False (no _migrations table yet), then return empty versions
            mock_cursor.fetchone.return_value = (False,)
            mock_cursor.fetchall.return_value = []

            engine.init()
            engine.up()

            executed_sqls = [c[0][0] for c in mock_cursor.execute.call_args_list]
            upsert_calls = [s for s in executed_sqls if "ON CONFLICT" in s]
            assert len(upsert_calls) >= 1
            engine.close()

    def test_engine_down_uses_percent_s_params(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            migrations_dir.mkdir()
            (migrations_dir / "20250101000000_test.sql").write_text(
                "-- UP\nCREATE TABLE test (id INTEGER);\n-- DOWN\nDROP TABLE test;\n"
            )

            engine, backend, mock_conn, mock_cursor = self._make_engine(str(migrations_dir))
            # table_exists returns True, versions returns the applied migration
            mock_cursor.fetchone.return_value = (True,)
            mock_cursor.fetchall.return_value = [("20250101000000",)]

            engine.down(steps=1)

            executed_sqls = [c[0][0] for c in mock_cursor.execute.call_args_list]
            delete_calls = [s for s in executed_sqls if "DELETE FROM _migrations" in s]
            assert len(delete_calls) >= 1
            for sql in delete_calls:
                assert "?" not in sql
                assert "%s" in sql
            engine.close()

    def test_engine_statistics_reports_postgres_type(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            engine, backend, mock_conn, mock_cursor = self._make_engine(tmpdir)
            mock_cursor.fetchone.return_value = (False,)
            mock_cursor.fetchall.return_value = []

            engine.init()
            stats = engine.get_statistics()
            assert stats["database_type"] == "postgres"
            engine.close()

    def test_engine_pending_with_no_migrations_table(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            engine, backend, mock_conn, mock_cursor = self._make_engine(tmpdir)
            mock_cursor.fetchone.return_value = (False,)

            pending = engine.pending()
            assert pending == []
            engine.close()

    def test_engine_multi_statement_migration(self):
        """Verify multi-statement SQL is split and executed individually."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            migrations_dir.mkdir()
            (migrations_dir / "20250101000000_multi.sql").write_text(
                "-- UP\n"
                "CREATE TABLE users (id INTEGER PRIMARY KEY);\n"
                "CREATE INDEX idx_id ON users (id);\n"
                "INSERT INTO users VALUES (1);\n"
                "\n-- DOWN\n"
                "DROP TABLE users;\n"
            )

            engine, backend, mock_conn, mock_cursor = self._make_engine(str(migrations_dir))
            mock_cursor.fetchone.return_value = (False,)
            mock_cursor.fetchall.return_value = []

            engine.init()
            engine.up()

            executed_sqls = [c[0][0] for c in mock_cursor.execute.call_args_list]
            # Should have: CREATE TABLE _migrations, SELECT version (table_exists check),
            # then the 3 migration statements, then the INSERT upsert
            create_users = [s for s in executed_sqls if "CREATE TABLE users" in s]
            create_index = [s for s in executed_sqls if "CREATE INDEX" in s]
            insert_users = [s for s in executed_sqls if "INSERT INTO users" in s]
            assert len(create_users) >= 1
            assert len(create_index) >= 1
            assert len(insert_users) >= 1
            engine.close()


class TestSplitStatements:
    """Test the _split_statements static method directly."""

    def test_semicolon_separated(self):
        result = BaseBackend._split_statements("SELECT 1; SELECT 2;")
        assert result == ["SELECT 1", "SELECT 2"]

    def test_blank_line_separated_without_semicolons(self):
        sql = "CREATE TABLE t1 (\n    id INT\n)\n\nCREATE TABLE t2 (\n    id INT\n)"
        result = BaseBackend._split_statements(sql)
        assert len(result) == 2

    def test_mixed_semicolons_and_blank_lines(self):
        sql = "CREATE TABLE t1 (id INT);\n\nCREATE TABLE t2 (id INT)"
        result = BaseBackend._split_statements(sql)
        assert len(result) == 2

    def test_empty_sql(self):
        assert BaseBackend._split_statements("") == []
        assert BaseBackend._split_statements("   ") == []

    def test_single_statement(self):
        result = BaseBackend._split_statements("SELECT 1")
        assert result == ["SELECT 1"]

    def test_preserves_multiline_statement(self):
        sql = "CREATE TABLE users (\n    id INTEGER PRIMARY KEY,\n    name TEXT\n);"
        result = BaseBackend._split_statements(sql)
        assert len(result) == 1
        assert "id INTEGER PRIMARY KEY" in result[0]

    def test_ddl_without_semicolons_split_by_blank_lines(self):
        sql = (
            "CREATE TABLE users (\n"
            "    id INTEGER PRIMARY KEY,\n"
            "    name TEXT NOT NULL\n"
            ")\n"
            "\n"
            "CREATE UNIQUE INDEX idx_users_name ON users (name)"
        )
        result = BaseBackend._split_statements(sql)
        assert len(result) == 2
        assert "CREATE TABLE" in result[0]
        assert "CREATE UNIQUE INDEX" in result[1]
