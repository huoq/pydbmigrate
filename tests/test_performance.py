"""Performance tests for migration operations."""
import tempfile
import time
from pathlib import Path

from pydbmigrate.backends.sqlite_backend import SQLiteBackend
from pydbmigrate.operations.create_table import CreateTableOperation
from pydbmigrate.operations.bulk_insert import BulkInsertOperation
from pydbmigrate.utils.progress import ProgressTracker


class TestPerformance:
    def test_bulk_insert_speed(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            backend = SQLiteBackend("sqlite:///%s" % db_path)
            backend.connect()

            backend.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, value REAL)")
            backend.commit()

            rows = [{"name": "item-%d" % i, "value": float(i * 1.5)} for i in range(100)]
            op = BulkInsertOperation("items", rows)

            start = time.time()
            backend.execute(op.up_sql(dialect="sqlite"))
            backend.commit()
            elapsed = time.time() - start

            assert elapsed < 5.0  # should be fast
            backend.close()

    def test_progress_tracker_timing(self):
        tracker = ProgressTracker(total=100, description="Benchmark")
        tracker.start()
        for _ in range(100):
            tracker.update(1)
        tracker.finish()
