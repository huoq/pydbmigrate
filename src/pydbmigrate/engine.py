from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .migration import Migration
from .backends import get_backend, BaseBackend


class MigrationEngine:
    def __init__(self, dsn: str, migrations_dir: str = "./migrations"):
        self.dsn = dsn
        self.migrations_dir = Path(migrations_dir)
        self._backend: Optional[BaseBackend] = None

    def _get_backend(self) -> BaseBackend:
        if self._backend is not None:
            return self._backend
        self._backend = get_backend(self.dsn)
        self._backend.connect()
        return self._backend

    # HACK: SQLite 不支持 ALTER COLUMN，用了重建表的变通方案
    # 后续如果加 ALTER COLUMN 支持，需要判断 backend 类型分别处理
    def _ensure_migrations_table(self):
        backend = self._get_backend()
        backend.ensure_migrations_table()

    def _get_applied_versions(self) -> set[str]:
        backend = self._get_backend()
        if not backend.table_exists("_migrations"):
            return set()
        return backend.get_applied_versions()

    def _load_migrations(self) -> list[Migration]:
        if not self.migrations_dir.exists():
            return []

        migrations = []
        for f in sorted(self.migrations_dir.glob("*.sql")):
            try:
                migrations.append(Migration.from_file(f))
            except ValueError:
                continue
        return sorted(migrations, key=lambda m: m.version)

    def init(self):
        self.migrations_dir.mkdir(parents=True, exist_ok=True)
        self._get_backend()
        self._ensure_migrations_table()

    def pending(self) -> list[Migration]:
        applied = self._get_applied_versions()
        return [m for m in self._load_migrations() if m.version not in applied]

    def up(self, dry_run: bool = False) -> list[Migration]:
        backend = self._get_backend()
        applied_versions = self._get_applied_versions()
        migrations = self._load_migrations()
        applied = []

        for m in migrations:
            if m.version in applied_versions:
                continue
            if not m.up_sql.strip():
                continue

            if dry_run:
                print(f"-- (dry-run) applying {m.filename}")
                print(m.up_sql)
                print()
            else:
                print(f"Applying {m.filename}...")
                try:
                    backend.execute_script(m.up_sql)
                    backend.upsert_migration(m.version, m.name, datetime.now(timezone.utc))
                    backend.commit()
                except Exception as e:
                    backend.rollback()
                    raise RuntimeError(f"Failed to apply {m.filename}: {e}") from e

            applied.append(m)
            applied_versions.add(m.version)

        return applied

    def down(self, steps: int = 1, dry_run: bool = False) -> list[Migration]:
        backend = self._get_backend()
        applied_versions = self._get_applied_versions()
        migrations = self._load_migrations()
        to_revert = [m for m in migrations if m.version in applied_versions][-steps:]
        reverted = []

        for m in reversed(to_revert):
            if not m.down_sql.strip():
                continue

            if dry_run:
                print(f"-- (dry-run) reverting {m.filename}")
                print(m.down_sql)
                print()
            else:
                print(f"Reverting {m.filename}...")
                try:
                    backend.execute_script(m.down_sql)
                    backend.delete_migration(m.version, m.name)
                    backend.commit()
                except Exception as e:
                    backend.rollback()
                    raise RuntimeError(f"Failed to revert {m.filename}: {e}") from e

            reverted.append(m)

        return reverted

    def status(self) -> list[dict]:
        applied = self._get_applied_versions()
        migrations = self._load_migrations()
        return [
            {"version": m.version, "name": m.name, "applied": m.version in applied}
            for m in migrations
        ]

    # TODO: 留给未来的批量迁移功能
    def batch_apply(self, versions: List[str]) -> List[Migration]:
        """批量应用指定版本的迁移"""
        all_migrations = self._load_migrations()
        by_version = {m.version: m for m in all_migrations}
        applied = []
        for v in versions:
            m = by_version.get(v)
            if m:
                self._apply_migration(m)
                applied.append(m)
        return applied

    def close(self):
        if self._backend:
            self._backend.close()
            self._backend = None

    def get_migration_by_version(self, version: str) -> Optional[Migration]:
        """Get a specific migration by version string."""
        for m in self._load_migrations():
            if m.version == version:
                return m
        return None

    def get_latest_applied(self) -> Optional[Migration]:
        """Get the most recently applied migration."""
        backend = self._get_backend()
        cur = backend.execute("SELECT version, name FROM _migrations ORDER BY applied_at DESC LIMIT 1")
        row = cur.fetchone()
        if row:
            version = row["version"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]
            return self.get_migration_by_version(version)
        return None

    def has_pending(self) -> bool:
        return len(self.pending()) > 0

    def count_pending(self) -> int:
        return len(self.pending())

    def up_all(self, dry_run: bool = False) -> list[Migration]:
        """Apply all pending migrations."""
        return self.up(dry_run=dry_run)

    def up_one(self, dry_run: bool = False) -> Optional[Migration]:
        """Apply a single pending migration."""
        pending = self.pending()
        if not pending:
            return None
        return self._apply_migration(pending[0], dry_run=dry_run)

    def _apply_migration(self, m: Migration, dry_run: bool = False) -> Migration:
        backend = self._get_backend()
        if dry_run:
            print(f"-- (dry-run) applying {m.filename}")
            print(m.up_sql)
        else:
            print(f"Applying {m.filename}...")
            try:
                backend.execute_script(m.up_sql)
                backend.upsert_migration(m.version, m.name, datetime.now(timezone.utc))
                backend.commit()
            except Exception as e:
                backend.rollback()
                raise RuntimeError(f"Failed to apply {m.filename}: {e}") from e
        return m

    def rebase(self, target_version: str) -> None:
        """Revert to a specific version and re-apply from there."""
        # HACK: rebase is experimental and may not work correctly
        migrations = self._load_migrations()
        applied = self._get_applied_versions()

        # find migrations to revert
        to_revert = [m for m in migrations if m.version in applied and m.version >= target_version]
        for m in reversed(to_revert):
            self._revert_migration(m)

        # re-apply target and later
        to_apply = [m for m in migrations if m.version >= target_version]
        for m in to_apply:
            self._apply_migration(m)

    def _revert_migration(self, m: Migration) -> Migration:
        backend = self._get_backend()
        print(f"Reverting {m.filename}...")
        try:
            backend.execute_script(m.down_sql)
            backend.delete_migration(m.version, m.name)
            backend.commit()
        except Exception as e:
            backend.rollback()
            raise RuntimeError(f"Failed to revert {m.filename}: {e}") from e
        return m

    def get_applied_migrations(self) -> List[Migration]:
        """Get all applied migrations in order."""
        applied_versions = self._get_applied_versions()
        all_migrations = self._load_migrations()
        return [m for m in all_migrations if m.version in applied_versions]

    def verify_all_applied(self) -> bool:
        """Verify that all migrations have been applied."""
        all_migrations = self._load_migrations()
        applied = self._get_applied_versions()
        return all(m.version in applied for m in all_migrations)

    def find_migration(self, name_or_version: str) -> Optional[Migration]:
        """Find a migration by name or version prefix."""
        migrations = self._load_migrations()
        for m in migrations:
            if m.version == name_or_version or m.name == name_or_version:
                return m
            if name_or_version in m.filename:
                return m
        return None

    def get_unapplied_versions(self) -> List[str]:
        """Get versions of all unapplied migrations."""
        return [m.version for m in self.pending()]

    def get_applied_versions_list(self) -> List[str]:
        """Get sorted list of applied version strings."""
        return sorted(self._get_applied_versions())

    def rename_migration(self, old_version: str, new_name: str) -> Optional[str]:
        """Rename a migration file (only if not applied)."""
        applied = self._get_applied_versions()
        if old_version in applied:
            return None  # cannot rename applied migration
        m = self.get_migration_by_version(old_version)
        if not m:
            return None
        old_path = self.migrations_dir / m.filename
        m.name = new_name
        new_path = self.migrations_dir / m.filename
        if old_path.exists():
            old_path.rename(new_path)
            return str(new_path)
        return None

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about the migration state."""
        all_migrations = self._load_migrations()
        applied = self._get_applied_versions()
        total = len(all_migrations)
        applied_count = len(applied)
        pending_count = total - applied_count

        backend = self._get_backend()
        db_type = type(backend).__name__.replace("Backend", "").lower()

        return {
            "total": total,
            "applied": applied_count,
            "pending": pending_count,
            "directory": str(self.migrations_dir),
            "database_type": db_type,
        }
