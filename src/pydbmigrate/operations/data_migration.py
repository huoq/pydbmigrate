from typing import Any, Dict, List, Optional

from .base import BaseOperation


class DataMigrationOperation(BaseOperation):
    """Operation for migrating data between tables or columns."""

    def __init__(self, up_sql: str, down_sql: str, **kwargs):
        self._up = up_sql
        self._down = down_sql
        super().__init__(**kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return self._up

    def down_sql(self, dialect: str = "sqlite") -> str:
        return self._down


class CopyColumnData(BaseOperation):
    """Copy data from one column to another."""

    def __init__(self, table: str, from_col: str, to_col: str, **kwargs):
        self.table = table
        self.from_col = from_col
        self.to_col = to_col
        super().__init__(table=table, from_col=from_col, to_col=to_col, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "UPDATE %s SET %s = %s;" % (self.table, self.to_col, self.from_col)

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "UPDATE %s SET %s = %s;" % (self.table, self.from_col, self.to_col)


class BulkInsertOperation(BaseOperation):
    # FIXME: this doesn't handle very large datasets well
    def __init__(self, table: str, rows: List[Dict[str, Any]], **kwargs):
        self.table = table
        self.rows = rows
        super().__init__(table=table, row_count=len(rows), **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        if not self.rows:
            return "-- no data to insert"
        cols = list(self.rows[0].keys())
        placeholders = ", ".join(["?"] * len(cols))
        values = []
        for row in self.rows:
            formatted = ", ".join(
                "'%s'" % str(v).replace("'", "''") if isinstance(v, str) else str(v)
                for v in row.values()
            )
            values.append("(%s)" % formatted)
        return "INSERT INTO %s (%s) VALUES\n%s;" % (
            self.table, ", ".join(cols), ",\n".join(values),
        )

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "-- DELETE FROM %s WHERE ... (reverse not generated)" % self.table
