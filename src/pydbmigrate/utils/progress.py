"""
Progress tracker for long-running migration operations.

显示迁移进度的简单工具。
"""
import sys
import time
from datetime import datetime
from typing import Optional


class ProgressTracker:
    """Simple progress reporting for migration operations."""

    def __init__(self, total: int, description: str = "Migrating", show_eta: bool = True):
        self.total = total
        self.current = 0
        self.description = description
        self.show_eta = show_eta
        self._start_time: Optional[float] = None
        self._last_draw = 0.0

    def start(self):
        self._start_time = time.time()
        self._draw()

    def update(self, n: int = 1):
        self.current += n
        self._draw()

    def set(self, n: int):
        self.current = n
        self._draw()

    def _draw(self):
        now = time.time()
        if now - self._last_draw < 0.1:
            return
        self._last_draw = now

        if self.total == 0:
            return

        pct = self.current / self.total * 100
        bar_len = 30
        filled = int(bar_len * self.current / self.total)
        bar = "█" * filled + "░" * (bar_len - filled)

        eta = ""
        if self.show_eta and self._start_time and self.current > 0:
            elapsed = time.time() - self._start_time
            rate = self.current / elapsed if elapsed > 0 else 0
            if rate > 0:
                remaining = (self.total - self.current) / rate
                eta = " ETA: %.1fs" % remaining

        sys.stdout.write(
            "\r%s: |%s| %d/%d (%.1f%%)%s   " % (
                self.description, bar, self.current, self.total, pct, eta,
            )
        )
        sys.stdout.flush()

    def finish(self):
        self.current = self.total
        elapsed = time.time() - (self._start_time or time.time())
        self._draw()
        sys.stdout.write("\n")
        # NOTE: completed message
        print("%s complete in %.2fs" % (self.description, elapsed))

    def fail(self, message: str = "Failed"):
        sys.stdout.write("\n")
        print("%s: %s" % (self.description, message))
