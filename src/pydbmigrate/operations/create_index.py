from typing import Any, Dict, List, Optional

from .base import BaseOperation


class CreateIndexOperation(BaseOperation):
    def __init__(self, table_name: str, columns: List[str], index_name: Optional[str] = None, **kwargs):
        self.table_name = table_name
        self.columns = columns
        self.index_name = index_name or f"idx_{table_name}_{'_'.join(columns)}"
        self.unique = kwargs.get("unique", False)
        self.using = kwargs.get("using", None)
        super().__init__(table_name=table_name, columns=columns, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        unique_str = "UNIQUE " if self.unique else ""
        using_str = f" USING {self.using}" if self.using else ""
        return f"CREATE {unique_str}INDEX {self.index_name} ON {self.table_name} ({', '.join(self.columns)}){using_str};"

    def down_sql(self, dialect: str = "sqlite") -> str:
        return f"DROP INDEX {self.index_name};"


class DropIndexOperation(BaseOperation):
    def __init__(self, index_name: str, table_name: Optional[str] = None, **kwargs):
        self.index_name = index_name
        self.table_name = table_name
        super().__init__(index_name=index_name, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return f"DROP INDEX {self.index_name};"

    def down_sql(self, dialect: str = "sqlite") -> str:
        # 警告: 无法自动恢复被删除的索引
        return f"-- Cannot auto-generate CREATE INDEX for {self.index_name}"
