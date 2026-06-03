"""
Database connection pool for managing multiple database connections.

数据库连接池 - 管理多个数据库连接。
"""
import contextlib
from typing import Any, Dict, Generator, List, Optional

from ..backends.base import BaseBackend


class ConnectionPool:
    """Simple connection pool for database backends."""

    def __init__(self, backend_cls, dsn: str, pool_size: int = 5, **kwargs):
        self._backend_cls = backend_cls
        self._dsn = dsn
        self._pool_size = pool_size
        self._kwargs = kwargs
        self._pool: List[BaseBackend] = []
        self._in_use: set = set()

    def get_connection(self) -> BaseBackend:
        """Get a connection from the pool or create a new one."""
        for backend in self._pool:
            if backend not in self._in_use:
                self._in_use.add(backend)
                return backend

        if len(self._pool) < self._pool_size:
            backend = self._backend_cls(self._dsn, **self._kwargs)
            backend.connect()
            self._pool.append(backend)
            self._in_use.add(backend)
            return backend

        raise RuntimeError("Connection pool exhausted (max %d)" % self._pool_size)

    def release(self, backend: BaseBackend):
        """Return a connection to the pool."""
        self._in_use.discard(backend)

    def close_all(self):
        """Close all connections in the pool."""
        for backend in self._pool:
            try:
                backend.close()
            except Exception:
                pass
        self._pool.clear()
        self._in_use.clear()

    @contextlib.contextmanager
    def connection(self) -> Generator[BaseBackend, None, None]:
        """Context manager for connections."""
        conn = self.get_connection()
        try:
            yield conn
        finally:
            self.release(conn)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close_all()

    def __repr__(self) -> str:
        return "<ConnectionPool active=%d/%d>" % (len(self._in_use), len(self._pool))
