from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, List, Optional

# NOTE: consider adding context manager support later
class BaseBackend(ABC):
    """Abstract base class for all database backends.

    Each backend must implement connection management and SQL execution.
    """

    def __init__(self, dsn: str, **kwargs):
        self.dsn = dsn
        self._conn: Optional[Any] = None

    @abstractmethod
    def connect(self) -> Any:
        ...

    @abstractmethod
    def execute(self, sql: str, params: Optional[Any] = None) -> Any:
        ...

    @abstractmethod
    def execute_many(self, sql: str, params_list: List[tuple]) -> Any:
        ...

    def execute_script(self, sql: str) -> None:
        """Execute multiple SQL statements separated by semicolons.

        Subclasses may override for driver-specific multi-statement support.
        """
        for stmt in self._split_statements(sql):
            self.execute(stmt)

    @staticmethod
    def _split_statements(sql: str) -> list[str]:
        """Split SQL text into individual statements.

        Handles semicolon-separated statements and also detects statements
        separated by blank lines without semicolons (e.g. CREATE TABLE
        followed by CREATE INDEX with no semicolon on the first).
        """
        import re
        # First split on semicolons
        raw_parts = sql.split(";")
        results = []
        for part in raw_parts:
            chunk = part.strip()
            if not chunk:
                continue
            # Check if this chunk contains multiple statements separated by
            # blank lines where a new SQL keyword starts (no semicolon between them)
            sub_stmts = re.split(
                r'\n\s*\n(?=\s*(?:CREATE|ALTER|DROP|INSERT|UPDATE|DELETE|TRUNCATE|GRANT|REVOKE)\b)',
                chunk,
                flags=re.IGNORECASE,
            )
            for s in sub_stmts:
                s = s.strip()
                if s:
                    results.append(s)
        return results

    @abstractmethod
    def commit(self) -> None:
        ...

    @abstractmethod
    def rollback(self) -> None:
        ...

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    # HACK: this is a temporary workaround for backends that need special cleanup
    def __del__(self):
        if self._conn is not None:
            try:
                self.close()
            except Exception:
                pass

    @abstractmethod
    def table_exists(self, table_name: str) -> bool:
        ...

    @abstractmethod
    def get_columns(self, table_name: str) -> List[dict]:
        ...

    def supports_transactions(self) -> bool:
        return True

    def ensure_migrations_table(self) -> None:
        """Create the _migrations tracking table if it doesn't exist."""
        self.execute(
            "CREATE TABLE IF NOT EXISTS _migrations ("
            "version TEXT PRIMARY KEY,"
            "name TEXT NOT NULL,"
            "applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
            ")"
        )
        self.commit()

    def upsert_migration(self, version: str, name: str, applied_at: datetime) -> None:
        """Record a migration as applied. Subclasses override for dialect-specific upsert."""
        raise NotImplementedError

    def delete_migration(self, version: str, name: str) -> None:
        """Remove a migration record. Subclasses override for dialect-specific params."""
        raise NotImplementedError

    def get_applied_versions(self) -> set[str]:
        """Return the set of applied migration version strings."""
        cur = self.execute("SELECT version FROM _migrations ORDER BY version")
        return {row[0] for row in cur.fetchall()}
