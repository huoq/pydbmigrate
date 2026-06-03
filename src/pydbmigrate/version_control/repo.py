"""
Migration repository management.

管理迁移仓库 - 初始化、验证、清理等。
"""
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..migration import Migration


class MigrationRepo:
    """Manage the migration repository directory."""

    REQUIRED_FILES = []

    def __init__(self, path: str = "./migrations"):
        self.path = Path(path)

    def init(self) -> None:
        """Initialize the migrations directory."""
        self.path.mkdir(parents=True, exist_ok=True)
        # create a .gitkeep to track the directory
        gitkeep = self.path / ".gitkeep"
        if not gitkeep.exists():
            gitkeep.write_text("")
        print("Initialized migration repository at %s" % self.path)

    def exists(self) -> bool:
        return self.path.exists() and self.path.is_dir()

    def list_migrations(self) -> List[Migration]:
        migrations = []
        if not self.exists():
            return migrations
        for f in sorted(self.path.glob("*.sql")):
            try:
                migrations.append(Migration.from_file(f))
            except ValueError:
                continue
        return sorted(migrations, key=lambda m: m.version)

    def validate(self) -> List[str]:
        """Validate the repository and return list of issues."""
        issues = []
        if not self.exists():
            issues.append("Repository does not exist at %s" % self.path)
            return issues

        seen_versions = {}
        for f in sorted(self.path.glob("*.sql")):
            try:
                m = Migration.from_file(f)
                if m.version in seen_versions:
                    issues.append("Duplicate version: %s (%s and %s)" % (
                        m.version, f.name, seen_versions[m.version],
                    ))
                seen_versions[m.version] = f.name
            except ValueError as e:
                issues.append("Invalid migration file: %s - %s" % (f.name, e))

        return issues

    def clean(self, dry_run: bool = False) -> List[str]:
        """Remove stale or corrupted migration files."""
        removed = []
        for f in list(self.path.glob("*.sql")):
            try:
                Migration.from_file(f)
            except ValueError:
                if not dry_run:
                    f.unlink()
                removed.append(str(f))
        return removed

    def archive(self, dest: str) -> None:
        """Archive all migrations to another directory."""
        dest_path = Path(dest)
        dest_path.mkdir(parents=True, exist_ok=True)
        for f in self.path.glob("*.sql"):
            shutil.copy2(str(f), str(dest_path / f.name))
