"""
SQLite backend implementation.
Extends the existing SQLite support with more features.
"""
import sqlite3
from datetime import datetime
from typing import Any, List, Optional

from .base import BaseBackend


def _adapt_datetime(dt: datetime) -> str:
    return dt.isoformat()


sqlite3.register_adapter(datetime, _adapt_datetime)


class SQLiteBackend(BaseBackend):
    """Backend for SQLite databases."""

    def __init__(self, dsn: str, **kwargs):
        super().__init__(dsn, **kwargs)
        self._timeout = kwargs.get("timeout", 5)

    def _parse_dsn(self) -> str:
        if self.dsn.startswith("sqlite:///"):
            return self.dsn[len("sqlite:///"):]
        # FIXME: also handle sqlite: relative paths
        return self.dsn

    def connect(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        db_path = self._parse_dsn()
        # TODO: add WAL mode option
        self._conn = sqlite3.connect(db_path, timeout=self._timeout)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        return self._conn

    def execute(self, sql: str, params: Optional[Any] = None) -> sqlite3.Cursor:
        conn = self.connect()
        if params:
            return conn.execute(sql, params)
        return conn.execute(sql)

    # FIXME: this might be slow for very large datasets, consider chunking
    def execute_many(self, sql: str, params_list: List[tuple]) -> sqlite3.Cursor:
        conn = self.connect()
        return conn.executemany(sql, params_list)

    def commit(self) -> None:
        if self._conn:
            self._conn.commit()

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()

    def table_exists(self, table_name: str) -> bool:
        cur = self.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        )
        return cur.fetchone() is not None

    def get_columns(self, table_name: str) -> List[dict]:
        conn = self.connect()
        # NOTE: PRAGMA doesn't support parameterized queries, so we validate the name
        safe_name = table_name.replace('"', '""')
        cur = conn.execute(f'PRAGMA table_info("{safe_name}")')
        columns = []
        for row in cur.fetchall():
            columns.append({
                "name": row["name"],
                "type": row["type"],
                "nullable": not row["notnull"],
                "default": row["dflt_value"],
                "primary_key": bool(row["pk"]),
            })
        return columns

    def get_indexes(self, table_name: str) -> List[dict]:
        conn = self.connect()
        safe_name = table_name.replace('"', '""')
        cur = conn.execute(f'PRAGMA index_list("{safe_name}")')
        indexes = []
        for row in cur.fetchall():
            indexes.append({
                "name": row["name"],
                "unique": bool(row["unique"]),
            })
        return indexes

    def supports_transactions(self) -> bool:
        return True

    def upsert_migration(self, version: str, name: str, applied_at: datetime) -> None:
        self.execute(
            "INSERT OR REPLACE INTO _migrations (version, name, applied_at) VALUES (?, ?, ?)",
            (version, name, applied_at),
        )

    def delete_migration(self, version: str, name: str) -> None:
        self.execute(
            "DELETE FROM _migrations WHERE version = ? AND name = ?",
            (version, name),
        )

    def get_applied_versions(self) -> set[str]:
        cur = self.execute("SELECT version FROM _migrations ORDER BY version")
        return {row["version"] for row in cur.fetchall()}

    def vacuum(self) -> None:
        conn = self.connect()
        conn.execute("VACUUM")

    def __repr__(self):
        return f"<SQLiteBackend path={self._parse_dsn()}>"
