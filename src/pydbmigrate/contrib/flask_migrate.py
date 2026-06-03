"""
Flask-Migrate integration helpers.

提供Flask-Migrate集成支持。
"""
from typing import Any, Dict, List, Optional


class FlaskMigrateCompat:
    """Compatibility layer for Flask-Migrate / Alembic in Flask apps."""

    def __init__(self, app=None, db=None):
        self._app = app
        self._db = db

    def init_app(self, app, db):
        self._app = app
        self._db = db

    def get_flask_models(self) -> List[Any]:
        """Get SQLAlchemy models from Flask app."""
        if self._db is None:
            raise RuntimeError("Flask-SQLAlchemy db not initialized")
        return self._db.Model.__subclasses__()

    def create_all(self):
        """Create all tables (Flask-Migrate style)."""
        if self._db:
            self._db.create_all()

    def drop_all(self):
        if self._db:
            self._db.drop_all()

    # NOTE: this is a simplified version of Flask-Migrate's upgrade
    def upgrade(self, revision: str = "head"):
        try:
            from flask_migrate import upgrade as fm_upgrade
            fm_upgrade(revision=revision)
        except ImportError:
            raise RuntimeError("flask-migrate is required")

    def downgrade(self, revision: str = "base"):
        try:
            from flask_migrate import downgrade as fm_downgrade
            fm_downgrade(revision=revision)
        except ImportError:
            raise RuntimeError("flask-migrate is required")
