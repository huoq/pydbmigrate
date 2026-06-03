"""
Branch support for migrations.

支持迁移分支，允许多个开发线。
"""
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..migration import Migration


class BranchManager:
    """Manage migration branches."""

    def __init__(self, repo_path: str = "./migrations"):
        self.repo_path = Path(repo_path)
        self._branches_dir = self.repo_path / ".branches"

    def create_branch(self, name: str) -> None:
        """创建一个新分支"""
        branch_path = self._branches_dir / name
        if branch_path.exists():
            raise FileExistsError("Branch %s already exists" % name)
        branch_path.mkdir(parents=True)
        # TODO: copy current migrations to branch
        print("Created branch: %s" % name)

    def list_branches(self) -> List[str]:
        if not self._branches_dir.exists():
            return ["main"]
        return ["main"] + sorted(d.name for d in self._branches_dir.iterdir() if d.is_dir())

    def switch_branch(self, name: str) -> None:
        """切换到指定分支"""
        if name == "main":
            # TODO: restore main migrations
            return
        branch_path = self._branches_dir / name
        if not branch_path.exists():
            raise FileNotFoundError("Branch %s not found" % name)
        # HACK: this copies branch migrations to main dir
        for f in branch_path.glob("*.sql"):
            shutil.copy2(str(f), str(self.repo_path / f.name))

    def delete_branch(self, name: str) -> None:
        branch_path = self._branches_dir / name
        if branch_path.exists():
            shutil.rmtree(str(branch_path))

    def get_branch_migrations(self, name: str) -> List[Migration]:
        if name == "main":
            return self._load_migrations(self.repo_path)
        branch_path = self._branches_dir / name
        return self._load_migrations(branch_path)

    def _load_migrations(self, directory: Path) -> List[Migration]:
        migrations = []
        if not directory.exists():
            return migrations
        for f in sorted(directory.glob("*.sql")):
            try:
                migrations.append(Migration.from_file(f))
            except ValueError:
                continue
        return sorted(migrations, key=lambda m: m.version)
