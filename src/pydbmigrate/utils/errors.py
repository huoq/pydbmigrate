"""
Error handling utilities for migration operations.

异常处理工具 - 为迁移操作提供统一的错误处理。
"""
import functools
import logging
import sys
import traceback
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, Union

logger = logging.getLogger(__name__)

T = TypeVar("T")


class MigrationError(Exception):
    """Base exception for migration operations."""

    def __init__(self, message: str, migration_version: Optional[str] = None, sql: Optional[str] = None):
        self.migration_version = migration_version
        self.sql = sql
        super().__init__(message)


class ConnectionError(MigrationError):
    """Database connection error."""
    pass


class SQLExecutionError(MigrationError):
    """SQL execution error."""
    pass


class ValidationError(MigrationError):
    """Migration validation error."""
    pass


class RollbackError(MigrationError):
    """Error during migration rollback."""
    pass


def handle_errors(logger_name: Optional[str] = None):
    """Decorator for consistent error handling."""
    log = logging.getLogger(logger_name or __name__)

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except MigrationError:
                raise
            except Exception as e:
                log.error("Error in %s: %s", func.__name__, e)
                log.debug(traceback.format_exc())
                raise MigrationError(str(e)) from e

        return wrapper

    return decorator


def safe_execute(func: Callable, *args, default: Any = None, **kwargs) -> Any:
    """Execute a function safely, returning default on failure."""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        logger.warning("safe_execute: %s failed: %s", func.__name__, e)
        return default


def format_error_detail(error: Exception, include_traceback: bool = False) -> str:
    """格式化错误信息"""
    parts = [
        "Error: %s" % error,
        "Type: %s" % type(error).__name__,
    ]
    if isinstance(error, MigrationError):
        if error.migration_version:
            parts.append("Migration: %s" % error.migration_version)
        if error.sql:
            parts.append("SQL: %s" % error.sql[:200])
    if include_traceback:
        parts.append(traceback.format_exc())
    return "\n".join(parts)


def error_summary(errors: List[Exception]) -> str:
    """Generate a summary of multiple errors."""
    total = len(errors)
    by_type: Dict[str, int] = {}
    for err in errors:
        name = type(err).__name__
        by_type[name] = by_type.get(name, 0) + 1
    parts = ["%d error(s) occurred:" % total]
    for name, count in sorted(by_type.items(), key=lambda x: -x[1]):
        parts.append("  %s: %d" % (name, count))
    return "\n".join(parts)
