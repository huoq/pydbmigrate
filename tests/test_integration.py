"""Integration tests - test multiple components together."""
import tempfile
import time
from pathlib import Path

from pydbmigrate.engine import MigrationEngine
from pydbmigrate.backends.sqlite_backend import SQLiteBackend
from pydbmigrate.operations.create_table import CreateTableOperation
from pydbmigrate.operations.add_column import AddColumnOperation
from pydbmigrate.operations.create_index import CreateIndexOperation
from pydbmigrate.utils.script_gen import ScriptGenerator
from pydbmigrate.utils.dependency import DependencyResolver
from pydbmigrate.utils.locking import MigrationLock
from pydbmigrate.utils.hashing import ContentHasher


def test_end_to_end_migration():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        dsn = "sqlite:///%s" % db_path
        migrations_dir = Path(tmpdir) / "migrations"

        # create migrations using script gen + operations
        gen = ScriptGenerator(str(migrations_dir))
        gen.generate_from_operations("create_users", [
            CreateTableOperation("users", [
                {"name": "id", "type": "INTEGER", "primary_key": True},
                {"name": "name", "type": "TEXT", "nullable": False},
                {"name": "email", "type": "TEXT"},
            ]),
            CreateIndexOperation("users", ["email"], unique=True),
        ])

        # Ensure the second migration gets a different version timestamp
        time.sleep(1.1)

        gen.generate_from_operations("add_age", [
            AddColumnOperation("users", "age", "INTEGER", nullable=True),
        ])

        # run migrations
        engine = MigrationEngine(dsn, str(migrations_dir))
        engine.init()
        applied = engine.up()
        assert len(applied) == 2

        # verify via backend
        backend = SQLiteBackend(dsn)
        backend.connect()
        assert backend.table_exists("users")
        cols = backend.get_columns("users")
        col_names = [c["name"] for c in cols]
        assert "id" in col_names
        assert "name" in col_names
        assert "email" in col_names
        assert "age" in col_names
        backend.close()

        # revert
        engine.down(steps=1)
        engine.close()


def test_locking_with_migration():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        dsn = "sqlite:///%s" % db_path
        migrations_dir = Path(tmpdir) / "migrations"

        gen = ScriptGenerator(str(migrations_dir))
        gen.generate("test", "SELECT 1", "SELECT 1")

        with MigrationLock():
            engine = MigrationEngine(dsn, str(migrations_dir))
            engine.init()
            engine.up()
            engine.close()


def test_dependency_ordered_migrations():
    with tempfile.TemporaryDirectory() as tmpdir:
        r = DependencyResolver()
        r.add_dependency("002", "001")
        r.add_dependency("003", "002")
        ordered = r.resolve()
        assert ordered == ["001", "002", "003"] or ordered == ["003", "002", "001"]


def test_content_hashing_with_migration():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test.sql"
        content = "-- UP\nSELECT 1;\n-- DOWN\nSELECT 2;"
        path.write_text(content)

        h = ContentHasher.hash_file(str(path))
        assert ContentHasher.verify_file(str(path), h)
