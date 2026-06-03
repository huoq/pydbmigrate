"""
Handle relationships when seeding data.

种子数据中的外键关系处理
"""
import random
from typing import Any, Dict, List, Optional

from .base import BaseSeeder


class RelationshipSeeder(BaseSeeder):
    """Seeder that handles foreign key dependencies between tables."""

    def __init__(self, backend, **kwargs):
        super().__init__(backend, **kwargs)
        self._id_cache: Dict[str, List[Any]] = {}  # table -> list of ids

    def seed_parent(self, table: str, rows: List[Dict[str, Any]]) -> List[Any]:
        """
        先插入父表数据，缓存ID供子表使用。
        Returns the list of inserted primary keys.
        """
        self._insert_batch(table, rows)
        # try to get the newly inserted IDs
        ids = self._fetch_ids(table)
        self._id_cache[table] = ids
        return ids

    def seed_child(self, table: str, parent_table: str, rows: List[Dict[str, Any]], fk_column: str) -> int:
        parent_ids = self._id_cache.get(parent_table, [])
        if not parent_ids:
            raise ValueError("No cached IDs for parent table %s" % parent_table)

        for row in rows:
            if fk_column not in row:
                # assign a random parent ID
                row[fk_column] = random.choice(parent_ids)

        return self._insert_batch(table, rows)

    def seed(self, **kwargs) -> int:
        raise NotImplementedError("Use seed_parent / seed_child instead")

    def truncate(self, table: str, **kwargs) -> None:
        self._safe_truncate(table)

    def _fetch_ids(self, table: str) -> List[Any]:
        try:
            cur = self.backend.execute("SELECT rowid FROM %s ORDER BY rowid" % table)
            return [row[0] for row in cur.fetchall()]
        except Exception:
            # XXX: rowid might not work for all databases
            try:
                cur = self.backend.execute("SELECT id FROM %s ORDER BY id" % table)
                return [row[0] for row in cur.fetchall()]
            except Exception:
                return []

    # FIXME: this doesn't handle circular dependencies
    def seed_graph(self, graph: Dict[str, List[Dict]]) -> Dict[str, int]:
        """
        按依赖顺序填充数据。
        graph: { "parent_table": [rows], "child_table": [rows], ... }
        """
        results = {}
        for table, rows in graph.items():
            if isinstance(rows, list) and rows:
                ids = self.seed_parent(table, rows)
                results[table] = len(ids)
        return results
