"""Tests for database backends."""
import tempfile
from pathlib import Path

from pydbmigrate.backends.sqlite_backend import SQLiteBackend, _adapt_datetime


class TestSQLiteBackend:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test.db"
        self.dsn = "sqlite:///%s" % self.db_path
        self.backend = SQLiteBackend(self.dsn)

    def teardown_method(self):
        self.backend.close()
        self.tmpdir.cleanup()

    def test_connect(self):
        conn = self.backend.connect()
        assert conn is not None

    def test_execute(self):
        self.backend.connect()
        self.backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)")
        self.backend.commit()
        assert self.backend.table_exists("test")

    def test_table_exists(self):
        self.backend.connect()
        assert not self.backend.table_exists("nonexistent")

    def test_get_columns(self):
        self.backend.connect()
        self.backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        self.backend.commit()
        cols = self.backend.get_columns("test")
        assert len(cols) == 2
        assert cols[0]["name"] == "id"
        assert cols[0]["primary_key"] is True

    def test_get_indexes(self):
        self.backend.connect()
        self.backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)")
        self.backend.execute("CREATE INDEX idx_name ON test(name)")
        self.backend.commit()
        indexes = self.backend.get_indexes("test")
        assert len(indexes) >= 1

    def test_rollback(self):
        self.backend.connect()
        self.backend.begin()
        self.backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        self.backend.rollback()
        assert not self.backend.table_exists("test")

    def test_vacuum(self):
        self.backend.connect()
        self.backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        self.backend.commit()
        self.backend.vacuum()

    def test_multiple_operations(self):
        self.backend.connect()
        self.backend.execute("CREATE TABLE t1 (id INTEGER PRIMARY KEY)")
        self.backend.execute("CREATE TABLE t2 (id INTEGER PRIMARY KEY)")
        self.backend.commit()
        assert self.backend.table_exists("t1")
        assert self.backend.table_exists("t2")


class TestBackendFactory:
    def test_sqlite_backend_creation(self):
        backend = SQLiteBackend("sqlite:///:memory:")
        assert backend is not None
        backend.close()


class TestSQLiteAdvanced:
    def test_memory_database(self):
        backend = SQLiteBackend("sqlite:///:memory:")
        conn = backend.connect()
        assert conn is not None
        backend.close()

    def test_parse_dsn(self):
        backend = SQLiteBackend("sqlite:///path/to/db.sqlite")
        assert backend._parse_dsn() == "path/to/db.sqlite"

    def test_custom_timeout(self):
        backend = SQLiteBackend("sqlite:///:memory:", timeout=10)
        assert backend._timeout == 10

    def test_connection_reuse(self):
        backend = SQLiteBackend("sqlite:///:memory:")
        c1 = backend.connect()
        c2 = backend.connect()
        assert c1 is c2
        backend.close()

    def test_commit_after_execute(self):
        backend = SQLiteBackend("sqlite:///:memory:")
        backend.connect()
        backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        backend.commit()
        assert backend.table_exists("test")
        backend.close()

    def test_repr(self):
        backend = SQLiteBackend("sqlite:///test.db")
        r = repr(backend)
        assert "SQLiteBackend" in r
        assert "test.db" in r
