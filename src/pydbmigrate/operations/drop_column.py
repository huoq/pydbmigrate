from typing import Any, Optional

from .base import BaseOperation


class DropColumnOperation(BaseOperation):
    def __init__(self, table_name: str, column_name: str, column_definition: Optional[str] = None, **kwargs):
        self.table_name = table_name
        self.column_name = column_name
        # we need the column definition for reverse migration
        self.column_definition = column_definition
        super().__init__(table_name=table_name, column_name=column_name, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        if dialect == "sqlite":
            # 老版本SQLite不支持DROP COLUMN
            return "-- DROP COLUMN %s.%s not supported in this SQLite version" % (self.table_name, self.column_name)
        return "ALTER TABLE %s DROP COLUMN %s;" % (self.table_name, self.column_name)

    def down_sql(self, dialect: str = "sqlite") -> str:
        if self.column_definition:
            return "ALTER TABLE %s ADD COLUMN %s;" % (self.table_name, self.column_definition)
        raise ValueError("column_definition required for reverse migration: %s.%s" % (self.table_name, self.column_name))

    # XXX: this is experimental, might not work for all cases
    def _get_sqlite_rework_sql(self) -> str:
        return "-- TODO: generate recreate table SQL for SQLite"
