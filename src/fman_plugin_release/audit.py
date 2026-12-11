"""Finds plugin checkouts and reports which of them need a release."""

from collections.abc import Sequence
from pathlib import Path

from fman_plugin_release.constants import SKIP_DIRS
from fman_plugin_release.repo_state import RepoState, read_state
from fman_plugin_release.runner import Runner

_COLUMNS = ("plugin", "version", "release", "new commits", "status")


def find_plugins(root: Path) -> list[Path]:
    return sorted(
        child
        for child in root.iterdir()
        if child.is_dir() and child.name not in SKIP_DIRS and (child / ".git").exists()
    )


def audit(paths: Sequence[Path], runner: Runner) -> list[RepoState]:
    return [read_state(path, runner) for path in paths]


def format_table(states: Sequence[RepoState]) -> str:
    rows = [_COLUMNS, *(_row(state) for state in states)]
    widths = [max(len(row[i]) for row in rows) for i in range(len(_COLUMNS))]
    return "\n".join(
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip()
        for row in rows
    )


def _row(state: RepoState) -> tuple[str, str, str, str, str]:
    status = state.status.value
    if state.blockers:
        status += f" ({state.blockers})"
    return (
        state.path.name,
        state.version or "-",
        state.latest_release or "-",
        str(state.commits_since_release),
        status,
    )
