import tempfile
from pathlib import Path

from pydbmigrate.engine import MigrationEngine
from pydbmigrate.template import MigrationTemplate


class TestEngine:
    def test_init_sqlite(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            dsn = f"sqlite:///{db_path}"
            migrations_dir = Path(tmpdir) / "migrations"

            engine = MigrationEngine(dsn, str(migrations_dir))
            engine.init()

            assert migrations_dir.exists()
            backend = engine._get_backend()
            cur = backend.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='_migrations'"
            )
            assert cur.fetchone() is not None

            engine.close()

    def test_pending(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            dsn = f"sqlite:///{db_path}"
            migrations_dir = Path(tmpdir) / "migrations"

            engine = MigrationEngine(dsn, str(migrations_dir))
            engine.init()

            pending = engine.pending()
            assert pending == []

            MigrationTemplate.create("first_migration", str(migrations_dir))
            engine.close()

            engine = MigrationEngine(dsn, str(migrations_dir))
            pending = engine.pending()
            assert len(pending) == 1
            assert pending[0].name == "first_migration"

            engine.close()

    def test_create_and_pending(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            dsn = f"sqlite:///{db_path}"
            migrations_dir = Path(tmpdir) / "migrations"

            engine = MigrationEngine(dsn, str(migrations_dir))
            engine.init()
            engine.close()

            m1 = migrations_dir / "20250101000000_create_users.sql"
            m1.parent.mkdir(parents=True, exist_ok=True)
            m1.write_text("-- UP\nCREATE TABLE users (id INTEGER PRIMARY KEY);\n-- DOWN\nDROP TABLE users;")

            m2 = migrations_dir / "20250101000001_create_posts.sql"
            m2.write_text("-- UP\nCREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER);\n-- DOWN\nDROP TABLE posts;")

            engine = MigrationEngine(dsn, str(migrations_dir))
            pending = engine.pending()
            assert len(pending) == 2

            engine.up()
            engine.close()

            engine = MigrationEngine(dsn, str(migrations_dir))
            pending = engine.pending()
            assert pending == []

            status = engine.status()
            assert len(status) == 2
            assert all(s["applied"] for s in status)

            engine.down(steps=1)
            engine.close()

            engine = MigrationEngine(dsn, str(migrations_dir))
            pending = engine.pending()
            assert len(pending) == 1

            engine.close()

    def test_get_migration_by_version(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            dsn = "sqlite:///%s" % db_path
            migrations_dir = Path(tmpdir) / "migrations"
            m1 = migrations_dir / "20250101000000_test.sql"
            m1.parent.mkdir(parents=True, exist_ok=True)
            m1.write_text("-- UP\nSELECT 1;\n-- DOWN\nSELECT 0;")
            engine = MigrationEngine(dsn, str(migrations_dir))
            engine.init()
            m = engine.get_migration_by_version("20250101000000")
            assert m is not None
            assert m.name == "test"
            engine.close()

    def test_statistics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            dsn = "sqlite:///%s" % db_path
            migrations_dir = Path(tmpdir) / "migrations"
            engine = MigrationEngine(dsn, str(migrations_dir))
            engine.init()
            stats = engine.get_statistics()
            assert stats["total"] == 0
            assert stats["applied"] == 0
            assert stats["pending"] == 0
            engine.close()

    def test_verify_all_applied_empty(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            dsn = "sqlite:///%s" % db_path
            migrations_dir = Path(tmpdir) / "migrations"
            engine = MigrationEngine(dsn, str(migrations_dir))
            engine.init()
            assert engine.verify_all_applied()
            engine.close()
