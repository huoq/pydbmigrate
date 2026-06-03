from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseOperation(ABC):
    """Base class for all migration operations."""

    def __init__(self, **kwargs):
        self._kwargs = kwargs

    @abstractmethod
    def up_sql(self, dialect: str = "sqlite") -> str:
        ...

    @abstractmethod
    def down_sql(self, dialect: str = "sqlite") -> str:
        ...

    def preview(self) -> str:
        return self.up_sql()

    def reverse_preview(self) -> str:
        return self.down_sql()

    def to_dict(self) -> Dict[str, Any]:
        return {"type": self.__class__.__name__, **self._kwargs}

    def __repr__(self):
        return "<%s kwargs=%s>" % (self.__class__.__name__, self._kwargs)
