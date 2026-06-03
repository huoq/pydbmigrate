import tempfile
from pathlib import Path

from pydbmigrate.migration import Migration


class TestMigration:
    def test_filename_property(self):
        m = Migration(version="20250101000000", name="add_users")
        assert m.filename == "20250101000000_add_users.sql"

    def test_from_file(self):
        content = """-- UP
CREATE TABLE users (id INTEGER PRIMARY KEY);
-- DOWN
DROP TABLE users;
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".sql", prefix="20250101000000_add_users_", delete=False, encoding="utf-8"
        ) as f:
            f.write(content)
            tmp = f.name

        path = Path(tmp)
        new_name = path.parent / "20250101000000_add_users.sql"
        path.rename(new_name)

        m = Migration.from_file(new_name)
        assert m.version == "20250101000000"
        assert m.name == "add_users"
        assert "CREATE TABLE users" in m.up_sql
        assert "DROP TABLE users" in m.down_sql

        new_name.unlink()

    def test_from_file_no_down(self):
        content = """-- UP
CREATE TABLE users (id INTEGER PRIMARY KEY);
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".sql", prefix="20250101000000_no_down_", delete=False, encoding="utf-8"
        ) as f:
            f.write(content)
            tmp = f.name

        path = Path(tmp)
        new_name = path.parent / "20250101000000_no_down.sql"
        path.rename(new_name)

        m = Migration.from_file(new_name)
        assert m.version == "20250101000000"
        assert m.name == "no_down"
        assert "CREATE TABLE users" in m.up_sql
        assert m.down_sql == ""

        new_name.unlink()

    def test_invalid_filename(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".sql", prefix="bad_file_", delete=False, encoding="utf-8"
        ) as f:
            f.write("-- UP\nSELECT 1;")
            tmp = f.name

        path = Path(tmp)
        new_name = path.parent / "bad_file.sql"
        path.rename(new_name)

        try:
            Migration.from_file(new_name)
            assert False, "Expected ValueError"
        except ValueError:
            pass

        new_name.unlink()
