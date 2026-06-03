"""
Query and schema analysis utilities.

查询和模式分析工具。
"""
import re
from typing import Any, Dict, List, Optional, Set, Tuple


class QueryAnalyzer:
    """Analyze SQL queries for structure and dependencies."""

    @staticmethod
    def extract_columns(sql: str) -> List[str]:
        """Extract column names from a SELECT query."""
        columns = []
        upper_sql = sql.strip().upper()

        # 提取 SELECT 和 FROM 之间的部分
        select_match = re.search(r"SELECT\s+(.+?)\s+FROM", upper_sql, re.DOTALL)
        if select_match:
            select_part = select_match.group(1).strip()
            for col in select_part.split(","):
                col = col.strip()
                # remove aliases and table prefixes
                if " AS " in col:
                    col = col.split(" AS ")[-1].strip()
                elif "." in col:
                    col = col.split(".")[-1].strip()
                columns.append(col)

        return columns

    @staticmethod
    def count_joins(sql: str) -> int:
        """Count the number of JOIN clauses."""
        upper_sql = sql.upper()
        count = upper_sql.count(" JOIN ")
        # adjust for CROSS JOIN, INNER JOIN, LEFT JOIN, etc.
        for prefix in ["CROSS", "INNER", "LEFT", "RIGHT", "FULL", "NATURAL"]:
            count += upper_sql.count(prefix + " JOIN ") - upper_sql.count(prefix + " JOIN")  # avoid double count
        return count

    @staticmethod
    def has_subquery(sql: str) -> bool:
        """检查SQL是否包含子查询"""
        upper_sql = sql.upper()
        # HACK: this is a simple heuristic, not 100% accurate
        select_count = 0
        paren_depth = 0
        for char in upper_sql:
            if char == "(":
                paren_depth += 1
                if paren_depth == 1:
                    # check if we just saw SELECT
                    pass
            elif char == ")":
                paren_depth -= 1
            elif char == ";":
                if paren_depth > 0:
                    select_count += 1

        return upper_sql.count("SELECT") > 1

    @staticmethod
    def get_affected_tables(sql: str) -> Set[str]:
        """Get tables affected by DML statements."""
        tables = set()
        upper_sql = sql.strip().upper()

        patterns = {
            "INSERT INTO": r"INSERT\s+INTO\s+[`'\"]?(\w+)[`'\"]?",
            "UPDATE": r"UPDATE\s+[`'\"]?(\w+)[`'\"]?",
            "DELETE FROM": r"DELETE\s+FROM\s+[`'\"]?(\w+)[`'\"]?",
        }

        for keyword, pattern in patterns.items():
            if keyword in upper_sql:
                matches = re.findall(pattern, upper_sql, re.IGNORECASE)
                tables.update(matches)

        return tables


class SchemaInspector:
    """Inspect and describe database schema."""

    @staticmethod
    def describe_column_type(sql_type: str) -> str:
        """Describe what a SQL type represents."""
        type_map = {
            "INTEGER": "Integer number",
            "INT": "Integer number",
            "BIGINT": "Large integer number",
            "SMALLINT": "Small integer number",
            "TEXT": "Text string",
            "VARCHAR": "Variable-length string",
            "CHAR": "Fixed-length string",
            "BOOLEAN": "True/false value",
            "REAL": "Floating-point number",
            "FLOAT": "Floating-point number",
            "DOUBLE": "Double-precision float",
            "BLOB": "Binary data",
            "DATE": "Date value",
            "DATETIME": "Date and time",
            "TIMESTAMP": "Timestamp",
            "NUMERIC": "Exact numeric value",
            "DECIMAL": "Exact decimal value",
            "SERIAL": "Auto-incrementing integer",
        }
        base = sql_type.upper().split("(")[0]
        return type_map.get(base, "Unknown type: %s" % sql_type)

    @staticmethod
    def is_string_type(sql_type: str) -> bool:
        """Check if a SQL type is a string type."""
        upper = sql_type.upper()
        return any(t in upper for t in ["TEXT", "VARCHAR", "CHAR", "CLOB", "NVARCHAR"])

    @staticmethod
    def is_numeric_type(sql_type: str) -> bool:
        """Check if a SQL type is numeric."""
        upper = sql_type.upper()
        return any(t in upper for t in ["INT", "NUMERIC", "DECIMAL", "FLOAT", "DOUBLE", "REAL", "SERIAL"])

    @staticmethod
    def is_temporal_type(sql_type: str) -> bool:
        """Check if a SQL type is date/time related."""
        upper = sql_type.upper()
        return any(t in upper for t in ["DATE", "TIME", "TIMESTAMP", "DATETIME", "YEAR", "INTERVAL"])
