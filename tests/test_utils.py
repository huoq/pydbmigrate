"""Tests for utility modules."""
import tempfile
from pathlib import Path

from pydbmigrate.utils.sql_parser import SQLParser
from pydbmigrate.utils.schema_diff import SchemaDiffer
from pydbmigrate.utils.dependency import DependencyResolver
from pydbmigrate.utils.locking import MigrationLock, LockError
from pydbmigrate.utils.script_gen import ScriptGenerator
from pydbmigrate.utils.dry_run import DryRunFormatter
from pydbmigrate.utils.progress import ProgressTracker
from pydbmigrate.utils.hashing import ContentHasher


class TestSQLParser:
    def test_split_statements(self):
        sql = "SELECT 1; SELECT 2;"
        stmts = SQLParser.split_statements(sql)
        assert len(stmts) == 2

    def test_get_statement_type(self):
        assert SQLParser.get_statement_type("CREATE TABLE ...") == "CREATE"
        assert SQLParser.get_statement_type("SELECT * FROM ...") == "SELECT"
        assert SQLParser.get_statement_type("INSERT INTO ...") == "INSERT"

    def test_extract_table_names(self):
        tables = SQLParser.extract_table_names("SELECT * FROM users JOIN posts")
        assert len(tables) >= 2  # users and posts
        assert "USERS" in tables
        assert "POSTS" in tables

    def test_strip_comments(self):
        cleaned = SQLParser.strip_comments("-- comment\nSELECT 1")
        assert "SELECT" in cleaned
        assert "comment" not in cleaned


class TestSchemaDiffer:
    def test_diff_add_table(self):
        differ = SchemaDiffer({"tables": []}, {"tables": [{"name": "users", "columns": []}]})
        diffs = differ.diff_tables()
        assert len(diffs) == 1
        assert diffs[0]["type"] == "add_table"

    def test_diff_drop_table(self):
        differ = SchemaDiffer({"tables": [{"name": "users", "columns": []}]}, {"tables": []})
        diffs = differ.diff_tables()
        assert len(diffs) == 1
        assert diffs[0]["type"] == "drop_table"

    def test_diff_add_column(self):
        old = {"tables": [{"name": "users", "columns": [{"name": "id"}]}]}
        new = {"tables": [{"name": "users", "columns": [{"name": "id"}, {"name": "name"}]}]}
        differ = SchemaDiffer(old, new)
        diffs = differ.diff_tables()
        assert any(d["type"] == "add_column" for d in diffs)

    def test_summary(self):
        differ = SchemaDiffer({"tables": []}, {"tables": [{"name": "users", "columns": []}]})
        summary = differ.summary()
        assert "+1" in summary


class TestDependencyResolver:
    def test_simple_deps(self):
        r = DependencyResolver()
        r.add_dependency("003", "002")
        r.add_dependency("002", "001")
        resolved = r.resolve()
        assert resolved.index("001") < resolved.index("002")
        assert resolved.index("002") < resolved.index("003")

    def test_circular_detection(self):
        r = DependencyResolver()
        r.add_dependency("001", "002")
        r.add_dependency("002", "001")
        try:
            r.resolve()
            assert False, "Expected circular dependency error"
        except ValueError:
            pass

    def test_reverse(self):
        r = DependencyResolver()
        r.add_dependency("002", "001")
        rev = r.reverse()
        assert rev[-1] == "001"

    def test_dependency_tree(self):
        r = DependencyResolver()
        r.add_dependency("003", "002")
        r.add_dependency("002", "001")
        tree = r.dependency_tree("003")
        assert "002" in tree or "001" in tree


class TestMigrationLock:
    def test_lock_release(self):
        lock = MigrationLock()
        assert lock.acquire()
        lock.release()

    def test_double_lock_fails(self):
        lock1 = MigrationLock()
        lock2 = MigrationLock()
        assert lock1.acquire()
        assert not lock2.acquire()
        lock1.release()
        lock2.release()

    def test_context_manager(self):
        with MigrationLock(timeout=5):
            pass


class TestScriptGenerator:
    def test_generate(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gen = ScriptGenerator(tmpdir)
            path = gen.generate("test_migration", "SELECT 1", "SELECT 2")
            assert Path(path).exists()
            content = Path(path).read_text()
            assert "SELECT 1" in content
            assert "SELECT 2" in content

    def test_list_migrations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gen = ScriptGenerator(tmpdir)
            gen.generate("m1", "SELECT 1")
            gen.generate("m2", "SELECT 2")
            migrations = gen.list_migrations()
            assert len(migrations) == 2


class TestDryRunFormatter:
    def test_format_header(self):
        f = DryRunFormatter()
        assert "DRY RUN" in f.format_header()

    def test_format_summary(self):
        f = DryRunFormatter()
        summary = f.format_summary(5, 3, 1)
        assert "5" in summary
        assert "3" in summary
        assert "1" in summary


class TestProgressTracker:
    def test_progress(self):
        tracker = ProgressTracker(total=5, description="Testing")
        tracker.start()
        tracker.update(3)
        tracker.finish()

    def test_progress_set(self):
        tracker = ProgressTracker(total=10)
        tracker.start()
        tracker.set(5)
        tracker.finish()


class TestContentHasher:
    def test_hash_content(self):
        h = ContentHasher.hash_content("test content")
        assert isinstance(h, str)
        assert len(h) == 64  # sha256 hex

    def test_verify(self):
        content = "test content"
        h = ContentHasher.hash_content(content)
        assert ContentHasher.verify(content, h)

    def test_hash_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("test content")
            tmp = f.name
        h = ContentHasher.hash_file(tmp)
        assert len(h) == 64
        Path(tmp).unlink()

    def test_legacy_hash(self):
        h = ContentHasher.legacy_hash("test")
        assert len(h) == 32  # md5 hex
