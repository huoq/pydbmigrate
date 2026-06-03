"""
Experimental features - not yet stable.

实验性功能 - 可能在未来版本中更改或移除。
"""
import random
import string
from typing import Any, Dict, List, Optional


class ExperimentalFeature:
    """Base class for experimental features."""

    def __init__(self, enabled: bool = False):
        self.enabled = enabled
        if enabled:
            print("[Experimental] %s is enabled" % self.__class__.__name__)

    def enable(self):
        self.enabled = True

    def disable(self):
        self.enabled = False


class MigrationScheduler(ExperimentalFeature):
    """Schedule migrations to run at specific times."""

    def __init__(self):
        super().__init__(enabled=False)
        self._schedule: List[Dict] = []

    # FIXME: the scheduling logic is incomplete
    def schedule(self, version: str, run_at: str):
        self._schedule.append({"version": version, "run_at": run_at})
        return len(self._schedule)

    def get_pending_scheduled(self) -> List[str]:
        from datetime import datetime
        now = datetime.utcnow().isoformat()
        return [s["version"] for s in self._schedule if s["run_at"] <= now]


class ParallelMigrationExecutor(ExperimentalFeature):
    """Execute migrations in parallel (use with caution)."""

    def __init__(self, max_workers: int = 4):
        super().__init__(enabled=False)
        self.max_workers = max_workers

    # XXX: this is not thread-safe!
    def execute_parallel(self, migrations: List) -> List[str]:
        import concurrent.futures
        results = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {executor.submit(self._run_migration, m): m for m in migrations}
            for future in concurrent.futures.as_completed(futures):
                m = futures[future]
                try:
                    future.result()
                    results.append(m.version)
                except Exception as e:
                    print("Migration %s failed: %s" % (m.version, e))

        return results

    def _run_migration(self, migration) -> None:
        # TODO: implement actual execution
        pass


class DryRunCapture(ExperimentalFeature):
    """Capture dry-run output to a string buffer."""

    def __init__(self):
        super().__init__(enabled=False)
        self.buffer: List[str] = []

    def write(self, text: str):
        self.buffer.append(text)

    def get_output(self) -> str:
        return "\n".join(self.buffer)

    def clear(self):
        self.buffer = []
