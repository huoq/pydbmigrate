"""Tests for seeders."""
import tempfile
from pathlib import Path

from pydbmigrate.backends.sqlite_backend import SQLiteBackend
from pydbmigrate.seeds.csv_seeder import CSVSeeder
from pydbmigrate.seeds.json_seeder import JSONSeeder
from pydbmigrate.seeds.factory import FactorySeeder
from pydbmigrate.seeds.relationship import RelationshipSeeder


class TestCSVSeeder:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test.db"
        self.backend = SQLiteBackend("sqlite:///%s" % db_path)
        self.backend.connect()
        self.backend.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
        self.backend.commit()
        self.seed_dir = Path(self.tmpdir.name) / "seeds"
        self.seed_dir.mkdir()

    def teardown_method(self):
        self.backend.close()
        self.tmpdir.cleanup()

    def test_seed_from_csv(self):
        csv_path = self.seed_dir / "users.csv"
        csv_path.write_text("name,email\nAlice,alice@test.com\nBob,bob@test.com\n")
        seeder = CSVSeeder(self.backend, csv_dir=str(self.seed_dir))
        count = seeder.seed("users")
        assert count == 2

    def test_seed_all(self):
        (self.seed_dir / "users.csv").write_text("name,email\nAlice,alice@test.com\n")
        seeder = CSVSeeder(self.backend, csv_dir=str(self.seed_dir))
        results = seeder.seed_all()
        assert "users" in results

    def test_seed_file_not_found(self):
        seeder = CSVSeeder(self.backend)
        try:
            seeder.seed("nonexistent")
            assert False, "Expected FileNotFoundError"
        except FileNotFoundError:
            pass


class TestJSONSeeder:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test.db"
        self.backend = SQLiteBackend("sqlite:///%s" % db_path)
        self.backend.connect()
        self.backend.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
        self.backend.commit()

    def teardown_method(self):
        self.backend.close()
        self.tmpdir.cleanup()

    def test_seed_from_data(self):
        seeder = JSONSeeder(self.backend)
        count = seeder.seed("users", data=[{"name": "Alice", "email": "a@b.com"}])
        assert count == 1


class TestFactorySeeder:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test.db"
        self.backend = SQLiteBackend("sqlite:///%s" % db_path)
        self.backend.connect()
        self.backend.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, created_at TEXT)")
        self.backend.commit()

    def teardown_method(self):
        self.backend.close()
        self.tmpdir.cleanup()

    def test_seed_factory(self):
        seeder = FactorySeeder(self.backend)
        count = seeder.seed("users", count=10)
        assert count == 10


class TestRelationshipSeeder:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test.db"
        self.backend = SQLiteBackend("sqlite:///%s" % db_path)
        self.backend.connect()
        self.backend.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        self.backend.execute("CREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT)")
        self.backend.commit()

    def teardown_method(self):
        self.backend.close()
        self.tmpdir.cleanup()

    def test_seed_parent_child(self):
        seeder = RelationshipSeeder(self.backend)
        ids = seeder.seed_parent("users", [{"name": "Alice"}, {"name": "Bob"}])
        assert len(ids) > 0
        count = seeder.seed_child("posts", "users", [{"title": "Post 1"}, {"title": "Post 2"}], "user_id")
        assert count == 2
