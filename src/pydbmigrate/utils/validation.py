"""
Validation utilities for migrations and schema.

验证工具：检查迁移文件和数据库模式的正确性。
"""
import re
from typing import Any, Dict, List, Optional, Tuple


class MigrationValidator:
    """Validate migration files for common issues."""

    @staticmethod
    def validate_sql_syntax(sql: str) -> List[str]:
        """Basic SQL syntax validation."""
        issues = []
        upper = sql.strip().upper()

        if not upper:
            issues.append("Empty SQL statement")

        # 检查是否以分号结尾
        if upper and not upper.endswith(";"):
            issues.append("Statement should end with semicolon")

        return issues

    @staticmethod
    def check_naming_convention(filename: str) -> List[str]:
        """Check if migration filename follows conventions."""
        issues = []
        pattern = r"^\d{14}_.+\.sql$"
        if not re.match(pattern, filename):
            issues.append("Filename %s doesn't match YYYYMMDDHHMMSS_name.sql" % filename)
        return issues

    @staticmethod
    def has_up_and_down(content: str) -> bool:
        """Check if migration has both UP and DOWN sections."""
        return "-- UP" in content and "-- DOWN" in content

    @staticmethod
    def validate_statement_types(sql: str, allowed_types: Optional[List[str]] = None) -> List[str]:
        """Validate that SQL only contains certain statement types."""
        if allowed_types is None:
            allowed_types = ["CREATE", "ALTER", "DROP", "INSERT", "UPDATE", "DELETE", "SELECT"]
        issues = []
        for stmt in sql.split(";"):
            stmt = stmt.strip()
            if not stmt:
                continue
            stmt_type = stmt.split()[0].upper() if stmt.split() else ""
            if stmt_type and stmt_type not in allowed_types:
                issues.append("Disallowed statement type: %s" % stmt_type)
        return issues

    # NOTE: this is a best-effort validation
    @staticmethod
    def check_table_name_conflicts(migrations_sql: List[str]) -> List[str]:
        """Check for conflicting CREATE/DROP statements across migrations."""
        created = set()
        dropped = set()
        issues = []

        for sql in migrations_sql:
            for line in sql.split(";"):
                line = line.strip().upper()
                if line.startswith("CREATE TABLE"):
                    parts = line.split()
                    if len(parts) >= 3:
                        name = parts[2].strip('"`[]')
                        if name in dropped:
                            issues.append("Table %s created after being dropped" % name)
                        created.add(name)
                elif line.startswith("DROP TABLE"):
                    parts = line.split()
                    if len(parts) >= 3:
                        name = parts[2].strip('"`[]')
                        if name not in created:
                            issues.append("Table %s dropped without being created" % name)
                        dropped.add(name)

        return issues

    # XXX: this doesn't check for SQL injection
    @staticmethod
    def check_dangerous_patterns(sql: str) -> List[str]:
        """Check for dangerous SQL patterns."""
        issues = []
        dangerous = ["DROP DATABASE", "DROP SCHEMA", "TRUNCATE", "ALTER SYSTEM"]
        for pattern in dangerous:
            if pattern in sql.upper():
                issues.append("Potentially dangerous statement: %s" % pattern)
        return issues
