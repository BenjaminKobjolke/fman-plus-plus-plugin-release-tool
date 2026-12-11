"""What a plugin checkout looks like next to its GitHub releases."""

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from fman_plugin_release import plugin_json
from fman_plugin_release.constants import GH_RELEASE_NOT_FOUND, IGNORED_CHANGES
from fman_plugin_release.runner import CommandError, Runner

_GITHUB_REMOTE = re.compile(r"github\.com[/:]([^/]+/[^/]+?)(?:\.git)?/?$")


class Status(Enum):
    OK = "ok"
    NEEDS_RELEASE = "needs release"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class RepoState:
    path: Path
    repo: str
    version: str | None
    latest_release: str | None
    commits_since_release: int
    dirty: bool
    unpushed: bool

    @property
    def status(self) -> Status:
        if self.dirty or self.unpushed:
            return Status.BLOCKED
        if self.latest_release is None or self.commits_since_release > 0:
            return Status.NEEDS_RELEASE
        return Status.OK

    @property
    def blockers(self) -> str:
        return ", ".join(
            name for name, on in (("dirty", self.dirty), ("unpushed", self.unpushed)) if on
        )


def github_repo(remote_url: str) -> str:
    match = _GITHUB_REMOTE.search(remote_url)
    if match is None:
        raise ValueError(f"Not a GitHub remote: {remote_url}")
    return match.group(1)


def read_state(path: Path, runner: Runner) -> RepoState:
    # The raw config value, not `git remote get-url`, so a url.insteadOf rewrite keeps the name.
    repo = github_repo(runner.query(["git", "config", "--get", "remote.origin.url"], path))
    runner.query(["git", "fetch", "--quiet", "--tags", "origin"], path)
    latest = _latest_release(repo, path, runner)
    has_upstream = _has_upstream(path, runner)
    return RepoState(
        path=path,
        repo=repo,
        version=plugin_json.version_of(plugin_json.read(path)),
        latest_release=latest,
        commits_since_release=_commits_since(latest, path, runner) if has_upstream else 0,
        dirty=runner.query(
            ["git", "status", "--porcelain", "--", ".", *(f":!{p}" for p in IGNORED_CHANGES)],
            path,
        )
        != "",
        # Without an upstream branch nothing guarantees the release commit can be pushed.
        unpushed=not has_upstream or _count(["@{u}..HEAD"], path, runner) > 0,
    )


def _latest_release(repo: str, path: Path, runner: Runner) -> str | None:
    try:
        return runner.query(
            ["gh", "release", "view", "--repo", repo, "--json", "tagName", "-q", ".tagName"], path
        )
    except CommandError as e:
        if GH_RELEASE_NOT_FOUND in e.output.lower():
            return None
        raise


def _commits_since(tag: str | None, path: Path, runner: Runner) -> int:
    return _count(["@{u}" if tag is None else f"{tag}..@{{u}}"], path, runner)


def _count(revisions: list[str], path: Path, runner: Runner) -> int:
    return int(runner.query(["git", "rev-list", "--count", *revisions], path))


def _has_upstream(path: Path, runner: Runner) -> bool:
    try:
        runner.query(["git", "rev-parse", "--abbrev-ref", "@{u}"], path)
    except CommandError:
        return False
    return True
