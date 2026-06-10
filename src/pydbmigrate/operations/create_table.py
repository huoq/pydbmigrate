from typing import Any, Dict, List, Optional

from .base import BaseOperation


class CreateTableOperation(BaseOperation):
    def __init__(self, table_name: str, columns: List[Dict[str, Any]], **kwargs):
        self.table_name = table_name
        self.columns = columns
        super().__init__(table_name=table_name, columns=columns, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        cols = []
        for col in self.columns:
            col_def = f"{col['name']} {col['type']}"
            if col.get("primary_key"):
                col_def += " PRIMARY KEY"
            if col.get("nullable") is False:
                col_def += " NOT NULL"
            if col.get("unique"):
                col_def += " UNIQUE"
            if col.get("default") is not None:
                col_def += f" DEFAULT {col['default']}"
            if col.get("auto_increment"):
                if dialect == "sqlite":
                    pass  # SQLite autoincrement is implicit
                elif dialect == "postgres":
                    col_def = col["name"] + " SERIAL"
            cols.append(col_def)

        cols_str = ",\n".join(cols)
        sql = f"CREATE TABLE {self.table_name} (\n{cols_str}\n)"
        return sql

    def down_sql(self, dialect: str = "sqlite") -> str:
        return f"DROP TABLE {self.table_name};"


class CreateTableIfNotExists(CreateTableOperation):
    def up_sql(self, dialect: str = "sqlite") -> str:
        sql = super().up_sql(dialect)
        return sql.replace("CREATE TABLE", "CREATE TABLE IF NOT EXISTS", 1)
