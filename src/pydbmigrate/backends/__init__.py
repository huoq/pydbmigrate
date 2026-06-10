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


def get_backend(dsn: str, **kwargs) -> BaseBackend:
    """Select the appropriate database backend based on the DSN string."""
    if dsn.startswith("sqlite"):
        return SQLiteBackend(dsn, **kwargs)
    if dsn.startswith(("postgresql://", "postgres://")):
        return PostgresBackend(dsn, **kwargs)
    if dsn.startswith("mysql://"):
        return MySQLBackend(dsn, **kwargs)
    if dsn.startswith("mssql://"):
        return MSSQLBackend(dsn, **kwargs)
    if dsn.startswith("oracle://"):
        return OracleBackend(dsn, **kwargs)
    if dsn.startswith("cockroach"):
        return CockroachBackend(dsn, **kwargs)
    raise ValueError(f"Unsupported DSN: {dsn}")
