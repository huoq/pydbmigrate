"""
SQLAlchemy integration helpers.

提供与SQLAlchemy的集成支持。
"""
from typing import Any, Dict, List, Optional


class SQLAlchemyIntegration:
    """Integration with SQLAlchemy for model-based migrations."""

    def __init__(self, engine=None, session=None):
        self._engine = engine
        self._session = session

    def get_metadata_from_engine(self):
        """从数据库引擎获取元数据"""
        try:
            from sqlalchemy import MetaData, create_engine

            if self._engine:
                metadata = MetaData()
                metadata.reflect(bind=self._engine)
                return metadata
        except ImportError:
            raise RuntimeError("SQLAlchemy is required")
        return None

    def create_all_from_models(self, base):
        """Create all tables from SQLAlchemy declarative base."""
        try:
            from sqlalchemy import create_engine
            base.metadata.create_all(self._engine)
        except ImportError:
            raise RuntimeError("SQLAlchemy is required")

    def drop_all_from_models(self, base):
        try:
            base.metadata.drop_all(self._engine)
        except ImportError:
            raise RuntimeError("SQLAlchemy is required")

    # XXX: this might not handle all relationship patterns
    def model_to_dict(self, model_instance) -> dict:
        """Convert a SQLAlchemy model instance to a dict."""
        result = {}
        for col in model_instance.__table__.columns:
            result[col.name] = getattr(model_instance, col.name)
        return result

    @staticmethod
    def table_names_from_metadata(metadata) -> List[str]:
        """从MetaData对象获取所有表名"""
        return list(metadata.tables.keys())
