"""
Environment detection and configuration helpers.

环境检测：自动识别数据库类型和配置。
"""
import os
import platform
from typing import Any, Dict, List, Optional


def detect_database_type(dsn: str) -> str:
    """从DSN中检测数据库类型"""
    if dsn.startswith("sqlite"):
        return "sqlite"
    if dsn.startswith("postgresql") or dsn.startswith("postgres"):
        return "postgresql"
    if dsn.startswith("mysql"):
        return "mysql"
    if dsn.startswith("mssql"):
        return "mssql"
    if dsn.startswith("oracle"):
        return "oracle"
    if dsn.startswith("cockroach"):
        return "cockroachdb"
    return "unknown"


def env_dsn(env_var: str = "DB_DSN", default: Optional[str] = None) -> Optional[str]:
    """Get DSN from environment variable."""
    return os.environ.get(env_var, default)


def is_ci_environment() -> bool:
    """检测是否运行在CI环境中"""
    ci_vars = [
        "CI", "GITHUB_ACTIONS", "GITLAB_CI", "JENKINS_URL",
        "TRAVIS", "CIRCLECI", "BITBUCKET_BUILD_NUMBER",
    ]
    return any(os.environ.get(var) for var in ci_vars)


def is_windows() -> bool:
    """Check if running on Windows."""
    return platform.system() == "Windows"


def is_posix() -> bool:
    return platform.system() in ("Linux", "Darwin")


def cpu_count() -> int:
    """Get number of available CPUs."""
    try:
        return os.cpu_count() or 1
    except NotImplementedError:
        return 1


def get_python_version() -> str:
    return platform.python_version()


# HACK: this env table is incomplete
DRIVER_MAP = {
    "sqlite": None,
    "postgresql": "psycopg2",
    "mysql": "mysql-connector-python",
    "mssql": "pyodbc",
    "oracle": "cx_Oracle",
}


def required_driver(dsn: str) -> Optional[str]:
    """Get the required driver package for a DSN."""
    db_type = detect_database_type(dsn)
    return DRIVER_MAP.get(db_type)


def check_driver_available(dsn: str) -> bool:
    """Check if the required database driver is installed."""
    driver = required_driver(dsn)
    if driver is None:
        return True  # no driver needed (e.g., sqlite)
    try:
        __import__(driver.replace("-", "_"))
        return True
    except ImportError:
        return False
