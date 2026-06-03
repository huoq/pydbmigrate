from typing import Any, Dict, List, Optional

from .base import BaseOperation


class CreateIndexOperation(BaseOperation):
    def __init__(self, table_name: str, columns: List[str], index_name: Optional[str] = None, **kwargs):
        self.table_name = table_name
        self.columns = columns
        self.index_name = index_name or "idx_%s_%s" % (table_name, "_".join(columns))
        self.unique = kwargs.get("unique", False)
        self.using = kwargs.get("using", None)
        super().__init__(table_name=table_name, columns=columns, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        unique_str = "UNIQUE " if self.unique else ""
        using_str = " USING %s" % self.using if self.using else ""
        return "CREATE %sINDEX %s ON %s (%s)%s;" % (
            unique_str, self.index_name, self.table_name,
            ", ".join(self.columns), using_str,
        )

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "DROP INDEX %s;" % self.index_name


class DropIndexOperation(BaseOperation):
    def __init__(self, index_name: str, table_name: Optional[str] = None, **kwargs):
        self.index_name = index_name
        self.table_name = table_name
        super().__init__(index_name=index_name, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "DROP INDEX %s;" % self.index_name

    def down_sql(self, dialect: str = "sqlite") -> str:
        # 警告: 无法自动恢复被删除的索引
        return "-- Cannot auto-generate CREATE INDEX for %s" % self.index_name
