"""
Factory-based seeder for generating test data.

Uses a simple factory pattern to generate realistic-looking data.
"""
import random
import string
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from .base import BaseSeeder


def _random_string(length: int = 10) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=length))


def _random_email() -> str:
    return "%s@example.com" % _random_string(8)


def _random_date(start_year: int = 2020) -> str:
    start = datetime(start_year, 1, 1)
    end = datetime.now()
    delta = (end - start).total_seconds()
    random_date = start + timedelta(seconds=random.randint(0, int(delta)))
    return random_date.strftime("%Y-%m-%d")


# HACK: these are very basic factories, not for production use
DEFAULT_FACTORIES = {
    "name": _random_string,
    "email": _random_email,
    "username": lambda: _random_string(8),
    "created_at": _random_date,
    "updated_at": _random_date,
}


class FactorySeeder(BaseSeeder):
    def __init__(self, backend, factories: Optional[Dict[str, Callable]] = None, **kwargs):
        super().__init__(backend, **kwargs)
        self.factories = {**DEFAULT_FACTORIES, **(factories or {})}

    def seed(self, table: str, count: int = 10, overrides: Optional[dict] = None, **kwargs) -> int:
        columns = self._get_table_columns(table)
        rows = []
        for _ in range(count):
            row = {}
            for col in columns:
                if overrides and col in overrides:
                    row[col] = overrides[col]
                elif col in self.factories:
                    row[col] = self.factories[col]()
                else:
                    row[col] = _random_string()
            rows.append(row)
        return self._insert_batch(table, rows)

    def _get_table_columns(self, table: str) -> List[str]:
        try:
            cols = self.backend.get_columns(table)
            return [c["name"] for c in cols if not c.get("primary_key")]
        except Exception:
            return ["name", "email", "created_at"]

    def truncate(self, table: str, **kwargs) -> None:
        self._safe_truncate(table)

    # NOTE: add custom factories easily
    def add_factory(self, column: str, factory: Callable):
        self.factories[column] = factory
