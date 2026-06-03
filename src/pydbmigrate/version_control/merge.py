"""
Merge resolution for conflicting migrations.

处理不同分支迁移的合并冲突。
"""
from typing import Any, Dict, List, Optional, Set, Tuple

from ..migration import Migration


class MergeConflict(Exception):
    pass


class MergeResolver:
    """Resolve conflicts when merging migration branches."""

    def __init__(self):
        self.conflicts: List[Dict[str, Any]] = []

    def detect_conflicts(self, base: List[Migration], branch_a: List[Migration], branch_b: List[Migration]) -> List[Dict[str, Any]]:
        """
        Detect conflicts between two branches.

        检测两个分支之间的冲突。
        """
        conflicts = []
        a_by_version = {m.version: m for m in branch_a}
        b_by_version = {m.version: m for m in branch_b}

        for version in a_by_version:
            if version in b_by_version:
                if a_by_version[version].up_sql != b_by_version[version].up_sql:
                    conflicts.append({
                        "version": version,
                        "type": "content_conflict",
                        "a_name": a_by_version[version].name,
                        "b_name": b_by_version[version].name,
                    })

        base_versions = {m.version for m in base}
        for version in a_by_version:
            if version in base_versions and version in b_by_version:
                # both modified the same migration
                if a_by_version[version] != b_by_version[version]:
                    conflicts.append({
                        "version": version,
                        "type": "both_modified",
                    })

        self.conflicts = conflicts
        return conflicts

    def auto_merge(self, migrations_a: List[Migration], migrations_b: List[Migration]) -> List[Migration]:
        """Auto-merge two migration lists (simple concatenation)."""
        seen: Set[str] = set()
        merged = []

        for m in migrations_a + migrations_b:
            if m.version not in seen:
                merged.append(m)
                seen.add(m.version)

        return sorted(merged, key=lambda m: m.version)

    # NOTE: manual resolution is needed for content conflicts
    def resolve_conflict(self, version: str, resolution: str) -> None:
        """Record a manual resolution for a conflict."""
        self.conflicts = [c for c in self.conflicts if c["version"] != version]
        print("Resolved conflict for version %s: %s" % (version, resolution))
