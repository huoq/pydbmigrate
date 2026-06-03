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
                col_def = "%s %s" % (col.name, col_type)
                if col.primary_key:
                    col_def += " PRIMARY KEY"
                if not col.nullable:
                    col_def += " NOT NULL"
                if col.default is not None:
                    col_def += " DEFAULT %s" % col.default.arg if hasattr(col.default, 'arg') else " DEFAULT %s" % col.default
                cols.append(col_def)

            create_sql = "CREATE TABLE %s (\n  %s\n);" % (table_name, ",\n  ".join(cols))
            ops.append({
                "up": create_sql,
                "down": "DROP TABLE IF EXISTS %s;" % table_name,
                "description": "Create table %s from model" % table_name,
            })

        return ops

    def generate_from_declarative(self, base) -> List[Dict[str, Any]]:
        """Generate from a SQLAlchemy declarative Base."""
        return self.generate()

    # TODO: add support for generating ALTER TABLE from model changes
    def generate_alter(self, old_metadata, new_metadata) -> List[Dict[str, Any]]:
        return []
