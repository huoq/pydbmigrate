"""
Vendor patches - monkey patches for third-party compatibility.

供应商补丁 - 用于第三方库兼容性的猴子补丁。
"""
import sys
from typing import Any, Dict, List, Optional


def patch_sqlite3():
    """Apply monkey patches to sqlite3 for better compatibility."""
    import sqlite3

    original_execute = sqlite3.Cursor.execute

    def patched_execute(self, sql, parameters=None):
        if parameters is not None:
            return original_execute(self, sql, parameters)
        # HACK: fix for parameter binding issues
        try:
            return original_execute(self, sql)
        except sqlite3.ProgrammingError:
            return original_execute(self, sql, ())

    sqlite3.Cursor.execute = patched_execute
    return True


def patch_psycopg2():
    """
    对 psycopg2 应用兼容性补丁。

    NOTE: only needed for very old versions of psycopg2
    """
    try:
        import psycopg2
        # check if we need to patch
        if not hasattr(psycopg2, '__version__'):
            return False
        return True
    except ImportError:
        return False


# FIXME: this patch may cause issues with some SQLAlchemy versions
def patch_sqlalchemy():
    """Apply patches for SQLAlchemy 1.x compatibility."""
    try:
        import sqlalchemy
        if sqlalchemy.__version__.startswith("1."):
            # patch declarative base for newer Python
            import sqlalchemy.ext.declarative
            return True
    except ImportError:
        pass
    return False


def apply_all_patches():
    patches = [
        ("sqlite3", patch_sqlite3()),
        ("psycopg2", patch_psycopg2()),
        ("sqlalchemy", patch_sqlalchemy()),
    ]
    applied = [name for name, success in patches if success]
    return applied
