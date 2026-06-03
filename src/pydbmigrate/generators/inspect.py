"""
Inspect a live database and generate migration scripts.
"""
import logging
from typing import Any, Dict, List, Optional

from .base import BaseGenerator

logger = logging.getLogger(__name__)


class InspectGenerator(BaseGenerator):
    def __init__(self, backend, **kwargs):
        self.backend = backend
        super().__init__(**kwargs)

    def generate(self, **kwargs) -> List[Dict[str, Any]]:
        """Generate create-table statements for all existing tables."""
        # HACK: we need a reliable way to get all tables
        ops = []
        try:
            tables = self._get_all_tables()
            for tbl in tables:
                cols = self.backend.get_columns(tbl)
                col_defs = []
                for c in cols:
                    col_defs.append("%s %s" % (c["name"], c["type"]))
                create_sql = "CREATE TABLE %s (\n  %s\n);" % (tbl, ",\n  ".join(col_defs))
                ops.append({
                    "up": create_sql,
                    "down": "DROP TABLE IF EXISTS %s;" % tbl,
                    "description": "Recreate table %s" % tbl,
                })
        except Exception as e:
            logger.error("Failed to inspect database: %s", e)
            raise
        return ops

    def _get_all_tables(self) -> List[str]:
        """Try to get all table names from the connected database."""
        try:
            cur = self.backend.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
            )
            return [row[0] for row in cur.fetchall()]
        except Exception:
            # fallback for SQLite
            try:
                cur = self.backend.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name != '_migrations'"
                )
                return [row[0] for row in cur.fetchall()]
            except Exception:
                return []

    # NOTE: this is a convenience method
    def generate_migration_file(self, output_dir: str, name: str = "inspect_initial"):
        """Generate a full migration file from database inspection."""
        import os
        from datetime import datetime

        ops = self.generate()
        up_parts = []
        down_parts = []
        for op in ops:
            up_parts.append(op["up"])
            down_parts.append(op["down"])

        version = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        content = "-- UP\n%s\n\n-- DOWN\n%s\n" % ("\n".join(up_parts), "\n".join(down_parts))
        fpath = os.path.join(output_dir, "%s_%s.sql" % (version, name))
        with open(fpath, "w") as f:
            f.write(content)
        return fpath
