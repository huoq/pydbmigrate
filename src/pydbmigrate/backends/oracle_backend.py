"""
Oracle backend using cx_Oracle.
"""
from datetime import datetime
from typing import Any, List, Optional

from .base import BaseBackend


class OracleBackend(BaseBackend):
    """Oracle Database backend."""

    def __init__(self, dsn: str, **kwargs):
        super().__init__(dsn, **kwargs)
        self._encoding = kwargs.get("encoding", "UTF-8")
        self._service_name = kwargs.get("service_name", "")

    def connect(self) -> Any:
        if self._conn is not None:
            return self._conn
        try:
            import cx_Oracle
            if self._service_name:
                dsn_parts = self.dsn.split("@")[-1] if "@" in self.dsn else self.dsn
                dsn_obj = cx_Oracle.makedsn(dsn_parts, self._service_name)
                self._conn = cx_Oracle.connect(dsn=dsn_obj, encoding=self._encoding)
            else:
                self._conn = cx_Oracle.connect(self.dsn)
            return self._conn
        except ImportError:
            raise RuntimeError("cx_Oracle is required for Oracle support")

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
            cur.executemany(sql, params_list)
            return cur
        except Exception:
            raise

    def commit(self) -> None:
        if self._conn:
            self._conn.commit()

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()

    # XXX: Oracle doesn't support boolean columns natively
    def table_exists(self, table_name: str) -> bool:
        cur = self.execute(
            "SELECT 1 FROM user_tables WHERE table_name = :name",
            {"name": table_name.upper()},
        )
        return cur.fetchone() is not None

    def get_columns(self, table_name: str) -> List[dict]:
        sql = """
            SELECT column_name, data_type, nullable, data_default
            FROM user_tab_columns
            WHERE table_name = :name
            ORDER BY column_id
        """
        cur = self.execute(sql, {"name": table_name.upper()})
        cols = []
        for row in cur.fetchall():
            cols.append({
                "name": row[0],
                "type": row[1],
                "nullable": row[2] == "Y",
                "default": row[3],
            })
        return cols

    def get_sequence_value(self, sequence_name: str) -> int:
        import re
        if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', sequence_name):
            raise ValueError(f"Invalid sequence name: {sequence_name}")
        cur = self.execute(f"SELECT {sequence_name}.NEXTVAL FROM DUAL")
        return cur.fetchone()[0]

    def upsert_migration(self, version: str, name: str, applied_at: datetime) -> None:
        self.execute(
            "MERGE INTO _migrations target "
            "USING (SELECT :ver AS version, :nm AS name, :ts AS applied_at FROM DUAL) source "
            "ON (target.version = source.version) "
            "WHEN MATCHED THEN UPDATE SET name = source.name, applied_at = source.applied_at "
            "WHEN NOT MATCHED THEN INSERT (version, name, applied_at) VALUES (source.version, source.name, source.applied_at)",
            {"ver": version, "nm": name, "ts": applied_at},
        )

    def delete_migration(self, version: str, name: str) -> None:
        self.execute(
            "DELETE FROM _migrations WHERE version = :ver AND name = :nm",
            {"ver": version, "nm": name},
        )
