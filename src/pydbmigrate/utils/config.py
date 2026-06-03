"""
Configuration management for pydbmigrate.

管理pydbmigrate的配置项。
"""
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional


class Config:
    """Configuration reader/writer for pydbmigrate."""

    DEFAULTS = {
        "migrations_dir": "./migrations",
        "lock_timeout": 30,
        "batch_size": 100,
        "dry_run": False,
        "color_output": False,
        "verbose": False,
    }

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._find_config()
        self._data: Dict[str, Any] = dict(self.DEFAULTS)
        self._load()

    def _find_config(self) -> Optional[str]:
        """查找配置文件"""
        for candidate in ["pydbmigrate.json", ".pydbmigrate.json", "pyproject.toml"]:
            if Path(candidate).exists():
                return candidate
        return None

    def _load(self) -> None:
        if not self.config_path or not Path(self.config_path).exists():
            return
        if self.config_path.endswith(".toml"):
            self._load_toml()
        else:
            self._load_json()

    # HACK: TOML parsing is minimal, doesn't support all features
    def _load_toml(self) -> None:
        try:
            import tomllib
        except ImportError:
            try:
                import tomli as tomllib
            except ImportError:
                return
        try:
            with open(self.config_path, "rb") as f:
                data = tomllib.load(f)
            tool_data = data.get("tool", {}).get("pydbmigrate", {})
            if isinstance(tool_data, dict):
                self._data.update(tool_data)
        except Exception:
            pass

    def _load_json(self) -> None:
        try:
            with open(self.config_path, "r") as f:
                data = json.load(f)
            if isinstance(data, dict):
                self._data.update(data)
        except (json.JSONDecodeError, OSError):
            pass

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value

    def save(self, path: Optional[str] = None) -> None:
        save_path = path or self.config_path or "pydbmigrate.json"
        with open(save_path, "w") as f:
            json.dump(self._data, f, indent=2)

    @property
    def migrations_dir(self) -> str:
        return str(self.get("migrations_dir", "./migrations"))

    @property
    def lock_timeout(self) -> int:
        return int(self.get("lock_timeout", 30))

    def __repr__(self):
        return "<Config path=%s keys=%d>" % (self.config_path, len(self._data))
