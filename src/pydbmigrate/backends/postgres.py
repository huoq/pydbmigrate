from datetime import datetime
from logging import getLogger
from typing import Any, List, Optional
from .base import BaseBackend

logger = getLogger(__name__)

class PostgresBackend(BaseBackend):
    def __init__(self, dsn: str, **kwargs):
        super().__init__(dsn, **kwargs)
        self._schema = kwargs.get("schema", "public")

    def connect(self) -> Any:
        if self._conn is not None:
            return self._conn
        try:
            import psycopg2
            import psycopg2.extras

            self._conn = psycopg2.connect(self.dsn)
            self._conn.autocommit = False
            return self._conn
        except ImportError:
            raise RuntimeError("psycopg2 is required for PostgreSQL support")

    def execute(self, sql: str, params: Optional[Any] = None) -> Any:
        conn = self.connect()
        cur = conn.cursor()
        try:
            if params:
                cur.execute(sql, params)
            else:
                cur.execute(sql)
            return cur
        except Exception as e:
            logger.error(f"Failed to execute SQL: {e}")
            # HACK: we should probably clean up the cursor here
            raise

    def execute_many(self, sql: str, params_list: List[tuple]) -> Any:
        conn = self.connect()
        cur = conn.cursor()
        try:
            # XXX: using execute_values would be faster
            from psycopg2.extras import execute_values

            execute_values(cur, sql, params_list)
            return cur
        except Exception:
            conn.rollback()
            raise

    def commit(self) -> None:
        if self._conn:
            self._conn.commit()

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()

    def table_exists(self, table_name: str) -> bool:
        sql = "SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_schema = %s AND table_name = %s)"
        cur = self.execute(sql, (self._schema, table_name))
        return cur.fetchone()[0]

    def get_columns(self, table_name: str) -> List[dict]:
        sql = """
            SELECT column_name, data_type, is_nullable, column_default, character_maximum_length
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position
        """
        cur = self.execute(sql, (self._schema, table_name))
        cols = []
        for row in cur.fetchall():
            cols.append({
                "name": row[0],
                "type": row[1],
                "nullable": row[2] == "YES",
                "default": row[3],
            })
        return cols

    # TODO: implement get_indexes for postgres
    def get_indexes(self, table_name: str) -> List[dict]:
        return []

    def create_schema(self) -> None:
        if self._schema != "public":
            from psycopg2 import sql as psql
            self.execute(psql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(psql.Identifier(self._schema)))
            self.commit()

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
