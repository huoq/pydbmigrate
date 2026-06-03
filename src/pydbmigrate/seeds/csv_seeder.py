"""
CSV-based seeder - reads data from CSV files and inserts into tables.
"""
import csv
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseSeeder


class CSVSeeder(BaseSeeder):
    """Seed database tables from CSV files."""

    def __init__(self, backend, csv_dir: str = "./seeds", **kwargs):
        super().__init__(backend, **kwargs)
        self.csv_dir = Path(csv_dir)

    def seed(self, table: str, csv_file: Optional[str] = None, **kwargs) -> int:
        """从CSV文件导入数据到指定表"""
        filepath = self.csv_dir / (csv_file or "%s.csv" % table)
        if not filepath.exists():
            raise FileNotFoundError("CSV file not found: %s" % filepath)

        rows = []
        with open(str(filepath), "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 转换空字符串为None
                cleaned = {k: (v if v != "" else None) for k, v in row.items()}
                rows.append(cleaned)

        return self._insert_batch(table, rows)

    def seed_all(self, **kwargs) -> Dict[str, int]:
        """Seed all CSV files in the directory."""
        results = {}
        for f in sorted(self.csv_dir.glob("*.csv")):
            table = f.stem
            count = self.seed(table)
            results[table] = count
        return results

    def truncate(self, table: str, **kwargs) -> None:
        self._safe_truncate(table)
