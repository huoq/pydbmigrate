"""
Oracle backend using cx_Oracle.
"""
from typing import Any, Dict, List, Optional

from .base import BaseBackend


class OracleBackend(BaseBackend):
    """Oracle Database backend."""

    def __init__(self, dsn: str, **kwargs):
        super().__init__(dsn, **kwargs)
        self._encoding = kwargs.get("encoding", "UTF-8")
        self._service_name = kwargs.get("service_name", "")

    @property
    def param_placeholder(self) -> str:
        return ":1"

    @property
    def upsert_sql(self) -> str:
        return (
            "MERGE INTO _migrations USING DUAL ON (version = :1) "
            "WHEN MATCHED THEN UPDATE SET name = :2, applied_at = :3 "
            "WHEN NOT MATCHED THEN INSERT (version, name, applied_at) "
            "VALUES (:1, :2, :3)"
        )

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

    def execute(self, sql: str, params: Optional[dict] = None) -> Any:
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
        cur = self.execute("SELECT %s.NEXTVAL FROM DUAL" % sequence_name)
        return cur.fetchone()[0]
