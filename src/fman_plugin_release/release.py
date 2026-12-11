"""Releases one plugin: writes its version, tags, pushes and creates the GitHub release."""

from dataclasses import dataclass, field
from pathlib import Path

from fman_plugin_release import plugin_json
from fman_plugin_release.app_logger import AppLogger
from fman_plugin_release.constants import (
    PLUGIN_JSON,
    RELEASE_COMMIT_MESSAGE,
    START_VERSION,
    TAG_PREFIX,
)
from fman_plugin_release.plugin_json import Part
from fman_plugin_release.repo_state import RepoState, Status
from fman_plugin_release.runner import Runner

_log = AppLogger.get(__name__)


class ReleaseError(Exception):
    pass


@dataclass(frozen=True)
class ReleaseRequest:
    part: Part = Part.PATCH
    set_version: str | None = None
    assets: tuple[Path, ...] = field(default_factory=tuple)


def next_version(state: RepoState, request: ReleaseRequest, tag_exists: bool) -> str:
    """The version to release. A Plugin.json version that was never tagged ships as it is."""
    if request.set_version is not None:
        if not plugin_json.is_semver(request.set_version):
            raise ReleaseError(f"--set needs X.Y.Z, got {request.set_version!r}")
        return request.set_version
    if state.version is None:
        return START_VERSION
    if not tag_exists:
        return state.version
    return plugin_json.bump(state.version, request.part)


def release_plugin(state: RepoState, request: ReleaseRequest, runner: Runner) -> str:
    """Releases the plugin at state.path and returns the new tag."""
    if state.status is Status.BLOCKED:
        raise ReleaseError(f"{state.path.name} is {state.blockers}; commit and push first")
    missing = [str(asset) for asset in request.assets if not asset.is_file()]
    if missing:
        raise ReleaseError(f"Asset not found: {', '.join(missing)}")
    path = state.path
    current_tag = TAG_PREFIX + state.version if state.version else None
    version = next_version(
        state, request, current_tag is not None and _has_tag(current_tag, path, runner)
    )
    tag = TAG_PREFIX + version
    if _has_tag(tag, path, runner):
        raise ReleaseError(f"{path.name} already has tag {tag}")
    _log.info("%s: releasing %s", path.name, tag)
    _write_version(path, version, runner)
    runner.mutate(["git", "tag", "-a", tag, "-m", tag], path)
    runner.mutate(["git", "push", "--follow-tags"], path)
    runner.mutate(
        [
            "gh",
            "release",
            "create",
            tag,
            *map(str, request.assets),
            "--repo",
            state.repo,
            "--title",
            tag,
            "--generate-notes",
        ],
        path,
    )
    return tag


def _write_version(path: Path, version: str, runner: Runner) -> None:
    data = plugin_json.read(path)
    updated = plugin_json.with_version(data, version)
    if updated == data:
        return
    if runner.dry_run:
        _log.info("  would write %s version %s", PLUGIN_JSON, version)
    else:
        plugin_json.write(path, updated)
    runner.mutate(["git", "add", PLUGIN_JSON], path)
    runner.mutate(
        ["git", "commit", "-m", RELEASE_COMMIT_MESSAGE.format(tag=TAG_PREFIX + version)], path
    )


def _has_tag(tag: str, path: Path, runner: Runner) -> bool:
    return runner.query(["git", "tag", "--list", tag], path) != ""
