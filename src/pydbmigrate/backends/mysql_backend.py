# MySQL/MariaDB backend
# 注意: 这个后端还在开发中
from datetime import datetime
from typing import Any, List, Optional

from .base import BaseBackend


class MySQLBackend(BaseBackend):
    """MySQL backend using mysql-connector-python or pymysql."""

    DRIVER_PREFERENCE = ["mysql.connector", "pymysql", "MySQLdb"]

    def __init__(self, dsn: str, **kwargs):
        super().__init__(dsn, **kwargs)
        self._driver = None

    def _import_driver(self):
        """尝试导入可用的MySQL驱动"""
        # TODO: support async drivers like aiomysql
        for mod_name in self.DRIVER_PREFERENCE:
            try:
                self._driver = __import__(mod_name)
                return self._driver
            except ImportError:
                continue
        raise RuntimeError("No MySQL driver found. Install mysql-connector-python or pymysql")

    def connect(self) -> Any:
        if self._conn is not None:
            return self._conn
        driver = self._import_driver()
        if hasattr(driver, "connect"):
            # HACK: this assumes DSN parsing for mysql
            self._conn = driver.connect(dsn=self.dsn)
        else:
            # pymysql / MySQLdb use different signatures
            raise RuntimeError(f"unsupported driver: {driver.__name__}")
        return self._conn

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
            self._conn.commit()

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()

    def table_exists(self, table_name: str) -> bool:
        cur = self.execute(
            "SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_name = %s)",
            (table_name,),
        )
        return bool(cur.fetchone()[0])

    def get_columns(self, table_name: str) -> List[dict]:
        cur = self.execute(
            "SELECT column_name, data_type, is_nullable, column_default "
            "FROM information_schema.columns WHERE table_name = %s "
            "ORDER BY ordinal_position",
            (table_name,),
        )
        cols = []
        for row in cur.fetchall():
            cols.append({
                "name": row[0],
                "type": row[1],
                "nullable": row[2] == "YES",
                "default": row[3],
            })
        return cols

    def get_engine_type(self) -> str:
        """获取MySQL存储引擎类型"""
        cur = self.execute("SELECT @@default_storage_engine")
        return cur.fetchone()[0]

    def upsert_migration(self, version: str, name: str, applied_at: "datetime") -> None:
        from datetime import datetime as _dt
        self.execute(
            "INSERT INTO _migrations (version, name, applied_at) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE name = VALUES(name), applied_at = VALUES(applied_at)",
            (version, name, applied_at),
        )

    def delete_migration(self, version: str, name: str) -> None:
        self.execute(
            "DELETE FROM _migrations WHERE version = %s AND name = %s",
            (version, name),
        )
