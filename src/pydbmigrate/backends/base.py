from abc import ABC, abstractmethod
from typing import Any, List, Optional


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
    def execute(self, sql: str, params: Optional[dict] = None) -> Any:
        ...

    @abstractmethod
    def execute_many(self, sql: str, params_list: List[tuple]) -> Any:
        ...

    def begin(self) -> None:
        """Explicitly start a transaction."""
        if self._conn is not None:
            cur = self._conn.cursor()
            cur.execute("BEGIN")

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

    @property
    @abstractmethod
    def param_placeholder(self) -> str:
        """Parameter placeholder style for this backend (e.g. '?' for SQLite, '%s' for PostgreSQL)."""
        ...

    @property
    @abstractmethod
    def upsert_sql(self) -> str:
        """SQL template for inserting/updating migration tracking records."""
        ...
