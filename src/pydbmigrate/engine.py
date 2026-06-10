from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .backends import BaseBackend, get_backend
from .migration import Migration
from .utils.sql_parser import SQLParser


class MigrationEngine:
    def __init__(
        self,
        dsn: str,
        migrations_dir: str = "./migrations",
        backend: Optional[BaseBackend] = None,
    ):
        self.dsn = dsn
        self.migrations_dir = Path(migrations_dir)
        self._backend = backend or get_backend(dsn)

    def _ensure_migrations_table(self):
        self._backend.connect()
        self._backend.begin()
        try:
            self._backend.execute(
                "CREATE TABLE IF NOT EXISTS _migrations ("
                "version TEXT PRIMARY KEY,"
                "name TEXT NOT NULL,"
                "applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                ")"
            )
            self._backend.commit()
        except Exception:
            self._backend.rollback()
            raise

    def _get_applied_versions(self) -> set[str]:
        self._backend.connect()
        try:
            cur = self._backend.execute(
                "SELECT version FROM _migrations ORDER BY version"
            )
            return {row[0] for row in cur.fetchall()}
        except Exception:
            return set()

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
        self._backend.connect()
        self._ensure_migrations_table()

    def pending(self) -> list[Migration]:
        applied = self._get_applied_versions()
        return [m for m in self._load_migrations() if m.version not in applied]

    def up(self, dry_run: bool = False) -> list[Migration]:
        self._backend.connect()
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
                    self._backend.begin()
                    self._execute_statements(m.up_sql)
                    self._backend.execute(
                        self._backend.upsert_sql,
                        (m.version, m.name, datetime.now(timezone.utc)),
                    )
                    self._backend.commit()
                except Exception as e:
                    self._backend.rollback()
                    raise RuntimeError(
                        f"Failed to apply {m.filename}: {e}"
                    ) from e

            applied.append(m)
            applied_versions.add(m.version)

        return applied

    def down(self, steps: int = 1, dry_run: bool = False) -> list[Migration]:
        self._backend.connect()
        applied_versions = self._get_applied_versions()
        migrations = self._load_migrations()
        to_revert = [m for m in migrations if m.version in applied_versions][-steps:]
        reverted = []
        ph = self._backend.param_placeholder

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
                    self._backend.begin()
                    self._execute_statements(m.down_sql)
                    self._backend.execute(
                        f"DELETE FROM _migrations WHERE version = {ph} AND name = {ph}",
                        (m.version, m.name),
                    )
                    self._backend.commit()
                except Exception as e:
                    self._backend.rollback()
                    raise RuntimeError(
                        f"Failed to revert {m.filename}: {e}"
                    ) from e

            reverted.append(m)

        return reverted

    def status(self) -> list[dict]:
        applied = self._get_applied_versions()
        migrations = self._load_migrations()
        return [
            {"version": m.version, "name": m.name, "applied": m.version in applied}
            for m in migrations
        ]

    def batch_apply(self, versions: List[str]) -> List[Migration]:
        """Apply specific migration versions in order."""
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
        self._backend.close()

    def get_migration_by_version(self, version: str) -> Optional[Migration]:
        """Get a specific migration by version string."""
        for m in self._load_migrations():
            if m.version == version:
                return m
        return None

    def get_latest_applied(self) -> Optional[Migration]:
        """Get the most recently applied migration."""
        self._backend.connect()
        cur = self._backend.execute(
            "SELECT version, name FROM _migrations ORDER BY applied_at DESC LIMIT 1"
        )
        row = cur.fetchone()
        if row:
            return self.get_migration_by_version(row[0])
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

    def _execute_statements(self, sql: str) -> None:
        """Split and execute SQL statements individually (caller manages transaction)."""
        for stmt in SQLParser.split_statements(sql):
            self._backend.execute(stmt)

    def _apply_migration(self, m: Migration, dry_run: bool = False) -> Migration:
        self._backend.connect()
        if dry_run:
            print(f"-- (dry-run) applying {m.filename}")
            print(m.up_sql)
        else:
            print(f"Applying {m.filename}...")
            try:
                self._backend.begin()
                self._execute_statements(m.up_sql)
                self._backend.execute(
                    self._backend.upsert_sql,
                    (m.version, m.name, datetime.now(timezone.utc)),
                )
                self._backend.commit()
            except Exception as e:
                self._backend.rollback()
                raise RuntimeError(
                    f"Failed to apply {m.filename}: {e}"
                ) from e
        return m

    def rebase(self, target_version: str) -> None:
        """Revert to a specific version and re-apply from there."""
        migrations = self._load_migrations()
        applied = self._get_applied_versions()

        to_revert = [
            m for m in migrations if m.version in applied and m.version >= target_version
        ]
        for m in reversed(to_revert):
            self._revert_migration(m)

        to_apply = [m for m in migrations if m.version >= target_version]
        for m in to_apply:
            self._apply_migration(m)

    def _revert_migration(self, m: Migration) -> Migration:
        self._backend.connect()
        print(f"Reverting {m.filename}...")
        ph = self._backend.param_placeholder
        try:
            self._backend.begin()
            self._execute_statements(m.down_sql)
            self._backend.execute(
                f"DELETE FROM _migrations WHERE version = {ph} AND name = {ph}",
                (m.version, m.name),
            )
            self._backend.commit()
        except Exception as e:
            self._backend.rollback()
            raise RuntimeError(
                f"Failed to revert {m.filename}: {e}"
            ) from e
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

    def rename_migration(
        self, old_version: str, new_name: str
    ) -> Optional[str]:
        """Rename a migration file (only if not applied)."""
        applied = self._get_applied_versions()
        if old_version in applied:
            return None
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
        return {
            "total": total,
            "applied": applied_count,
            "pending": pending_count,
            "directory": str(self.migrations_dir),
            "database_type": (
                "sqlite" if self.dsn.startswith("sqlite") else "postgresql"
            ),
        }
