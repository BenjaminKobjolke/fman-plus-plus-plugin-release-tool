"""Runs audit and release against real git repositories; only gh is faked."""

import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from fman_plugin_release import plugin_json
from fman_plugin_release.audit import find_plugins
from fman_plugin_release.cli import main
from fman_plugin_release.runner import CommandError, Runner

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH")
GITHUB_URL = "https://github.com/owner/Plugin.git"


class GhFakingRunner(Runner):
    """Real git; gh reports no release and records release creation."""

    def __init__(self) -> None:
        super().__init__()
        self.created: list[list[str]] = []

    def query(self, cmd: Sequence[str], cwd: Path) -> str:
        if cmd[0] == "gh":
            if self.created:
                return self.created[-1][3]
            raise CommandError(cmd, "release not found")
        return super().query(cmd, cwd)

    def mutate(self, cmd: Sequence[str], cwd: Path) -> None:
        if cmd[0] == "gh":
            self.created.append(list(cmd))
            return
        super().mutate(cmd, cwd)


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def plugin(tmp_path: Path) -> Path:
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", "-b", "main", str(remote))
    root = tmp_path / "User"
    checkout = root / "Plugin"
    checkout.mkdir(parents=True)
    _git(checkout, "init", "-b", "main")
    _git(checkout, "remote", "add", "origin", GITHUB_URL)
    # remote.origin.url stays a GitHub URL; fetch and push go to the bare repository. pushurl
    # wins over a developer's global url.*.pushInsteadOf, which insteadOf alone would not.
    for key, value in (
        ("user.name", "Test"),
        ("user.email", "test@example.invalid"),
        (f"url.{remote.as_posix()}.insteadOf", GITHUB_URL),
        ("remote.origin.pushurl", remote.as_posix()),
    ):
        _git(checkout, "config", key, value)
    plugin_json.write(checkout, {"url": "https://api.github.com/repos/x/y", "ref": "abc"})
    (checkout / "plugin.py").write_text("x = 1\n", encoding="utf-8")
    (checkout / "tools").mkdir()
    (checkout / "tools" / "tickets-watcher.json").write_text("{}\n", encoding="utf-8")
    _git(checkout, "add", ".")
    _git(checkout, "commit", "-m", "init")
    _git(checkout, "push", "-u", "origin", "main")
    return checkout


def test_stale_plugin_is_released_and_then_ok(plugin: Path) -> None:
    runner = GhFakingRunner()
    root = str(plugin.parent)

    assert main(["audit", "--root", root], runner) == 1
    assert main(["release", "--stale", "--root", root], runner) == 0

    assert plugin_json.read(plugin) == {"version": "1.0.0"}
    assert "refs/tags/v1.0.0" in _git(plugin, "ls-remote", "--tags", "origin")
    assert runner.created[0][:4] == ["gh", "release", "create", "v1.0.0"]
    assert main(["audit", "--root", root], runner) == 0


def test_tickets_watcher_changes_do_not_block_and_stay_uncommitted(plugin: Path) -> None:
    watcher = plugin / "tools" / "tickets-watcher.json"
    watcher.write_text('{"changed": true}\n', encoding="utf-8")
    runner = GhFakingRunner()

    assert main(["release", str(plugin)], runner) == 0

    assert runner.created[0][3] == "v1.0.0"
    assert _git(plugin, "status", "--porcelain") == "M tools/tickets-watcher.json"
    assert watcher.read_text(encoding="utf-8") == '{"changed": true}\n'


def test_scaffold_is_not_a_plugin(tmp_path: Path) -> None:
    (tmp_path / "fman-plus-plus-plugin-scaffold" / ".git").mkdir(parents=True)
    assert find_plugins(tmp_path) == []


def test_dirty_plugin_is_refused_and_left_alone(plugin: Path) -> None:
    (plugin / "plugin.py").write_text("x = 2\n", encoding="utf-8")
    runner = GhFakingRunner()

    assert main(["release", str(plugin)], runner) == 1

    assert runner.created == []
    assert _git(plugin, "tag") == ""
    assert (plugin / "plugin.py").read_text(encoding="utf-8") == "x = 2\n"
