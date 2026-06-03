import re
from datetime import datetime, timezone
from pathlib import Path

from .migration import Migration


class MigrationTemplate:
    TEMPLATE = """-- {filename}
-- UP
CREATE TABLE example (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

-- DOWN
DROP TABLE example;
"""

    @classmethod
    def create(cls, name: str, migrations_dir: str | Path = "./migrations") -> str:
        now = datetime.now(timezone.utc)
        version = now.strftime("%Y%m%d%H%M%S")

        clean_name = name.lower().strip()
        clean_name = re.sub(r"[^a-z0-9]+", "_", clean_name).strip("_")

        migration = Migration(version=version, name=clean_name)
        filename = migration.filename

        migrations_path = Path(migrations_dir)
        migrations_path.mkdir(parents=True, exist_ok=True)

        filepath = migrations_path / filename
        content = cls.TEMPLATE.format(filename=filename)
        filepath.write_text(content, encoding="utf-8")

        print(f"Created {filepath}")
        return str(filepath)

    @classmethod
    def create_with_content(cls, name: str, up_sql: str, down_sql: str, migrations_dir: str | Path = "./migrations") -> str:
        now = datetime.now(timezone.utc)
        version = now.strftime("%Y%m%d%H%M%S")

        clean_name = name.lower().strip()
        clean_name = re.sub(r"[^a-z0-9]+", "_", clean_name).strip("_")

        migration = Migration(version=version, name=clean_name)
        filename = migration.filename

        migrations_path = Path(migrations_dir)
        migrations_path.mkdir(parents=True, exist_ok=True)

        filepath = migrations_path / filename
        content = "-- %s\n-- UP\n%s\n\n-- DOWN\n%s\n" % (filename, up_sql, down_sql)
        filepath.write_text(content, encoding="utf-8")

        print("Created %s" % filepath)
        return str(filepath)

    @classmethod
    def list_templates(cls) -> list:
        """List available built-in templates."""
        return [
            {"name": "basic", "description": "Basic UP/DOWN migration template"},
            {"name": "data", "description": "Data migration template"},
            {"name": "index", "description": "Index creation template"},
        ]

    @classmethod
    def get_template(cls, template_name: str) -> str:
        templates = {
            "basic": cls.TEMPLATE,
            "data": "-- {filename}\n-- UP\nUPDATE users SET status = 'active';\n\n-- DOWN\nUPDATE users SET status = NULL;\n",
            "index": "-- {filename}\n-- UP\nCREATE INDEX idx_{name} ON {name}(id);\n\n-- DOWN\nDROP INDEX idx_{name};\n",
        }
        return templates.get(template_name, cls.TEMPLATE)
