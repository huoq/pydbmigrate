"""Tests for newly added utility modules."""
from pydbmigrate.utils.errors import (
    MigrationError, ConnectionError, SQLExecutionError,
    ValidationError, handle_errors, safe_execute, format_error_detail,
)
from pydbmigrate.utils.resilient_executor import ResilientExecutor, RetryConfig
from pydbmigrate.utils.analysis import QueryAnalyzer, SchemaInspector
from pydbmigrate.operations.composite import CompositeOperation, ConditionalOperation, TransactionalOperation
from pydbmigrate.operations.base import BaseOperation


class TestErrors:
    def test_migration_error(self):
        err = MigrationError("test error", migration_version="001", sql="SELECT 1")
        assert str(err) == "test error"
        assert err.migration_version == "001"
        assert err.sql == "SELECT 1"

    def test_subclass_errors(self):
        assert issubclass(ConnectionError, MigrationError)
        assert issubclass(SQLExecutionError, MigrationError)
        assert issubclass(ValidationError, MigrationError)

    def test_handle_errors_decorator(self):
        @handle_errors()
        def good_func():
            return 42

        assert good_func() == 42

    def test_safe_execute(self):
        def failing():
            raise ValueError("oops")

        result = safe_execute(failing, default="fallback")
        assert result == "fallback"

    def test_format_error(self):
        err = MigrationError("test")
        formatted = format_error_detail(err)
        assert "test" in formatted


class TestResilientExecutor:
    def test_retry_config_defaults(self):
        config = RetryConfig()
        assert config.max_retries == 3
        assert config.base_delay == 1.0

    def test_retry_config_custom(self):
        config = RetryConfig(max_retries=5, base_delay=2.0)
        assert config.max_retries == 5


class TestQueryAnalyzer:
    def test_extract_columns(self):
        cols = QueryAnalyzer.extract_columns("SELECT id, name FROM users")
        assert "ID" in cols or "id" in cols
        assert "NAME" in cols or "name" in cols

    def test_count_joins(self):
        sql = "SELECT * FROM users JOIN posts ON users.id = posts.user_id"
        assert QueryAnalyzer.count_joins(sql) >= 1

    def test_get_affected_tables(self):
        tables = QueryAnalyzer.get_affected_tables("INSERT INTO users VALUES (1)")
        assert "USERS" in tables or "users" in tables

    def test_has_subquery(self):
        sql = "SELECT * FROM (SELECT * FROM users) AS sub"
        assert QueryAnalyzer.has_subquery(sql)


class TestSchemaInspector:
    def test_describe_column_type(self):
        desc = SchemaInspector.describe_column_type("INTEGER")
        assert "Integer" in desc
        desc2 = SchemaInspector.describe_column_type("VARCHAR(255)")
        assert "string" in desc2.lower()

    def test_is_string_type(self):
        assert SchemaInspector.is_string_type("TEXT")
        assert SchemaInspector.is_string_type("VARCHAR(255)")
        assert not SchemaInspector.is_string_type("INTEGER")

    def test_is_numeric_type(self):
        assert SchemaInspector.is_numeric_type("INTEGER")
        assert SchemaInspector.is_numeric_type("FLOAT")
        assert not SchemaInspector.is_numeric_type("TEXT")

    def test_is_temporal_type(self):
        assert SchemaInspector.is_temporal_type("DATE")
        assert SchemaInspector.is_temporal_type("TIMESTAMP")
        assert not SchemaInspector.is_temporal_type("INTEGER")


class StubOp(BaseOperation):
    def up_sql(self, dialect: str = "sqlite") -> str:
        return "SELECT 1"

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "SELECT 0"


class TestCompositeOperation:
    def test_composite_up(self):
        op = CompositeOperation([StubOp(), StubOp()])
        sql = op.up_sql()
        assert sql.count("SELECT 1") == 2

    def test_composite_down(self):
        op = CompositeOperation([StubOp(), StubOp()])
        sql = op.down_sql()
        assert sql.count("SELECT 0") == 2

    def test_composite_add(self):
        op = CompositeOperation([])
        op.add_operation(StubOp())
        assert op.count() == 1


class TestConditionalOperation:
    def test_conditional_up(self):
        op = ConditionalOperation("SELECT 1", StubOp())
        sql = op.up_sql()
        assert "IF EXISTS" in sql


class TestTransactionalOperation:
    def test_transactional_up(self):
        op = TransactionalOperation(StubOp())
        sql = op.up_sql()
        assert "BEGIN TRANSACTION" in sql
        assert "COMMIT" in sql

    def test_transactional_down(self):
        op = TransactionalOperation(StubOp())
        sql = op.down_sql()
        assert "BEGIN TRANSACTION" in sql
        assert "SELECT 0" in sql


class TestAnalysisEdgeCases:
    def test_analyzer_empty_sql(self):
        assert QueryAnalyzer.extract_columns("") == []
        assert QueryAnalyzer.get_affected_tables("") == set()

    def test_analyzer_no_from(self):
        cols = QueryAnalyzer.extract_columns("SELECT 1")
        assert cols == []

    def test_type_checks_empty(self):
        assert not SchemaInspector.is_string_type("")
        assert not SchemaInspector.is_numeric_type("")
        assert not SchemaInspector.is_temporal_type("")


class TestErrorEdgeCases:
    def test_error_summary_empty(self):
        from pydbmigrate.utils.errors import error_summary
        assert error_summary([]) is not None

    def test_error_summary_multiple(self):
        from pydbmigrate.utils.errors import error_summary
        errors = [ValueError("a"), TypeError("b"), ValueError("c")]
        summary = error_summary(errors)
        assert "3 error(s)" in summary
        assert "ValueError" in summary
