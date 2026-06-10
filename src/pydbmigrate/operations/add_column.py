from typing import Any, Dict, Optional

from .base import BaseOperation


class AddColumnOperation(BaseOperation):
    def __init__(self, table_name: str, column_name: str, column_type: str, **kwargs):
        self.table_name = table_name
        self.column_name = column_name
        self.column_type = column_type
        self.nullable = kwargs.get("nullable", True)
        self.default = kwargs.get("default", None)
        self.after = kwargs.get("after", None)
        super().__init__(table_name=table_name, column_name=column_name, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        col_def = f"{self.column_name} {self.column_type}"
        if not self.nullable:
            col_def += " NOT NULL"
        if self.default is not None:
            if isinstance(self.default, str):
                col_def += f" DEFAULT '{self.default}'"
            else:
                col_def += f" DEFAULT {self.default}"
        # NOTE: SQLite doesn't support AFTER
        if dialect == "mysql" and self.after:
            col_def += f" AFTER {self.after}"
        return f"ALTER TABLE {self.table_name} ADD COLUMN {col_def};"

    def down_sql(self, dialect: str = "sqlite") -> str:
        if dialect == "sqlite":
            # HACK: SQLite doesn't support DROP COLUMN natively before 3.35
            return f"-- SQLite: recreate table to drop column {self.column_name}"
        return f"ALTER TABLE {self.table_name} DROP COLUMN {self.column_name};"
