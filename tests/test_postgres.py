"""Tests for PostgreSQL backend behavior using mocks.

These tests verify the engine works correctly with PostgreSQL-compatible
backends without requiring a live PostgreSQL database or psycopg2 driver.
"""
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch, call

import pytest

from pydbmigrate.backends import get_backend, PostgresBackend, SQLiteBackend
from pydbmigrate.backends.base import BaseBackend
from pydbmigrate.engine import MigrationEngine


class TestGetBackendFactory:
    """Test that get_backend() selects the correct backend class."""

    def test_get_backend_postgres(self):
        backend = get_backend("postgresql://localhost/testdb")
        assert isinstance(backend, PostgresBackend)

    def test_get_backend_postgres_alias(self):
        backend = get_backend("postgres://localhost/testdb")
        assert isinstance(backend, PostgresBackend)

    def test_get_backend_sqlite(self):
        backend = get_backend("sqlite:///test.db")
        assert isinstance(backend, SQLiteBackend)

    def test_get_backend_unsupported(self):
        with pytest.raises(ValueError, match="Unsupported DSN"):
            get_backend("redis://localhost")


class TestPostgresBackendProperties:
    """Test PostgreSQL-specific dialect properties."""

    def test_param_placeholder(self):
        backend = PostgresBackend("postgresql://localhost/testdb")
        assert backend.param_placeholder == "%s"

    def test_upsert_sql_contains_on_conflict(self):
        backend = PostgresBackend("postgresql://localhost/testdb")
        sql = backend.upsert_sql
        assert "ON CONFLICT" in sql
        assert "EXCLUDED" in sql


class TestEngineWithMockBackend:
    """Test MigrationEngine behavior using a mock backend that simulates PostgreSQL."""

    def _make_mock_backend(self):
        """Create a mock backend with PostgreSQL-like properties."""
        backend = MagicMock(spec=BaseBackend)
        backend.param_placeholder = "%s"
        backend.upsert_sql = (
            "INSERT INTO _migrations (version, name, applied_at) "
            "VALUES (%s, %s, %s) "
            "ON CONFLICT (version) DO UPDATE SET "
            "name = EXCLUDED.name, applied_at = EXCLUDED.applied_at"
        )

        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = []
        mock_cursor.fetchone.return_value = None
        backend.execute.return_value = mock_cursor

        return backend

    def _write_migration(self, migrations_dir, version, name, up_sql, down_sql=""):
        """Write a migration SQL file."""
        path = Path(migrations_dir) / f"{version}_{name}.sql"
        path.parent.mkdir(parents=True, exist_ok=True)
        content = f"-- UP\n{up_sql}\n"
        if down_sql:
            content += f"-- DOWN\n{down_sql}\n"
        path.write_text(content)
        return path

    def test_engine_uses_backend(self):
        """Engine delegates all database operations to the backend."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            backend = self._make_mock_backend()

            engine = MigrationEngine(
                "postgresql://localhost/testdb",
                str(migrations_dir),
                backend=backend,
            )
            engine.init()

            backend.connect.assert_called()
            backend.execute.assert_called()

    def test_engine_multi_statement_migration(self):
        """Multiple SQL statements in one migration are executed individually."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            self._write_migration(
                migrations_dir,
                "20250101000000",
                "create_tables",
                "CREATE TABLE users (id INTEGER PRIMARY KEY);\n"
                "CREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER);",
                "DROP TABLE posts;\nDROP TABLE users;",
            )

            backend = self._make_mock_backend()
            engine = MigrationEngine(
                "postgresql://localhost/testdb",
                str(migrations_dir),
                backend=backend,
            )
            engine.init()
            applied = engine.up()

            assert len(applied) == 1
            assert applied[0].name == "create_tables"

            execute_calls = [
                c[0][0] for c in backend.execute.call_args_list
            ]
            assert any("CREATE TABLE users" in sql for sql in execute_calls)
            assert any("CREATE TABLE posts" in sql for sql in execute_calls)

    def test_engine_begin_commit_transaction(self):
        """Each migration runs in a BEGIN/COMMIT transaction."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            self._write_migration(
                migrations_dir,
                "20250101000000",
                "test",
                "CREATE TABLE t (id INTEGER);",
            )

            backend = self._make_mock_backend()
            engine = MigrationEngine(
                "postgresql://localhost/testdb",
                str(migrations_dir),
                backend=backend,
            )
            engine.init()
            engine.up()

            backend.begin.assert_called()
            backend.commit.assert_called()

    def test_engine_error_triggers_rollback(self):
        """If a migration statement fails, rollback() is called."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            self._write_migration(
                migrations_dir,
                "20250101000000",
                "bad_migration",
                "INVALID SQL;",
            )

            backend = self._make_mock_backend()

            def fail_on_invalid(sql, params=None):
                if "INVALID SQL" in sql:
                    raise RuntimeError("syntax error at or near INVALID")
                return MagicMock(fetchall=lambda: [], fetchone=lambda: None)

            backend.execute.side_effect = fail_on_invalid

            engine = MigrationEngine(
                "postgresql://localhost/testdb",
                str(migrations_dir),
                backend=backend,
            )
            engine.init()

            with pytest.raises(RuntimeError, match="Failed to apply"):
                engine.up()

            backend.rollback.assert_called()

    def test_engine_error_message_format(self):
        """Error messages use f-string format (no %s placeholders)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            self._write_migration(
                migrations_dir,
                "20250101000000",
                "failing",
                "BROKEN;",
            )

            backend = self._make_mock_backend()
            engine = MigrationEngine(
                "postgresql://localhost/testdb",
                str(migrations_dir),
                backend=backend,
            )
            engine.init()

            # Set side_effect AFTER init so _ensure_migrations_table succeeds
            backend.execute.side_effect = RuntimeError("test error")

            with pytest.raises(RuntimeError) as exc_info:
                engine.up()

            error_msg = str(exc_info.value)
            assert "Failed to apply" in error_msg
            assert "failing" in error_msg
            assert "%s" not in error_msg

    def test_engine_upsert_uses_backend_sql(self):
        """Engine uses backend.upsert_sql for recording migrations."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            self._write_migration(
                migrations_dir,
                "20250101000000",
                "test",
                "SELECT 1;",
            )

            backend = self._make_mock_backend()
            engine = MigrationEngine(
                "postgresql://localhost/testdb",
                str(migrations_dir),
                backend=backend,
            )
            engine.init()
            engine.up()

            execute_calls = [
                c[0][0] for c in backend.execute.call_args_list
            ]
            assert any("ON CONFLICT" in sql for sql in execute_calls)

    def test_engine_down_uses_backend_placeholder(self):
        """Engine uses backend.param_placeholder for DELETE in down()."""
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations"
            self._write_migration(
                migrations_dir,
                "20250101000000",
                "test",
                "CREATE TABLE t (id INTEGER);",
                "DROP TABLE t;",
            )

            backend = self._make_mock_backend()

            # Simulate that migration is already applied
            mock_cursor_applied = MagicMock()
            mock_cursor_applied.fetchall.return_value = [("20250101000000",)]
            call_count = [0]

            def execute_side_effect(sql, params=None):
                call_count[0] += 1
                if "SELECT version" in sql:
                    return mock_cursor_applied
                return MagicMock(fetchall=lambda: [], fetchone=lambda: None)

            backend.execute.side_effect = execute_side_effect

            engine = MigrationEngine(
                "postgresql://localhost/testdb",
                str(migrations_dir),
                backend=backend,
            )
            engine.init()
            reverted = engine.down(steps=1)

            assert len(reverted) == 1

            delete_calls = [
                c[0][0]
                for c in backend.execute.call_args_list
                if "DELETE" in str(c[0][0])
            ]
            assert len(delete_calls) > 0
            assert "%s" in delete_calls[0]
            assert "?" not in delete_calls[0]
