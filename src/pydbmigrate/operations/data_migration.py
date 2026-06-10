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
        return f"UPDATE {self.table} SET {self.to_col} = {self.from_col};"

    def down_sql(self, dialect: str = "sqlite") -> str:
        return f"UPDATE {self.table} SET {self.from_col} = {self.to_col};"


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
            parts = []
            for v in row.values():
                if isinstance(v, str):
                    escaped = str(v).replace("'", "''")
                    parts.append(f"'{escaped}'")
                else:
                    parts.append(str(v))
            formatted = ", ".join(parts)
            values.append(f"({formatted})")
        cols_str = ", ".join(cols)
        values_str = ",\n".join(values)
        return f"INSERT INTO {self.table} ({cols_str}) VALUES\n{values_str};"

    def down_sql(self, dialect: str = "sqlite") -> str:
        return f"-- DELETE FROM {self.table} WHERE ... (reverse not generated)"
