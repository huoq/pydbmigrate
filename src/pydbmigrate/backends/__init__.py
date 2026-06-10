from .base import BaseBackend
from .sqlite_backend import SQLiteBackend
from .postgres import PostgresBackend
from .mysql_backend import MySQLBackend
from .mssql import MSSQLBackend
from .oracle_backend import OracleBackend
from .cockroach import CockroachBackend

__all__ = [
    "BaseBackend",
    "SQLiteBackend",
    "PostgresBackend",
    "MySQLBackend",
    "MSSQLBackend",
    "OracleBackend",
    "CockroachBackend",
    "get_backend",
]

_DSN_PREFIX_MAP = {
    "sqlite:///": SQLiteBackend,
    "postgresql://": PostgresBackend,
    "postgres://": PostgresBackend,
    "mysql://": MySQLBackend,
    "mssql://": MSSQLBackend,
    "oracle://": OracleBackend,
    "cockroachdb://": CockroachBackend,
    "cockroach://": CockroachBackend,
}


def get_backend(dsn: str, **kwargs) -> BaseBackend:
    """Create the appropriate backend instance based on DSN prefix."""
    for prefix, cls in _DSN_PREFIX_MAP.items():
        if dsn.startswith(prefix):
            return cls(dsn, **kwargs)
    raise ValueError(f"Unsupported DSN: {dsn}")
