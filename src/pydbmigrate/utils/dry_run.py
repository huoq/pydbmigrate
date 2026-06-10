"""
Dry-run output formatting - preview migrations without running them.
"""
from typing import Any, Dict, List, Optional


class DryRunFormatter:
    """Format dry-run output for display."""

    def __init__(self, color: bool = False, verbose: bool = True):
        self.color = color
        self.verbose = verbose

    def format_header(self) -> str:
        return "=" * 60 + "\nDRY RUN - No changes will be made\n" + "=" * 60

    def format_migration(self, migration, direction: str = "up") -> str:
        """Format a single migration for dry-run display."""
        lines = []
        lines.append("-" * 60)
        lines.append(f"Would apply: {migration.filename} ({direction})")
        lines.append("-" * 60)

        sql = migration.up_sql if direction == "up" else migration.down_sql
        if sql:
            lines.append(sql)

        if self.verbose:
            lines.append(f"\n-- (dry-run) {sql.count(';')} statements")

        return "\n".join(lines)

    def format_summary(self, pending: int, would_apply: int, would_revert: int = 0) -> str:
        lines = [
            "\n" + "=" * 60,
            "DRY RUN SUMMARY",
            f"  Pending migrations: {pending}",
            f"  Would apply:        {would_apply}",
        ]
        if would_revert:
            lines.append(f"  Would revert:       {would_revert}")
        lines.append("=" * 60)
        return "\n".join(lines)

    def format_operations(self, operations: List[Dict]) -> str:
        parts = [self.format_header()]
        for i, op in enumerate(operations):
            parts.append(f"\n-- Operation {i + 1}: {op.get('description', '')}")
            parts.append(op.get("up", ""))
        return "\n".join(parts)

    def print(self, text: str) -> None:
        """Print with optional coloring."""
        if self.color:
            # TODO: add ANSI color support
            pass
        print(text)
