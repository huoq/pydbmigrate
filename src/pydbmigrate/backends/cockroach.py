"""
CockroachDB backend.

CockroachDB is wire-compatible with PostgreSQL, but has some differences.
"""
from datetime import datetime
from typing import Any, List, Optional

from .base import BaseBackend


class CockroachBackend(BaseBackend):
    """CockroachDB backend (mostly compatible with PostgreSQL)."""

    def __init__(self, dsn: str, **kwargs):
        super().__init__(dsn, **kwargs)

    def connect(self) -> Any:
        if self._conn is not None:
            return self._conn
        try:
            import psycopg2
            self._conn = psycopg2.connect(self.dsn)
            # NOTE: CockroachDB recommends serializable isolation
            self._conn.set_session(isolation_level="SERIALIZABLE")
            return self._conn
        except ImportError:
            raise RuntimeError("psycopg2 is required for CockroachDB support")

    def execute(self, sql: str, params: Optional[Any] = None) -> Any:
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.execute(sql, params or {})
            return cur
        except Exception:
            conn.rollback()
            raise

    def execute_many(self, sql: str, params_list: List[tuple]) -> Any:
        conn = self.connect()
        cur = conn.cursor()
        try:
            for params in params_list:
                cur.execute(sql, params)
            return cur
        except Exception:
            raise

    def commit(self) -> None:
        if self._conn:
            self._conn.commit()

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()

    def table_exists(self, table_name: str) -> bool:
        cur = self.execute(
            "SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_name = %s)",
            (table_name,),
        )
        return cur.fetchone()[0]

    def get_columns(self, table_name: str) -> List[dict]:
        sql = """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = %s
            ORDER BY ordinal_position
        """
        cur = self.execute(sql, (table_name,))
        cols = []
        for row in cur.fetchall():
            cols.append({
                "name": row[0],
                "type": row[1],
                "nullable": row[2] == "YES",
                "default": row[3],
            })
        return cols

    # HACK: CockroachDB doesn't support all PostgreSQL features
    def is_retryable_error(self, err: Exception) -> bool:
        msg = str(err)
        return "restart transaction" in msg or "retry" in msg

    def upsert_migration(self, version: str, name: str, applied_at: datetime) -> None:
        self.execute(
            "INSERT INTO _migrations (version, name, applied_at) VALUES (%s, %s, %s) "
            "ON CONFLICT (version) DO UPDATE SET name = EXCLUDED.name, applied_at = EXCLUDED.applied_at",
            (version, name, applied_at),
        )

    def delete_migration(self, version: str, name: str) -> None:
        self.execute(
            "DELETE FROM _migrations WHERE version = %s AND name = %s",
            (version, name),
        )
