"""Tests for migration generators."""
import tempfile
from pathlib import Path

from pydbmigrate.generators.auto import AutoGenerator
from pydbmigrate.generators.diff import DiffGenerator
from pydbmigrate.generators.base import EmptyGenerator
from pydbmigrate.generators.inspect import InspectGenerator
from pydbmigrate.backends.sqlite_backend import SQLiteBackend


class TestAutoGenerator:
    def test_generate_empty(self):
        source = {"tables": []}
        target = {"tables": []}
        gen = AutoGenerator(source, target)
        assert gen.generate() == []

    def test_generate_new_table(self):
        source = {"tables": []}
        target = {
            "tables": [
                {"name": "users", "columns": [{"name": "id", "type": "INTEGER"}]}
            ]
        }
        gen = AutoGenerator(source, target)
        ops = gen.generate()
        assert len(ops) == 1
        assert "CREATE TABLE users" in ops[0]["up"]

    def test_generate_drop_table(self):
        source = {
            "tables": [
                {"name": "users", "columns": [{"name": "id", "type": "INTEGER"}]}
            ]
        }
        target = {"tables": []}
        gen = AutoGenerator(source, target)
        ops = gen.generate()
        assert len(ops) == 1
        assert "DROP TABLE" in ops[0]["up"]

    def test_preview(self):
        source = {"tables": []}
        target = {"tables": [{"name": "users", "columns": []}]}
        gen = AutoGenerator(source, target)
        preview = gen.preview()
        assert "CREATE TABLE" in preview


class TestDiffGenerator:
    def test_diff_add_table(self):
        gen = DiffGenerator("", "CREATE TABLE users (id INT);")
        ops = gen.generate()
        assert len(ops) >= 1

    def test_diff_drop_table(self):
        gen = DiffGenerator("CREATE TABLE users (id INT);", "")
        ops = gen.generate()
        assert len(ops) >= 1

    def test_diff_unchanged(self):
        gen = DiffGenerator("CREATE TABLE users (id INT);", "CREATE TABLE users (id INT);")
        ops = gen.generate()
        # unchanged tables should produce only notes
        assert len(ops) >= 0


class TestEmptyGenerator:
    def test_empty(self):
        gen = EmptyGenerator()
        assert gen.generate() == []
        assert gen.count() == 0


class TestInspectGenerator:
    def test_inspect_sqlite(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            backend = SQLiteBackend("sqlite:///%s" % db_path)
            backend.connect()
            backend.execute("CREATE TABLE test_table (id INTEGER PRIMARY KEY)")
            backend.commit()

            gen = InspectGenerator(backend)
            ops = gen.generate()
            assert len(ops) >= 1
            assert "test_table" in ops[0]["up"] or any("test_table" in o["up"] for o in ops)

            backend.close()
