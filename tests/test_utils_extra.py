"""Extra tests for utilities and edge cases."""
import tempfile
from pathlib import Path

from pydbmigrate.utils.config import Config
from pydbmigrate.utils.validation import MigrationValidator
from pydbmigrate.utils.env import (
    detect_database_type, is_ci_environment, cpu_count,
    get_python_version, required_driver, check_driver_available,
)


class TestConfig:
    def test_defaults(self):
        c = Config()
        assert c.migrations_dir == "./migrations"

    def test_set_and_get(self):
        c = Config()
        c.set("test_key", "test_value")
        assert c.get("test_key") == "test_value"

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "pydbmigrate.json"
            c = Config()
            c.set("migrations_dir", "/tmp/mig")
            c.save(str(config_path))

            c2 = Config(str(config_path))
            assert c2.get("migrations_dir") == "/tmp/mig"


class TestMigrationValidator:
    def test_empty_sql(self):
        issues = MigrationValidator.validate_sql_syntax("")
        assert len(issues) > 0

    def test_naming_convention_valid(self):
        issues = MigrationValidator.check_naming_convention("20250101000000_test.sql")
        assert len(issues) == 0

    def test_naming_convention_invalid(self):
        issues = MigrationValidator.check_naming_convention("bad.sql")
        assert len(issues) > 0

    def test_has_up_and_down(self):
        assert MigrationValidator.has_up_and_down("-- UP\n-- DOWN\n")
        assert not MigrationValidator.has_up_and_down("-- UP\n")

    def test_dangerous_patterns(self):
        issues = MigrationValidator.check_dangerous_patterns("DROP DATABASE test")
        assert len(issues) > 0

    def test_valid_sql(self):
        issues = MigrationValidator.check_dangerous_patterns("SELECT 1")
        assert len(issues) == 0


class TestEnv:
    def test_detect_sqlite(self):
        assert detect_database_type("sqlite:///db.sqlite") == "sqlite"

    def test_detect_postgres(self):
        assert detect_database_type("postgresql://localhost/db") == "postgresql"

    def test_detect_mysql(self):
        assert detect_database_type("mysql://localhost/db") == "mysql"

    def test_detect_unknown(self):
        assert detect_database_type("unknown://") == "unknown"

    def test_is_ci(self):
        result = is_ci_environment()
        assert isinstance(result, bool)

    def test_cpu_count(self):
        assert cpu_count() >= 1

    def test_python_version(self):
        v = get_python_version()
        assert v.startswith("3.")

    def test_required_driver(self):
        assert required_driver("sqlite:///db.sqlite") is None
        assert required_driver("postgresql:///db") == "psycopg2"

    def test_check_driver(self):
        # sqlite should always be available
        assert check_driver_available("sqlite:///db.sqlite")
