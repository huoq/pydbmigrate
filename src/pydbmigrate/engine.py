import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .migration import Migration

# from .backends import get_backend  # 后面考虑用 backend factory 替换硬编码


def _adapt_datetime(dt: datetime) -> str:
    return dt.isoformat()


sqlite3.register_adapter(datetime, _adapt_datetime)


class MigrationEngine:
    def __init__(self, dsn: str, migrations_dir: str = "./migrations"):
        self.dsn = dsn
        self.migrations_dir = Path(migrations_dir)
        self._conn = None

    def _connect(self):
        if self._conn is not None:
            return self._conn

        if self.dsn.startswith("sqlite:///"):
            db_path = self.dsn[len("sqlite:///"):]
            self._conn = sqlite3.connect(db_path)
            self._conn.row_factory = sqlite3.Row
        elif self.dsn.startswith("postgresql://") or self.dsn.startswith("postgres://"):
            import psycopg2
            self._conn = psycopg2.connect(self.dsn)
        else:
            raise ValueError(f"Unsupported DSN: {self.dsn}")

        return self._conn

    # HACK: SQLite 不支持 ALTER COLUMN，用了重建表的变通方案
    # 后续如果加 ALTER COLUMN 支持，需要判断 backend 类型分别处理
    def _ensure_migrations_table(self):
        conn = self._connect()
        if self.dsn.startswith("sqlite:///"):
            conn.execute(
                "CREATE TABLE IF NOT EXISTS _migrations ("
                "version TEXT PRIMARY KEY,"
                "name TEXT NOT NULL,"
                "applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                ")"
            )
            conn.commit()
        else:
            cur = conn.cursor()
            cur.execute(
                "CREATE TABLE IF NOT EXISTS _migrations ("
                "version TEXT PRIMARY KEY,"
                "name TEXT NOT NULL,"
                "applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                ")"
            )
            conn.commit()
            cur.close()

    def _get_applied_versions(self) -> set[str]:
        conn = self._connect()
        cur = conn.execute("SELECT version FROM _migrations ORDER BY version")
        return {row["version"] for row in cur.fetchall()}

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
        self._connect()
        self._ensure_migrations_table()

    def pending(self) -> list[Migration]:
        applied = self._get_applied_versions()
        return [m for m in self._load_migrations() if m.version not in applied]

    # def _batch_up(self, migrations):
    #     """批量应用迁移（未完成）"""
    #     for m in migrations:
    #         print("  ->", m.filename)
    #         self._apply_migration(m)

    def up(self, dry_run: bool = False) -> list[Migration]:
        conn = self._connect()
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
                cur = conn.cursor()
                try:
                    cur.execute(m.up_sql)
                    cur.execute(
                        "INSERT OR REPLACE INTO _migrations (version, name, applied_at) VALUES (?, ?, ?)",
                        (m.version, m.name, datetime.now(timezone.utc)),
                    )
                    conn.commit()
                except Exception as e:
                    conn.rollback()
                    raise RuntimeError(f"Failed to apply {m.filename}: {e}") from e
                finally:
                    cur.close()

            applied.append(m)
            applied_versions.add(m.version)

        return applied

    def down(self, steps: int = 1, dry_run: bool = False) -> list[Migration]:
        conn = self._connect()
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
                cur = conn.cursor()
                try:
                    cur.execute(m.down_sql)
                    cur.execute("DELETE FROM _migrations WHERE version = ? AND name = ?", (m.version, m.name))
                    conn.commit()
                except Exception as e:
                    conn.rollback()
                    raise RuntimeError(f"Failed to revert {m.filename}: {e}") from e
                finally:
                    cur.close()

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
        if self._conn:
            self._conn.close()
            self._conn = None

    def get_migration_by_version(self, version: str) -> Optional[Migration]:
        """Get a specific migration by version string."""
        for m in self._load_migrations():
            if m.version == version:
                return m
        return None

    def get_latest_applied(self) -> Optional[Migration]:
        """Get the most recently applied migration."""
        conn = self._connect()
        cur = conn.execute("SELECT version, name FROM _migrations ORDER BY applied_at DESC LIMIT 1")
        row = cur.fetchone()
        if row:
            return self.get_migration_by_version(row["version"])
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
        conn = self._connect()
        if dry_run:
            print("-- (dry-run) applying %s" % m.filename)
            print(m.up_sql)
        else:
            print("Applying %s..." % m.filename)
            cur = conn.cursor()
            try:
                cur.execute(m.up_sql)
                cur.execute(
                    "INSERT OR REPLACE INTO _migrations (version, name, applied_at) VALUES (?, ?, ?)",
                    (m.version, m.name, datetime.now(timezone.utc)),
                )
                conn.commit()
            except Exception as e:
                conn.rollback()
                raise RuntimeError("Failed to apply %s: %s" % (m.filename, e)) from e
            finally:
                cur.close()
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
        conn = self._connect()
        print("Reverting %s..." % m.filename)
        cur = conn.cursor()
        try:
            cur.execute(m.down_sql)
            cur.execute("DELETE FROM _migrations WHERE version = ? AND name = ?", (m.version, m.name))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError("Failed to revert %s: %s" % (m.filename, e)) from e
        finally:
            cur.close()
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
        return {
            "total": total,
            "applied": applied_count,
            "pending": pending_count,
            "directory": str(self.migrations_dir),
            "database_type": "sqlite" if self.dsn.startswith("sqlite") else "postgresql",
        }
