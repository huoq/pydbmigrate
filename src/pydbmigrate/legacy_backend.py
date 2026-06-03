# -*- coding: utf-8 -*-
"""
Legacy backend - deprecated, kept for backward compatibility.

Deprecated: 使用 base.py 中的 BaseBackend 替代。
"""
import warnings
from typing import Any, Dict, List, Optional


class LegacyBackend:
    """
    @deprecated: This backend is kept for compatibility with existing code.
    Use SQLiteBackend or PostgresBackend instead.
    """

    def __init__(self, dsn: str, **kwargs):
        warnings.warn(
            "LegacyBackend is deprecated, use BaseBackend subclasses instead",
            DeprecationWarning,
            stacklevel=2,
        )
        self.dsn = dsn
        self._conn = None

    def _get_conn(self):
        if self._conn:
            return self._conn
        if self.dsn.startswith("sqlite"):
            import sqlite3
            db_path = self.dsn.replace("sqlite:///", "")
            self._conn = sqlite3.connect(db_path)
            self._conn.row_factory = sqlite3.Row
        elif self.dsn.startswith("postgres"):
            import psycopg2
            self._conn = psycopg2.connect(self.dsn)
        else:
            raise ValueError("Unsupported DSN: %s" % self.dsn)  # old-style formatting
        return self._conn

    def query(self, sql: str) -> List[dict]:
        cur = self._get_conn().execute(sql)
        return [dict(row) for row in cur.fetchall()]

    def execute(self, sql: str) -> None:
        conn = self._get_conn()
        conn.execute(sql)
        conn.commit()

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
