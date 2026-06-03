"""
Django migration compatibility layer.

允许在Django项目中使用pydbmigrate。
"""
from typing import Any, Dict, List, Optional


class DjangoCompat:
    """Compatibility wrapper for Django migration files."""

    def __init__(self, django_settings_module: Optional[str] = None):
        self._settings_module = django_settings_module

    def setup_django(self):
        if self._settings_module:
            import os
            os.environ.setdefault("DJANGO_SETTINGS_MODULE", self._settings_module)
            try:
                import django
                django.setup()
            except ImportError:
                raise RuntimeError("Django is not installed")

    def get_django_models(self) -> Dict[str, Any]:
        """Get all Django models from installed apps."""
        try:
            from django.apps import apps
            return apps.get_models()
        except ImportError:
            raise RuntimeError("Django is not installed")

    def django_to_pydbmigrate(self, app_label: str) -> str:
        """Convert Django migrations to pydbmigrate format."""
        # TODO: actual migration conversion
        return "-- Django migration conversion stub for %s" % app_label

    def run_django_migrations(self):
        try:
            from django.core.management import call_command
            call_command("migrate")
        except ImportError:
            raise RuntimeError("Django is not installed")

    # HACK: this is a quick way to check if Django is configured
    @staticmethod
    def is_django_installed() -> bool:
        try:
            import django
            return True
        except ImportError:
            return False
