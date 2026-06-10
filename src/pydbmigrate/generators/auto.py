"""
Auto-generator that detects schema changes by comparing two database snapshots.
"""
from typing import Any, Dict, List, Optional

from .base import BaseGenerator


class AutoGenerator(BaseGenerator):
    """Automatically detect and generate migrations from schema differences."""

    def __init__(self, source_schema: Dict[str, Any], target_schema: Dict[str, Any], **kwargs):
        self.source = source_schema
        self.target = target_schema
        super().__init__(**kwargs)

    def generate(self, **kwargs) -> List[Dict[str, Any]]:
        ops = []
        source_tables = {t["name"]: t for t in self.source.get("tables", [])}
        target_tables = {t["name"]: t for t in self.target.get("tables", [])}

        # 新增的表
        for name, table in target_tables.items():
            if name not in source_tables:
                ops.append(self._gen_create_table(name, table))

        # 删除的表
        for name, table in source_tables.items():
            if name not in target_tables:
                ops.append(self._gen_drop_table(name, table))

        # 修改的表 (比较列差异)
        for name in source_tables:
            if name in target_tables:
                col_ops = self._diff_columns(name, source_tables[name], target_tables[name])
                ops.extend(col_ops)

        return ops

    def _gen_create_table(self, name: str, table: dict) -> dict:
        cols = ", ".join(f"{c['name']} {c['type']}" for c in table.get("columns", []))
        return {
            "up": f"CREATE TABLE {name} ({cols});",
            "down": f"DROP TABLE {name};",
            "description": f"Create table {name}",
        }

    def _gen_drop_table(self, name: str, table: dict) -> dict:
        cols = ", ".join(f"{c['name']} {c['type']}" for c in table.get("columns", []))
        return {
            "up": f"DROP TABLE {name};",
            "down": f"CREATE TABLE {name} ({cols});",
            "description": f"Drop table {name}",
        }

    # NOTE: this doesn't handle renames or type changes yet
    def _diff_columns(self, table_name: str, source: dict, target: dict) -> list:
        ops = []
        src_cols = {c["name"]: c for c in source.get("columns", [])}
        tgt_cols = {c["name"]: c for c in target.get("columns", [])}

        for name in tgt_cols:
            if name not in src_cols:
                ops.append({
                    "up": f"ALTER TABLE {table_name} ADD COLUMN {name} {tgt_cols[name]['type']};",
                    "down": f"ALTER TABLE {table_name} DROP COLUMN {name};",
                    "description": f"Add column {table_name}.{name}",
                })

        for name in src_cols:
            if name not in tgt_cols:
                ops.append({
                    "up": f"ALTER TABLE {table_name} DROP COLUMN {name};",
                    "down": f"ALTER TABLE {table_name} ADD COLUMN {name} {src_cols[name]['type']};",
                    "description": f"Drop column {table_name}.{name}",
                })

        return ops
