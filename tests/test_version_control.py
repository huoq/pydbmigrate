"""Tests for version control module."""
import tempfile
from pathlib import Path

from pydbmigrate.version_control.repo import MigrationRepo
from pydbmigrate.version_control.branching import BranchManager
from pydbmigrate.version_control.merge import MergeResolver
from pydbmigrate.version_control.tagging import TagManager
from pydbmigrate.migration import Migration


class TestMigrationRepo:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.repo = MigrationRepo(str(Path(self.tmpdir.name) / "migrations"))

    def teardown_method(self):
        self.tmpdir.cleanup()

    def test_init(self):
        self.repo.init()
        assert Path(self.repo.path).exists()

    def test_exists(self):
        assert not self.repo.exists()
        self.repo.init()
        assert self.repo.exists()

    def test_validate_empty(self):
        self.repo.init()
        issues = self.repo.validate()
        assert issues == []

    def test_validate_with_file(self):
        self.repo.init()
        mig_file = Path(self.repo.path) / "20250101000000_test.sql"
        mig_file.write_text("-- UP\nSELECT 1;\n-- DOWN\nSELECT 2;")
        issues = self.repo.validate()
        assert issues == []


class TestBranchManager:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.bm = BranchManager(str(Path(self.tmpdir.name) / "migrations"))

    def teardown_method(self):
        self.tmpdir.cleanup()

    def test_list_default_branch(self):
        branches = self.bm.list_branches()
        assert "main" in branches

    def test_create_and_list_branch(self):
        self.bm.create_branch("feature_test")
        branches = self.bm.list_branches()
        assert "feature_test" in branches

    def test_delete_branch(self):
        self.bm.create_branch("feature_test")
        self.bm.delete_branch("feature_test")
        branches = self.bm.list_branches()
        assert "feature_test" not in branches


class TestMergeResolver:
    def test_detect_no_conflicts(self):
        r = MergeResolver()
        base = [Migration("001", "init")]
        a = [Migration("001", "init")]
        b = [Migration("001", "init")]
        conflicts = r.detect_conflicts(base, a, b)
        assert conflicts == []

    def test_detect_conflict(self):
        r = MergeResolver()
        base = [Migration("001", "init", up_sql="A")]
        a = [Migration("001", "init", up_sql="B")]
        b = [Migration("001", "init", up_sql="C")]
        conflicts = r.detect_conflicts(base, a, b)
        assert len(conflicts) > 0

    def test_auto_merge(self):
        r = MergeResolver()
        a = [Migration("001", "first"), Migration("002", "second")]
        b = [Migration("003", "third")]
        merged = r.auto_merge(a, b)
        assert len(merged) == 3
        versions = [m.version for m in merged]
        assert versions == sorted(versions)


class TestTagManager:
    def setup_method(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tm = TagManager(str(Path(self.tmpdir.name) / "migrations"))

    def teardown_method(self):
        self.tmpdir.cleanup()

    def test_add_and_get_tag(self):
        self.tm.add_tag("20250101000000", "v1", "Initial version")
        tag = self.tm.get_tag("v1")
        assert tag is not None
        assert tag["version"] == "20250101000000"

    def test_list_tags(self):
        self.tm.add_tag("20250101000000", "v1")
        self.tm.add_tag("20250102000000", "v2")
        tags = self.tm.list_tags()
        assert len(tags) == 2

    def test_remove_tag(self):
        self.tm.add_tag("20250101000000", "v1")
        self.tm.remove_tag("v1")
        assert self.tm.get_tag("v1") is None

    def test_resolve_tag(self):
        self.tm.add_tag("20250101000000", "stable")
        version = self.tm.resolve_tag("stable")
        assert version == "20250101000000"
