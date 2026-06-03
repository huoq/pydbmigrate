"""
Script generation helpers - creates migration script files.
"""
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..migration import Migration


class ScriptGenerator:
    """Helper class for generating migration script files."""

    TEMPLATE_UP_DOWN = """-- {filename}
-- UP
{up_sql}

-- DOWN
{down_sql}
"""

    TEMPLATE_UP_ONLY = """-- {filename}
-- UP
{up_sql}
"""

    def __init__(self, migrations_dir: str = "./migrations"):
        self.migrations_dir = Path(migrations_dir)

    def generate(self, name: str, up_sql: str, down_sql: str = "") -> str:
        """生成一个迁移文件"""
        self.migrations_dir.mkdir(parents=True, exist_ok=True)

        now = datetime.now(timezone.utc)
        version = now.strftime("%Y%m%d%H%M%S")

        clean_name = name.lower().strip()
        clean_name = re.sub(r"[^a-z0-9]+", "_", clean_name).strip("_")

        filename = "%s_%s.sql" % (version, clean_name)
        filepath = self.migrations_dir / filename

        if down_sql:
            content = self.TEMPLATE_UP_DOWN.format(
                filename=filename, up_sql=up_sql, down_sql=down_sql
            )
        else:
            content = self.TEMPLATE_UP_ONLY.format(
                filename=filename, up_sql=up_sql
            )

        filepath.write_text(content, encoding="utf-8")
        return str(filepath)

    def generate_from_operations(self, name: str, operations: List) -> str:
        """从 Operation 对象列表生成迁移文件"""
        up_parts = []
        down_parts = []
        for op in operations:
            up_parts.append(op.up_sql())
            down_parts.append(op.down_sql())

        return self.generate(
            name=name,
            up_sql="\n\n".join(up_parts),
            down_sql="\n\n".join(down_parts),
        )

    # XXX: this function may produce invalid SQL for complex schemas
    def generate_from_schema_sql(self, name: str, schema_sql: str) -> str:
        """从完整的CREATE TABLE语句生成迁移"""
        return self.generate(name=name, up_sql=schema_sql, down_sql="")

    def list_migrations(self) -> List[Migration]:
        migrations = []
        if not self.migrations_dir.exists():
            return migrations
        for f in sorted(self.migrations_dir.glob("*.sql")):
            try:
                migrations.append(Migration.from_file(f))
            except ValueError:
                continue
        return migrations
