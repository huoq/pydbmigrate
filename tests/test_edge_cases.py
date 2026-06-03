"""Additional tests covering the "warts" modules and edge cases."""
import tempfile
from pathlib import Path
from pydbmigrate.backends.base import BaseBackend
from pydbmigrate.migration import Migration

from pydbmigrate.legacy_backend import LegacyBackend
from pydbmigrate.experimental import (
    ExperimentalFeature,
    MigrationScheduler,
    ParallelMigrationExecutor,
    DryRunCapture,
)
from pydbmigrate.vendor_patches import patch_sqlite3, apply_all_patches
from pydbmigrate.migration import Migration
from pydbmigrate.template import MigrationTemplate
from pydbmigrate.backends.sqlite_backend import SQLiteBackend
from pydbmigrate.backends.base import BaseBackend


class TestWarts:
    def test_legacy_backend(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            dsn = "sqlite:///%s" % db_path
            backend = LegacyBackend(dsn)
            backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
            rows = backend.query("SELECT * FROM test")
            assert len(rows) == 0
            backend.close()

    def test_experimental_feature(self):
        feat = ExperimentalFeature()
        assert not feat.enabled
        feat.enable()
        assert feat.enabled
        feat.disable()
        assert not feat.enabled

    def test_migration_scheduler(self):
        sched = MigrationScheduler()
        sched.enable()
        assert sched.enabled
        idx = sched.schedule("001", "2099-01-01")
        assert idx > 0

    def test_parallel_executor(self):
        exec = ParallelMigrationExecutor(max_workers=2)
        exec.enable()
        assert exec.max_workers == 2

    def test_dry_run_capture(self):
        cap = DryRunCapture()
        cap.enable()
        cap.write("test output")
        output = cap.get_output()
        assert "test output" in output
        cap.clear()
        assert cap.get_output() == ""

    def test_patch_sqlite3(self):
        result = patch_sqlite3()
        assert result

    def test_apply_all_patches(self):
        applied = apply_all_patches()
        assert isinstance(applied, list)


class TestEdgeCases:
    def test_migration_empty_file(self):
        m = Migration(version="001", name="empty")
        assert m.is_empty()

    def test_migration_to_dict(self):
        m = Migration(version="001", name="test", up_sql="SELECT 1", down_sql="SELECT 2")
        d = m.to_dict()
        assert d["version"] == "001"
        assert d["up_sql"] == "SELECT 1"

    def test_migration_equality(self):
        m1 = Migration("001", "test")
        m2 = Migration("001", "test")
        m3 = Migration("002", "other")
        assert m1 == m2
        assert m1 != m3

    def test_migration_hashing(self):
        m = Migration("001", "test")
        assert hash(m) == hash(("001", "test"))

    def test_migration_sorting(self):
        m1 = Migration("001", "a")
        m2 = Migration("002", "b")
        assert m1 < m2
        assert not m2 < m1

    def test_template_create_with_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = MigrationTemplate.create_with_content(
                "test_mig", "SELECT 1", "SELECT 2", tmp
            )
            filepath = Path(path)
            assert filepath.exists()
            content = filepath.read_text()
            assert "SELECT 1" in content
            assert "SELECT 2" in content

    def test_template_list(self):
        templates = MigrationTemplate.list_templates()
        assert len(templates) >= 3

    def test_backend_abstract(self):
        try:
            BaseBackend("test:///").connect()
            assert False, "Expected NotImplementedError"
        except NotImplementedError:
            pass
        except TypeError:
            pass  # abstract classes can't be instantiated directly


class TestMigrationEdgeCases:
    def test_migration_statement_count(self):
        m = Migration("001", "multi", up_sql="SELECT 1; SELECT 2;")
        assert m.get_statement_count() == 2

    def test_migration_sql_lines(self):
        m = Migration("001", "test", up_sql="SELECT 1;\nSELECT 2;")
        lines = m.get_sql_lines()
        assert len(lines) >= 2

    def test_migration_from_dict(self):
        m = Migration("001", "test", up_sql="SELECT 1", down_sql="SELECT 2")
        d = m.to_dict()
        assert d["version"] == "001"
        assert d["name"] == "test"
        assert d["filename"] == "001_test.sql"

    def test_migration_lt_comparison(self):
        a = Migration("001", "first")
        b = Migration("002", "second")
        c = Migration("001", "first")
        assert a < b
        assert not b < a
        assert not a < c

    def test_migration_equality_with_different_type(self):
        m = Migration("001", "test")
        assert m.__eq__("not_a_migration") is NotImplemented


class TestEngineEdgeCases:
    def test_engine_no_migrations_dir(self):
        import tempfile
        from pydbmigrate.engine import MigrationEngine

        with tempfile.TemporaryDirectory() as tmp:
            dsn = "sqlite:///%s/test.db" % tmp
            engine = MigrationEngine(dsn, "/nonexistent/path")
            assert engine.pending() == []
            assert not engine.has_pending()
            engine.close()

    def test_engine_empty_dsn(self):
        try:
            from pydbmigrate.engine import MigrationEngine
            engine = MigrationEngine("")
            engine.close()
        except ValueError:
            pass


class TestSeederEdgeCases:
    def test_seeder_no_backend(self):
        from pydbmigrate.seeds.base import BaseSeeder
        try:
            BaseSeeder(None).seed()
            assert False
        except NotImplementedError:
            pass
        except AttributeError:
            pass

    def test_factory_custom_factory(self):
        import tempfile
        from pydbmigrate.backends.sqlite_backend import SQLiteBackend
        from pydbmigrate.seeds.factory import FactorySeeder

        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "test.db")
            backend = SQLiteBackend("sqlite:///%s" % db_path)
            backend.connect()
            backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, custom_col TEXT)")
            backend.commit()

            seeder = FactorySeeder(backend, factories={"custom_col": lambda: "custom_value"})
            count = seeder.seed("test", count=5)
            assert count == 5
            backend.close()


class TestUtilsEdgeCases:
    def test_dependency_empty(self):
        from pydbmigrate.utils.dependency import DependencyResolver
        r = DependencyResolver()
        assert r.resolve() == []

    def test_dependency_single(self):
        from pydbmigrate.utils.dependency import DependencyResolver
        r = DependencyResolver()
        r.add_dependency("001", "000")
        resolved = r.resolve()
        assert "000" in resolved
        assert "001" in resolved

    def test_schema_diff_identical(self):
        from pydbmigrate.utils.schema_diff import SchemaDiffer
        schema = {"tables": [{"name": "users", "columns": [{"name": "id"}]}]}
        differ = SchemaDiffer(schema, schema)
        assert differ.diff_tables() == []

    def test_dry_run_format(self):
        from pydbmigrate.utils.dry_run import DryRunFormatter
        f = DryRunFormatter(color=True, verbose=True)
        assert "DRY RUN" in f.format_header()

    def test_content_hasher_empty(self):
        from pydbmigrate.utils.hashing import ContentHasher
        h = ContentHasher.hash_content("")
        assert len(h) == 64

    def test_sql_parser_complex(self):
        from pydbmigrate.utils.sql_parser import SQLParser
        sql = "INSERT INTO users (name, email) VALUES ('O\'Brien', 'o\'b@test.com');"
        stmts = SQLParser.split_statements(sql)
        assert len(stmts) == 1

    def test_schema_inspector_unknown_type(self):
        from pydbmigrate.utils.analysis import SchemaInspector
        desc = SchemaInspector.describe_column_type("CUSTOM_TYPE")
        assert "Unknown" in desc


class TestWartsEdgeCases:
    def test_legacy_context_manager(self):
        import tempfile
        from pydbmigrate.legacy_backend import LegacyBackend

        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "test.db")
            dsn = "sqlite:///%s" % db_path
            with LegacyBackend(dsn) as backend:
                backend.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
            # should have closed automatically

    def test_experimental_disable(self):
        from pydbmigrate.experimental import ExperimentalFeature
        f = ExperimentalFeature(enabled=True)
        f.disable()
        assert not f.enabled
