"""
Schema diff generator - compares SQL schemas and generates migration SQL.
"""
from typing import Any, Dict, List, Optional

from .base import BaseGenerator


class DiffGenerator(BaseGenerator):
    """
    Compares two SQL schema strings and generates migration statements.

    TODO: This is a naive implementation and doesn't handle:
    - Constraint changes
    - Index changes
    - Stored procedures
    """

    def __init__(self, from_schema: str, to_schema: str, **kwargs):
        self.from_schema = from_schema
        self.to_schema = to_schema
        super().__init__(**kwargs)

    def _parse_create_statements(self, schema: str) -> Dict[str, str]:
        statements = {}
        for line in schema.split(";"):
            line = line.strip()
            if line.upper().startswith("CREATE TABLE"):
                # extract table name
                parts = line.split()
                if len(parts) >= 3:
                    table_name = parts[2].strip('"`[]')
                    statements[table_name] = line + ";"
        return statements

    def generate(self, **kwargs) -> List[Dict[str, Any]]:
        ops = []
        old_tables = self._parse_create_statements(self.from_schema)
        new_tables = self._parse_create_statements(self.to_schema)

        for tbl in new_tables:
            if tbl not in old_tables:
                ops.append({
                    "up": new_tables[tbl],
                    "down": "DROP TABLE IF EXISTS %s;" % tbl,
                    "description": "Add table %s" % tbl,
                })

        for tbl in old_tables:
            if tbl not in new_tables:
                ops.append({
                    "up": "DROP TABLE IF EXISTS %s;" % tbl,
                    "down": old_tables[tbl],
                    "description": "Drop table %s" % tbl,
                })

        # XXX: table diffs are not compared for column changes
        for tbl in new_tables:
            if tbl in old_tables and new_tables[tbl] != old_tables[tbl]:
                ops.append({
                    "up": "-- Table %s changed (manual review required)" % tbl,
                    "down": "-- Reverse of %s changes" % tbl,
                    "description": "Alter table %s" % tbl,
                })

        return ops
