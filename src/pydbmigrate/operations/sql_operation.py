from typing import Any, Optional

from .base import BaseOperation


class RawSQLOperation(BaseOperation):
    """Execute raw SQL for both directions."""

    def __init__(self, up: str, down: Optional[str] = None, **kwargs):
        self._up_sql = up
        self._down_sql = down or ""
        super().__init__(**kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return self._up_sql

    def down_sql(self, dialect: str = "sqlite") -> str:
        return self._down_sql


class ExplainAnalyzeOperation(RawSQLOperation):
    """EXPLAIN ANALYZE a query - useful for debugging."""
    # TODO: make this actually capture output

    def __init__(self, query: str, **kwargs):
        explain_sql = "EXPLAIN ANALYZE %s" % query
        super().__init__(up=explain_sql, **kwargs)


class BatchSQLOperation(BaseOperation):
    """Execute multiple SQL statements in sequence."""

    def __init__(self, statements: list, **kwargs):
        self._statements = statements
        super().__init__(statement_count=len(statements), **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "\n".join(self._statements)

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "-- BatchSQL reverse not available"
