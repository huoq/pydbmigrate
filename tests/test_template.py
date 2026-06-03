import tempfile
from pathlib import Path

from pydbmigrate.template import MigrationTemplate


class TestTemplate:
    def test_create_migration_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = MigrationTemplate.create("add_users_table", tmpdir)
            filepath = Path(path)
            assert filepath.exists()
            assert filepath.suffix == ".sql"
            assert "add_users_table" in filepath.stem
            content = filepath.read_text(encoding="utf-8")
            assert "-- UP" in content
            assert "-- DOWN" in content

    def test_name_normalization(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = MigrationTemplate.create("  Add USERS   Table! ", tmpdir)
            filepath = Path(path)
            assert "add_users_table" in filepath.stem
