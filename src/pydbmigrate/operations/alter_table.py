"""
ALTER TABLE operations.
"""
from typing import Any, Dict, List, Optional

from .base import BaseOperation


class AlterTableOperation(BaseOperation):
    """Generic ALTER TABLE operation."""

    def __init__(self, table_name: str, actions: List[str], **kwargs):
        self.table_name = table_name
        self.actions = actions
        super().__init__(table_name=table_name, actions=actions, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        stmts = []
        for action in self.actions:
            stmts.append("ALTER TABLE %s %s;" % (self.table_name, action))
        return "\n".join(stmts)

    def down_sql(self, dialect: str = "sqlite") -> str:
        # TODO: implement reverse actions
        return "-- ALTER TABLE %s reverse not implemented" % self.table_name


class RenameTableOperation(BaseOperation):
    def __init__(self, old_name: str, new_name: str, **kwargs):
        self.old_name = old_name
        self.new_name = new_name
        super().__init__(old_name=old_name, new_name=new_name, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "ALTER TABLE %s RENAME TO %s;" % (self.old_name, self.new_name)

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "ALTER TABLE %s RENAME TO %s;" % (self.new_name, self.old_name)
