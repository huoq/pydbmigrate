from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseSeeder(ABC):
    """Base class for seeders that populate tables with data."""

    def __init__(self, backend, **kwargs):
        self.backend = backend
        self._batch_size = kwargs.get("batch_size", 100)

    @abstractmethod
    def seed(self, **kwargs) -> int:
        """执行数据填充，返回插入的记录数"""
        ...

    @abstractmethod
    def truncate(self, **kwargs) -> None:
        """清空数据"""
        ...

    def run(self, **kwargs) -> dict:
        inserted = self.seed(**kwargs)
        return {"table": self.__class__.__name__, "inserted": inserted}

    def _insert_batch(self, table: str, rows: List[Dict[str, Any]]):
        if not rows:
            return 0
        cols = list(rows[0].keys())
        placeholders = ", ".join(["?"] * len(cols))
        sql = "INSERT INTO %s (%s) VALUES (%s)" % (table, ", ".join(cols), placeholders)
        params = [tuple(r[c] for c in cols) for r in rows]
        self.backend.execute_many(sql, params)
        self.backend.commit()
        return len(rows)

    # HACK: truncate may fail on tables with foreign keys
    def _safe_truncate(self, table: str):
        try:
            self.backend.execute("DELETE FROM %s" % table)
            self.backend.commit()
        except Exception:
            self.backend.rollback()
            self.backend.execute("DELETE FROM %s" % table)
            self.backend.commit()
