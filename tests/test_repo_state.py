from pathlib import Path

import pytest
from fake_runner import FakeRunner

from fman_plugin_release.repo_state import Status, github_repo, read_state
from fman_plugin_release.runner import CommandError

NOT_FOUND = CommandError(["gh"], "release not found")


def _answers(**overrides: str | CommandError) -> dict[tuple[str, ...], str | CommandError]:
    answers: dict[tuple[str, ...], str | CommandError] = {
        ("git", "config"): "https://github.com/owner/Plugin.git",
        ("git", "fetch"): "",
        ("gh", "release", "view"): "v1.0.0",
        ("git", "rev-parse"): "origin/main",
        ("git", "rev-list", "--count", "v1.0.0..@{u}"): "0",
        ("git", "rev-list", "--count", "@{u}"): "7",
        ("git", "rev-list", "--count", "@{u}..HEAD"): "0",
        ("git", "status"): "",
    }
    keys = {
        "release": ("gh", "release", "view"),
        "status": ("git", "status"),
        "since": ("git", "rev-list", "--count", "v1.0.0..@{u}"),
        "ahead": ("git", "rev-list", "--count", "@{u}..HEAD"),
        "upstream": ("git", "rev-parse"),
    }
    for name, value in overrides.items():
        answers[keys[name]] = value
    return answers


@pytest.mark.parametrize(
    ("remote", "repo"),
    [
        ("https://github.com/owner/Plugin.git", "owner/Plugin"),
        ("https://github.com/owner/Plugin", "owner/Plugin"),
        ("git@github.com:owner/Plugin.git", "owner/Plugin"),
    ],
)
def test_github_repo(remote: str, repo: str) -> None:
    assert github_repo(remote) == repo


def test_up_to_date_is_ok(tmp_path: Path) -> None:
    state = read_state(tmp_path, FakeRunner(_answers()))
    assert (state.repo, state.latest_release, state.status) == ("owner/Plugin", "v1.0.0", Status.OK)


def test_no_release_counts_all_commits(tmp_path: Path) -> None:
    state = read_state(tmp_path, FakeRunner(_answers(release=NOT_FOUND)))
    assert (state.latest_release, state.commits_since_release) == (None, 7)
    assert state.status is Status.NEEDS_RELEASE


def test_commits_after_release_need_release(tmp_path: Path) -> None:
    state = read_state(tmp_path, FakeRunner(_answers(since="3")))
    assert state.status is Status.NEEDS_RELEASE


def test_dirty_or_unpushed_is_blocked(tmp_path: Path) -> None:
    dirty = read_state(tmp_path, FakeRunner(_answers(status=" M a.py")))
    ahead = read_state(tmp_path, FakeRunner(_answers(ahead="2")))
    no_upstream = read_state(tmp_path, FakeRunner(_answers(upstream=CommandError(["git"], ""))))
    assert dirty.status is ahead.status is no_upstream.status is Status.BLOCKED
    assert dirty.blockers == "dirty"
    assert ahead.blockers == no_upstream.blockers == "unpushed"


def test_other_gh_errors_propagate(tmp_path: Path) -> None:
    with pytest.raises(CommandError):
        read_state(tmp_path, FakeRunner(_answers(release=CommandError(["gh"], "HTTP 401"))))
