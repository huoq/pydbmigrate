from typing import Any, Dict, List, Optional

from .base import BaseOperation


class BulkInsertOperation(BaseOperation):
    """Bulk insert many rows into a table."""

    def __init__(self, table: str, rows: List[Dict[str, Any]], **kwargs):
        self.table = table
        self.rows = rows
        super().__init__(table=table, row_count=len(rows), **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        if not self.rows:
            return "-- empty insert"
        cols = list(self.rows[0].keys())
        values_lines = []
        for row in self.rows:
            vals = []
            for c in cols:
                v = row[c]
                if v is None:
                    vals.append("NULL")
                elif isinstance(v, str):
                    escaped = v.replace("'", "''")
                    vals.append(f"'{escaped}'")
                elif isinstance(v, bool):
                    vals.append("1" if v else "0")
                else:
                    vals.append(str(v))
            values_lines.append(f"({', '.join(vals)})")

        cols_str = ", ".join(cols)
        values_str = ",\n".join(values_lines)
        return f"INSERT INTO {self.table} ({cols_str}) VALUES\n{values_str};"

    def down_sql(self, dialect: str = "sqlite") -> str:
        return f"-- DELETE FROM {self.table} WHERE ... (reverse not generated)"
