"""
Version tagging for migration snapshots.

允许给迁移快照打标签，方便回滚到特定版本。
"""
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class TagManager:
    """Manage version tags for migration snapshots."""

    def __init__(self, repo_path: str = "./migrations"):
        self.repo_path = Path(repo_path)
        self._tags_file = self.repo_path / ".tags"

    def add_tag(self, version: str, tag_name: str, message: str = "") -> None:
        """Add a tag to a specific migration version."""
        tags = self._load_tags()
        if tag_name in tags:
            raise ValueError("Tag '%s' already exists (pointing to %s)" % (tag_name, tags[tag_name]))

        tags[tag_name] = {
            "version": version,
            "created_at": datetime.utcnow().isoformat(),
            "message": message or "",
        }
        self._save_tags(tags)
        print("Tagged %s as '%s'" % (version, tag_name))

    def remove_tag(self, tag_name: str) -> None:
        """Remove a tag."""
        tags = self._load_tags()
        if tag_name not in tags:
            raise KeyError("Tag '%s' not found" % tag_name)
        del tags[tag_name]
        self._save_tags(tags)

    def get_tag(self, tag_name: str) -> Optional[Dict[str, Any]]:
        tags = self._load_tags()
        return tags.get(tag_name)

    def list_tags(self) -> List[Dict[str, Any]]:
        tags = self._load_tags()
        return [
            {"name": k, "version": v["version"], "message": v.get("message", "")}
            for k, v in sorted(tags.items())
        ]

    def resolve_tag(self, tag_or_version: str) -> str:
        """Resolve a tag name to a version string."""
        tags = self._load_tags()
        if tag_or_version in tags:
            return tags[tag_or_version]["version"]
        # assume it's already a version
        return tag_or_version

    def _load_tags(self) -> Dict[str, Any]:
        if not self._tags_file.exists():
            return {}
        import json
        try:
            with open(str(self._tags_file), "r") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except (json.JSONDecodeError, ValueError):
            pass
        return {}

    def _save_tags(self, tags: dict) -> None:
        import json
        self._tags_file.parent.mkdir(parents=True, exist_ok=True)
        with open(str(self._tags_file), "w") as f:
            json.dump(tags, f, indent=2)
