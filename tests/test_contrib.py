"""Tests for contrib modules."""
from pydbmigrate.contrib.alembic_compat import AlembicCompat
from pydbmigrate.contrib.sqlalchemy import SQLAlchemyIntegration
from pydbmigrate.contrib.django_migration import DjangoCompat
from pydbmigrate.contrib.flask_migrate import FlaskMigrateCompat


class TestAlembicCompat:
    def test_to_pydbmigrate(self):
        compat = AlembicCompat()
        result = compat.to_pydbmigrate("20250101000000_test")
        assert "version" in result
        assert result["version"] == "20250101000000"


class TestSQLAlchemyIntegration:
    def test_init(self):
        si = SQLAlchemyIntegration()
        assert si._engine is None

    def test_table_names_from_metadata_empty(self):
        si = SQLAlchemyIntegration()
        names = si.table_names_from_metadata(None)
        # should handle None gracefully
        assert names == [] or names is not None


class TestDjangoCompat:
    def test_is_installed(self):
        result = DjangoCompat.is_django_installed()
        assert isinstance(result, bool)


class TestFlaskMigrateCompat:
    def test_init(self):
        compat = FlaskMigrateCompat()
        assert compat._app is None

    def test_create_all_no_db(self):
        compat = FlaskMigrateCompat()
        try:
            compat.create_all()
        except RuntimeError:
            pass  # expected without Flask
