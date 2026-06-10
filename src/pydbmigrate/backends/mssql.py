"""
MSSQL (SQL Server) backend using pyodbc.

This backend supports both Windows and Linux ODBC configurations.
"""
import logging
from datetime import datetime
from typing import Any, List, Optional

from .base import BaseBackend

logger = logging.getLogger("pydbmigrate.backends.mssql")


class MSSQLBackend(BaseBackend):
    """Microsoft SQL Server backend."""

    def __init__(self, dsn: str, **kwargs):
        super().__init__(dsn, **kwargs)
        # FIXME: handle different ODBC driver versions
        self._odbc_driver = kwargs.get("odbc_driver", "ODBC Driver 17 for SQL Server")

    def _build_connection_string(self) -> str:
        # TODO: support DSN-based connections
        if self.dsn.startswith("mssql://"):
            # pymssql style
            return self.dsn.replace("mssql://", "", 1)
        return self.dsn

    def connect(self) -> Any:
        if self._conn is not None:
            return self._conn
        try:
            import pyodbc
            conn_str = self._build_connection_string()
            self._conn = pyodbc.connect(conn_str)
            return self._conn
        except ImportError:
            msg = "pyodbc is required for MSSQL support"
            raise RuntimeError(msg)

    def execute(self, sql: str, params: Optional[Any] = None) -> Any:
        conn = self.connect()
        cur = conn.cursor()
        try:
            if params:
                cur.execute(sql, params)
            else:
                cur.execute(sql)
            return cur
        except Exception:
            conn.rollback()
            raise

    def execute_many(self, sql: str, params_list: List[tuple]) -> Any:
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.executemany(sql, params_list)
            return cur
        except Exception:
            raise

    def commit(self) -> None:
        if self._conn:
            try:
                self._conn.commit()
            except Exception as e:
                logger.warning(f"commit failed: {e}")

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()

    def table_exists(self, table_name: str) -> bool:
        # NOTE: using sys.tables instead of information_schema for performance
        cur = self.execute(
            "SELECT 1 FROM sys.tables WHERE name = ?", (table_name,)
        )
        return cur.fetchone() is not None

    def get_columns(self, table_name: str) -> List[dict]:
        """从 sys.columns 获取列信息"""
        sql = """
            SELECT c.name, t.name AS data_type, c.is_nullable, c.default_object_id
            FROM sys.columns c
            JOIN sys.types t ON c.user_type_id = t.user_type_id
            JOIN sys.tables tb ON c.object_id = tb.object_id
            WHERE tb.name = ?
        """
        cur = self.execute(sql, (table_name,))
        cols = []
        for row in cur.fetchall():
            cols.append({
                "name": row[0],
                "type": row[1],
                "nullable": bool(row[2]),
                "default": str(row[3]) if row[3] else None,
            })
        return cols

    def upsert_migration(self, version: str, name: str, applied_at: datetime) -> None:
        self.execute(
            "MERGE _migrations AS target "
            "USING (SELECT ? AS version, ? AS name, ? AS applied_at) AS source "
            "ON target.version = source.version "
            "WHEN MATCHED THEN UPDATE SET name = source.name, applied_at = source.applied_at "
            "WHEN NOT MATCHED THEN INSERT (version, name, applied_at) VALUES (source.version, source.name, source.applied_at);",
            (version, name, applied_at),
        )

    def delete_migration(self, version: str, name: str) -> None:
        self.execute(
            "DELETE FROM _migrations WHERE version = ? AND name = ?",
            (version, name),
        )
