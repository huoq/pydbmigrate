"""Integration tests - test multiple components together."""
import tempfile
from pathlib import Path

from pydbmigrate.engine import MigrationEngine
from pydbmigrate.backends.sqlite_backend import SQLiteBackend
from pydbmigrate.utils.script_gen import ScriptGenerator
from pydbmigrate.utils.dependency import DependencyResolver
from pydbmigrate.utils.locking import MigrationLock
from pydbmigrate.utils.hashing import ContentHasher


def test_end_to_end_migration():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        dsn = "sqlite:///%s" % db_path
        migrations_dir = Path(tmpdir) / "migrations"
        migrations_dir.mkdir()

        # Write migration files with explicit ordered versions
        (migrations_dir / "20250101000000_create_users.sql").write_text(
            "-- UP\n"
            "CREATE TABLE users (\n"
            "    id INTEGER PRIMARY KEY,\n"
            "    name TEXT NOT NULL,\n"
            "    email TEXT\n"
            ");\n"
            "CREATE UNIQUE INDEX idx_users_email ON users (email);\n"
            "\n-- DOWN\n"
            "DROP INDEX idx_users_email;\n"
            "DROP TABLE users;\n"
        )
        (migrations_dir / "20250101000001_add_age.sql").write_text(
            "-- UP\n"
            "ALTER TABLE users ADD COLUMN age INTEGER;\n"
            "\n-- DOWN\n"
            "-- SQLite: recreate table to drop column age\n"
        )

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
