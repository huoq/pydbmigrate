"""
Simple SQL parser for splitting and analyzing SQL statements.

NOTE: This is NOT a full SQL parser. It just handles basic statement splitting.
"""
import re
from typing import Dict, List, Optional, Tuple


class SQLParser:
    """Parse and analyze SQL statements."""

    @staticmethod
    def split_statements(sql: str) -> List[str]:
        """Split SQL text into individual statements."""
        stmts = []
        current = []
        in_string = False
        string_char = None

        for char in sql:
            if in_string:
                current.append(char)
                if char == string_char:
                    in_string = False
            elif char in ("'", '"'):
                in_string = True
                string_char = char
                current.append(char)
            elif char == ";":
                current.append(char)
                stmts.append("".join(current).strip())
                current = []
            else:
                current.append(char)

        remaining = "".join(current).strip()
        if remaining:
            stmts.append(remaining)

        return [s for s in stmts if s]

    @staticmethod
    def get_statement_type(sql: str) -> str:
        """Get the type of SQL statement (SELECT, INSERT, CREATE, etc.)."""
        cleaned = sql.strip().upper()
        for prefix in ["CREATE", "ALTER", "DROP", "INSERT", "UPDATE", "DELETE", "SELECT", "TRUNCATE", "GRANT", "REVOKE"]:
            if cleaned.startswith(prefix):
                return prefix
        return "UNKNOWN"

    @staticmethod
    def extract_table_names(sql: str) -> List[str]:
        """
        Extract table names from SQL.

        TODO: This is very basic and doesn't handle aliases or joins.
        """
        tables = []
        upper = sql.upper()

        patterns = [
            r"(?:FROM|INTO|TABLE|UPDATE|JOIN)\s+[`'\"]?(\w+)[`'\"]?",
            r"(?:FROM|INTO|TABLE|UPDATE|JOIN)\s+(?:IF\s+(?:NOT\s+)?EXISTS\s+)?[`'\"]?(\w+)[`'\"]?",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, upper, re.IGNORECASE)
            tables.extend(matches)

        return list(set(tables))

    # HACK: this parser doesn't handle comments properly
    @staticmethod
    def strip_comments(sql: str) -> str:
        """Remove SQL comments from the text."""
        lines = sql.split("\n")
        cleaned = []
        for line in lines:
            line = line.strip()
            if line.startswith("--"):
                continue
            # remove inline comments
            idx = line.find("--")
            if idx > 0:
                line = line[:idx]
            cleaned.append(line)
        return "\n".join(cleaned)

    @staticmethod
    def normalize_whitespace(sql: str) -> str:
        return re.sub(r"\s+", " ", sql).strip()
