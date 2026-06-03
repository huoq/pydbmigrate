"""
Composite migration - run multiple sub-migrations as one.

组合迁移 - 将多个子迁移合并为一个执行。
"""
from typing import Any, Dict, List, Optional

from .base import BaseOperation


class CompositeOperation(BaseOperation):
    """Combine multiple operations into a single composite operation."""

    def __init__(self, operations: List[BaseOperation], **kwargs):
        self.operations = operations
        super().__init__(operation_count=len(operations), **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        parts = []
        for op in self.operations:
            sql = op.up_sql(dialect)
            if sql:
                parts.append(sql)
        return "\n\n".join(parts)

    def down_sql(self, dialect: str = "sqlite") -> str:
        parts = []
        for op in reversed(self.operations):
            sql = op.down_sql(dialect)
            if sql:
                parts.append(sql)
        return "\n\n".join(parts)

    def add_operation(self, op: BaseOperation):
        self.operations.append(op)

    def count(self) -> int:
        return len(self.operations)


class ConditionalOperation(BaseOperation):
    """Execute an operation only if a condition is met."""

    def __init__(self, condition_sql: str, operation: BaseOperation, **kwargs):
        self.condition_sql = condition_sql
        self.operation = operation
        super().__init__(**kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "DO $$\nBEGIN\nIF EXISTS (%s) THEN\n%s\nEND IF;\nEND $$;" % (
            self.condition_sql,
            self.operation.up_sql(dialect),
        )

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "-- ConditionalOperation: reverse not available"


class TransactionalOperation(BaseOperation):
    """Wrap an operation in a transaction."""

    def __init__(self, operation: BaseOperation, **kwargs):
        self.operation = operation
        super().__init__(**kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "BEGIN TRANSACTION;\n%s\nCOMMIT;" % self.operation.up_sql(dialect)

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "BEGIN TRANSACTION;\n%s\nCOMMIT;" % self.operation.down_sql(dialect)
