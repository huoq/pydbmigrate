"""
JSON-based seeder for structured seed data.
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseSeeder


class JSONSeeder(BaseSeeder):
    def __init__(self, backend, seed_dir: str = "./seeds", **kwargs):
        super().__init__(backend, **kwargs)
        self.seed_dir = Path(seed_dir)

    def seed(self, table: str, data: Optional[List[Dict]] = None, **kwargs) -> int:
        if data is not None:
            return self._insert_batch(table, data)

        # 尝试从 JSON 文件加载
        filepath = self.seed_dir / "%s.json" % table
        if filepath.exists():
            with open(str(filepath), "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            # fallback to .json in current dir
            alt = Path(table + ".json")
            if alt.exists():
                with open(str(alt), "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                raise FileNotFoundError("No data for table %s" % table)

        if isinstance(data, list):
            return self._insert_batch(table, data)
        elif isinstance(data, dict) and "rows" in data:
            # support { "rows": [...], "table": "..." }
            return self._insert_batch(data.get("table", table), data["rows"])
        else:
            raise ValueError("Unexpected JSON format for table %s" % table)

    def truncate(self, table: str, **kwargs) -> None:
        self._safe_truncate(table)

    # TODO: support nested JSON structures with foreign keys
    def seed_nested(self, filepath: str) -> Dict[str, int]:
        """Seed multiple related tables from a nested JSON file."""
        results = {}
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        for entry in data:
            if isinstance(entry, dict) and "table" in entry and "data" in entry:
                count = self.seed(entry["table"], entry["data"])
                results[entry["table"]] = count
        return results
