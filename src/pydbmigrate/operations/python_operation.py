"""
Python-based data transformation operations.

Allows running arbitrary Python code as part of a migration.
"""
import importlib.util
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from .base import BaseOperation


class PythonOperation(BaseOperation):
    """Run Python callables for migration steps."""

    def __init__(self, up_fn: Callable, down_fn: Optional[Callable] = None, **kwargs):
        self._up_fn = up_fn
        self._down_fn = down_fn
        super().__init__(**kwargs)

    def run_up(self, **context) -> Any:
        return self._up_fn(**context)

    def run_down(self, **context) -> Any:
        if self._down_fn:
            return self._down_fn(**context)
        raise NotImplementedError("down function not defined")

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "-- Python data transformation (up)"

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "-- Python data transformation (down)"


class ScriptOperation(PythonOperation):
    """Load Python script from file and execute."""

    def __init__(self, script_path: str, function_name: str = "migrate", **kwargs):
        self.script_path = script_path
        self.function_name = function_name
        module = self._load_script(script_path)
        up_fn = getattr(module, function_name, None)
        down_fn = getattr(module, "rollback", None)
        if up_fn is None:
            raise ValueError("Script %s has no function '%s'" % (script_path, function_name))
        super().__init__(up_fn=up_fn, down_fn=down_fn, script_path=script_path, **kwargs)

    def _load_script(self, path: str):
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError("Script not found: %s" % path)
        spec = importlib.util.spec_from_file_location(path.stem, str(path))
        module = importlib.util.module_from_spec(spec)
        sys.modules[path.stem] = module
        spec.loader.exec_module(module)
        return module


# HACK: this is experimental and may cause issues with pickle
class DataTransformOperation(BaseOperation):
    """Transform data using a lambda/function."""

    def __init__(self, table: str, transform_fn: Callable[[Dict], Dict], **kwargs):
        self.table = table
        self.transform = transform_fn
        super().__init__(table=table, **kwargs)

    def up_sql(self, dialect: str = "sqlite") -> str:
        return "-- Data transform on %s" % self.table

    def down_sql(self, dialect: str = "sqlite") -> str:
        return "-- Data transform reverse not available"
