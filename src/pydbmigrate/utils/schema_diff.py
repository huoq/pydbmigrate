from typing import Any, Dict, List, Optional, Tuple


class SchemaDiffer:
    """
    Compare two database schemas and produce a list of differences.

    比较两个数据库模式并生成差异列表。
    """

    def __init__(self, old_schema: Dict[str, Any], new_schema: Dict[str, Any]):
        self.old = old_schema
        self.new = new_schema

    def diff_tables(self) -> List[Dict[str, Any]]:
        """Find added, removed, and modified tables."""
        old_tables = {t["name"]: t for t in self.old.get("tables", [])}
        new_tables = {t["name"]: t for t in self.new.get("tables", [])}

        diffs = []

        for name in new_tables:
            if name not in old_tables:
                diffs.append({"type": "add_table", "name": name, "table": new_tables[name]})

        for name in old_tables:
            if name not in new_tables:
                diffs.append({"type": "drop_table", "name": name, "table": old_tables[name]})

        for name in new_tables:
            if name in old_tables:
                col_diffs = self._diff_columns(name, old_tables[name], new_tables[name])
                diffs.extend(col_diffs)

        return diffs

    def _diff_columns(self, table: str, old_table: dict, new_table: dict) -> list:
        diffs = []
        old_cols = {c["name"]: c for c in old_table.get("columns", [])}
        new_cols = {c["name"]: c for c in new_table.get("columns", [])}

        for name in new_cols:
            if name not in old_cols:
                diffs.append({"type": "add_column", "table": table, "name": name, "column": new_cols[name]})

        for name in old_cols:
            if name not in new_cols:
                diffs.append({"type": "drop_column", "table": table, "name": name, "column": old_cols[name]})

        for name in new_cols:
            if name in old_cols and old_cols[name] != new_cols[name]:
                diffs.append({
                    "type": "modify_column",
                    "table": table,
                    "name": name,
                    "old": old_cols[name],
                    "new": new_cols[name],
                })

        return diffs

    # TODO: add index comparison
    def diff_indexes(self) -> List[Dict[str, Any]]:
        return []

    def diff_foreign_keys(self) -> List[Dict[str, Any]]:
        return []

    def summary(self) -> str:
        diffs = self.diff_tables()
        added = sum(1 for d in diffs if d["type"] == "add_table")
        dropped = sum(1 for d in diffs if d["type"] == "drop_table")
        modified = sum(1 for d in diffs if d["type"] in ("add_column", "drop_column", "modify_column"))
        return "Tables: +%d -%d; Columns changed: %d" % (added, dropped, modified)
