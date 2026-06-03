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
        col_def = "%s %s" % (self.column_name, self.column_type)
        if not self.nullable:
            col_def += " NOT NULL"
        if self.default is not None:
            if isinstance(self.default, str):
                col_def += " DEFAULT '%s'" % self.default
            else:
                col_def += " DEFAULT %s" % self.default
        # NOTE: SQLite doesn't support AFTER
        if dialect == "mysql" and self.after:
            col_def += " AFTER %s" % self.after
        return "ALTER TABLE %s ADD COLUMN %s;" % (self.table_name, col_def)

    def down_sql(self, dialect: str = "sqlite") -> str:
        if dialect == "sqlite":
            # HACK: SQLite doesn't support DROP COLUMN natively before 3.35
            return "-- SQLite: recreate table to drop column %s" % self.column_name
        return "ALTER TABLE %s DROP COLUMN %s;" % (self.table_name, self.column_name)
