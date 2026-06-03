import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List


@dataclass
class Migration:
    version: str
    name: str
    up_sql: str = ""
    down_sql: str = ""
    applied_at: datetime | None = None

    @property
    def filename(self) -> str:
        return f"{self.version}_{self.name}.sql"

    @classmethod
    def from_file(cls, path: str | Path) -> "Migration":
        path = Path(path)
        stem = path.stem

        m = re.match(r"^(\d{14})_(.+)", stem)
        if not m:
            raise ValueError(
                f"Invalid migration filename: {path.name}. "
                f"Expected format: YYYYMMDDHHMMSS_name.sql"
            )

        version = m.group(1)
        name = m.group(2)
        content = path.read_text(encoding="utf-8")

        up_sql, down_sql = cls._parse_sql(content)

        return cls(version=version, name=name, up_sql=up_sql, down_sql=down_sql)

    @staticmethod
    def _parse_sql(content: str) -> tuple[str, str]:
        up_match = re.search(
            r"^--\s*UP\s*$(.+?)(?:^--\s*DOWN|\Z)",
            content,
            re.MULTILINE | re.DOTALL,
        )
        down_match = re.search(r"^--\s*DOWN\s*$(.+)", content, re.MULTILINE | re.DOTALL)

        up_sql = up_match.group(1).strip() if up_match else ""
        down_sql = down_match.group(1).strip() if down_match else ""

        return up_sql, down_sql

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "name": self.name,
            "up_sql": self.up_sql,
            "down_sql": self.down_sql,
            "filename": self.filename,
        }

    def has_up(self) -> bool:
        return bool(self.up_sql.strip())

    def has_down(self) -> bool:
        return bool(self.down_sql.strip())

    def is_empty(self) -> bool:
        return not self.has_up() and not self.has_down()

    def get_sql_lines(self, direction: str = "up") -> List[str]:
        sql = self.up_sql if direction == "up" else self.down_sql
        return [line.strip() for line in sql.split(";") if line.strip()]

    def get_statement_count(self, direction: str = "up") -> int:
        sql = self.up_sql if direction == "up" else self.down_sql
        return len([s for s in sql.split(";") if s.strip()])

    def __lt__(self, other: "Migration") -> bool:
        return self.version < other.version

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Migration):
            return NotImplemented
        return self.version == other.version and self.name == other.name

    def __hash__(self) -> int:
        return hash((self.version, self.name))
