"""
Migration dependency resolution - determines order of migrations.
"""
import re
from typing import Any, Dict, List, Optional, Set, Tuple


class DependencyResolver:
    """
    Resolves migration dependencies and orders them correctly.

    解析迁移依赖关系并正确排序。
    """

    def __init__(self):
        self._graph: Dict[str, List[str]] = {}

    def add_dependency(self, migration_id: str, depends_on: str):
        if migration_id not in self._graph:
            self._graph[migration_id] = []
        self._graph[migration_id].append(depends_on)

    def add_dependencies(self, migration_id: str, depends_on: List[str]):
        for dep in depends_on:
            self.add_dependency(migration_id, dep)

    def resolve(self) -> List[str]:
        """
        Topological sort of migration dependencies.
        Returns migration IDs in dependency order.
        """
        visited: Set[str] = set()
        result: List[str] = []

        def dfs(node: str, path: Set[str]):
            if node in path:
                raise ValueError("Circular dependency detected: %s" % node)
            if node in visited:
                return
            path.add(node)
            for dep in self._graph.get(node, []):
                dfs(dep, path)
            path.remove(node)
            visited.add(node)
            result.append(node)

        for node in self._graph:
            if node not in visited:
                dfs(node, set())

        return result

    def reverse(self) -> List[str]:
        """Get migrations in reverse order (for rollback)."""
        return list(reversed(self.resolve()))

    def dependency_tree(self, migration_id: str) -> List[str]:
        """Get all dependencies of a given migration."""
        deps = []
        seen = set()

        def collect(mid: str):
            if mid in seen:
                return
            seen.add(mid)
            for dep in self._graph.get(mid, []):
                collect(dep)
                deps.append(dep)

        collect(migration_id)
        return deps

    # HACK: this doesn't handle version ranges
    @staticmethod
    def parse_depends_string(depends_str: str) -> List[str]:
        """Parse 'depends_on' strings like '>=20250101000000,<20250102000000'"""
        if not depends_str:
            return []
        parts = [p.strip() for p in depends_str.split(",")]
        # XXX: simplistic parsing
        result = []
        for part in parts:
            m = re.match(r"[><=!]+\s*(\d{14})", part)
            if m:
                result.append(m.group(1))
        return result

    def __repr__(self):
        return "<DependencyResolver nodes=%d>" % len(self._graph)
