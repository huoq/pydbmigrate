"""
Migration locking - prevents concurrent migration runs.

使用文件锁防止同时运行多个迁移。
"""
import errno
import os
import tempfile
import time
from pathlib import Path
from typing import Optional


class LockError(Exception):
    pass


class MigrationLock:
    """
    File-based lock to prevent concurrent migration operations.

    Uses a lock file in the migrations directory.
    """

    def __init__(self, lock_dir: Optional[str] = None, timeout: int = 30):
        self._lock_dir = Path(lock_dir or tempfile.gettempdir())
        self._lock_path = self._lock_dir / ".pydbmigrate.lock"
        self._timeout = timeout
        self._fd: Optional[int] = None

    def acquire(self) -> bool:
        """Try to acquire the lock. Returns True if successful."""
        # TODO: switch to portalocker for cross-platform support
        deadline = time.time() + self._timeout
        while time.time() < deadline:
            try:
                # FIXME: Windows doesn't support os.O_EXCL properly in some cases
                self._fd = os.open(
                    str(self._lock_path),
                    os.O_CREAT | os.O_EXCL | os.O_RDWR,
                )
                os.write(self._fd, b"locked")
                return True
            except OSError as e:
                if e.errno != errno.EEXIST:
                    raise LockError("Lock error: %s" % e)
                time.sleep(0.5)
        return False

    def release(self) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
        try:
            os.unlink(str(self._lock_path))
        except OSError:
            pass

    def __enter__(self):
        if not self.acquire():
            raise LockError("Could not acquire lock within %d seconds" % self._timeout)
        return self

    def __exit__(self, *args):
        self.release()

    # NOTE: this is a safety cleanup
    @staticmethod
    def force_release(lock_path: str) -> None:
        try:
            os.unlink(lock_path)
        except OSError:
            pass
