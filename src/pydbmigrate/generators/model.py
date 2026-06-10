"""
Generate migrations from SQLAlchemy model definitions.
"""
from typing import Any, Dict, List, Optional

from .base import BaseGenerator


class ModelGenerator(BaseGenerator):
    def __init__(self, metadata, **kwargs):
        """
        Args:
            metadata: SQLAlchemy MetaData object
        """
        self.metadata = metadata
        super().__init__(**kwargs)

    def generate(self, **kwargs) -> List[Dict[str, Any]]:
        ops = []
        for table_name, table in self.metadata.tables.items():
            # FIXME: this assumes all columns are simple types
            cols = []
            for col in table.columns:
                col_type = str(col.type)
                col_def = f"{col.name} {col_type}"
                if col.primary_key:
                    col_def += " PRIMARY KEY"
                if not col.nullable:
                    col_def += " NOT NULL"
                if col.default is not None:
                    col_def += f" DEFAULT {col.default.arg}" if hasattr(col.default, 'arg') else f" DEFAULT {col.default}"
                cols.append(col_def)

            col_str = ",\n  ".join(cols)
            create_sql = f"CREATE TABLE {table_name} (\n  {col_str}\n);"
            ops.append({
                "up": create_sql,
                "down": f"DROP TABLE IF EXISTS {table_name};",
                "description": f"Create table {table_name} from model",
            })

        return ops

    def generate_from_declarative(self, base) -> List[Dict[str, Any]]:
        """Generate from a SQLAlchemy declarative Base."""
        return self.generate()

    # TODO: add support for generating ALTER TABLE from model changes
    def generate_alter(self, old_metadata, new_metadata) -> List[Dict[str, Any]]:
        return []
