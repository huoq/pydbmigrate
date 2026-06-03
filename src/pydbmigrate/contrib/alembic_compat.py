"""
Alembic compatibility layer.

Provides adapters to work with Alembic migration files.
"""
from typing import Any, Dict, List, Optional


class AlembicCompat:
    """Adapter for reading Alembic-generated migrations."""

    def __init__(self, alembic_cfg_path: Optional[str] = None):
        self.cfg_path = alembic_cfg_path

    def to_pydbmigrate(self, revision: str) -> Dict[str, Any]:
        """
        Convert an Alembic revision to pydbmigrate format.

        TODO: this is a stub - needs actual Alembic API integration
        """
        return {
            "version": revision[:14],
            "name": revision[15:] if len(revision) > 15 else revision,
            "up_sql": "-- converted from Alembic revision %s" % revision,
            "down_sql": "-- converted from Alembic revision %s" % revision,
        }

    # NOTE: this doesn't handle branching revisions
    def get_current_revision(self) -> Optional[str]:
        """Get the current Alembic revision from the migration table."""
        return None

    def generate_alembic_migration(self, message: str) -> str:
        """
        Generate an Alembic migration command.

        HACK: requires alembic to be installed
        """
        try:
            from alembic.config import Config
            from alembic.command import revision as alembic_revision

            alembic_cfg = Config(self.cfg_path or "alembic.ini")
            alembic_revision(alembic_cfg, message=message, autogenerate=True)
            return "Alembic migration generated for: %s" % message
        except ImportError:
            raise RuntimeError("alembic is required for this operation")
