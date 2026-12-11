from pathlib import Path

import pytest
from fake_runner import FakeRunner

from fman_plugin_release import plugin_json
from fman_plugin_release.plugin_json import Part
from fman_plugin_release.release import ReleaseError, ReleaseRequest, next_version, release_plugin
from fman_plugin_release.repo_state import RepoState


def _state(path: Path, version: str | None = None, dirty: bool = False) -> RepoState:
    return RepoState(path, "owner/Plugin", version, None, 4, dirty, False)


def _runner(tags: str = "", dry_run: bool = False) -> FakeRunner:
    return FakeRunner({("git", "tag", "--list"): tags}, dry_run=dry_run)


def test_next_version(tmp_path: Path) -> None:
    assert next_version(_state(tmp_path), ReleaseRequest(), False) == "1.0.0"
    assert next_version(_state(tmp_path, "2.1.0"), ReleaseRequest(), False) == "2.1.0"
    assert next_version(_state(tmp_path, "2.1.0"), ReleaseRequest(Part.MINOR), True) == "2.2.0"
    assert (
        next_version(_state(tmp_path, "2.1.0"), ReleaseRequest(set_version="3.0.0"), True)
        == "3.0.0"
    )
    with pytest.raises(ReleaseError):
        next_version(_state(tmp_path), ReleaseRequest(set_version="3.0"), False)


def test_release_writes_version_commits_tags_and_publishes(tmp_path: Path) -> None:
    plugin_json.write(tmp_path, {"url": "https://github.com/other/repo", "ref": "release"})
    runner = _runner()

    assert release_plugin(_state(tmp_path), ReleaseRequest(), runner) == "v1.0.0"

    assert plugin_json.read(tmp_path) == {"version": "1.0.0"}
    assert [cmd[:2] for cmd in runner.mutations] == [
        ["git", "add"],
        ["git", "commit"],
        ["git", "tag"],
        ["git", "push"],
        ["gh", "release"],
    ]
    assert runner.mutations[-1] == [
        "gh",
        "release",
        "create",
        "v1.0.0",
        "--repo",
        "owner/Plugin",
        "--title",
        "v1.0.0",
        "--generate-notes",
    ]


def test_untouched_plugin_json_skips_the_commit(tmp_path: Path) -> None:
    plugin_json.write(tmp_path, {"version": "1.0.0"})
    runner = _runner()
    release_plugin(_state(tmp_path, "1.0.0"), ReleaseRequest(), runner)
    assert [cmd[:2] for cmd in runner.mutations][0] == ["git", "tag"]


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    runner = _runner(dry_run=True)
    release_plugin(_state(tmp_path), ReleaseRequest(), runner)
    assert not (tmp_path / "Plugin.json").exists()


def test_refuses_blocked_existing_tag_and_missing_asset(tmp_path: Path) -> None:
    with pytest.raises(ReleaseError, match="dirty"):
        release_plugin(_state(tmp_path, dirty=True), ReleaseRequest(), _runner())
    with pytest.raises(ReleaseError, match="already has tag"):
        release_plugin(_state(tmp_path), ReleaseRequest(), _runner(tags="v1.0.0"))
    with pytest.raises(ReleaseError, match="Asset not found"):
        release_plugin(_state(tmp_path), ReleaseRequest(assets=(tmp_path / "x.zip",)), _runner())
