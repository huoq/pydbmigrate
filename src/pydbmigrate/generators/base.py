from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseGenerator(ABC):
    """Base class for migration generators."""

    def __init__(self, **kwargs):
        self._metadata = kwargs

    @abstractmethod
    def generate(self, **kwargs) -> List[Dict[str, Any]]:
        """
        Returns a list of migration operation dicts.
        Each dict: {"up": str, "down": str, "description": str}
        """
        ...

    def preview(self) -> str:
        ops = self.generate()
        lines = []
        for op in ops:
            lines.append("-- %s" % op.get("description", ""))
            lines.append(op.get("up", ""))
        return "\n".join(lines)

    def count(self) -> int:
        return len(self.generate())


class EmptyGenerator(BaseGenerator):
    """Generator that produces nothing."""

    def generate(self, **kwargs):
        return []
