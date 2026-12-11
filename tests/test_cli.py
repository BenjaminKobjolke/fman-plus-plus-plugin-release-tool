from pathlib import Path

import pytest
from fake_runner import FakeRunner

from fman_plugin_release.audit import find_plugins, format_table
from fman_plugin_release.cli import main
from fman_plugin_release.repo_state import RepoState
from fman_plugin_release.settings import Settings


def test_settings_default_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert Settings.from_env().plugin_root == tmp_path / "fman" / "Plugins" / "User"


def test_find_plugins_skips_settings_and_non_git(tmp_path: Path) -> None:
    for name in ("B", "A", "Settings"):
        (tmp_path / name / ".git").mkdir(parents=True)
    (tmp_path / "plain").mkdir()
    assert [p.name for p in find_plugins(tmp_path)] == ["A", "B"]


def test_format_table() -> None:
    states = [
        RepoState(Path("Long-Name"), "o/r", None, None, 3, True, False),
        RepoState(Path("B"), "o/b", "1.0.0", "v1.0.0", 0, False, False),
    ]
    assert format_table(states).splitlines() == [
        "plugin     version  release  new commits  status",
        "Long-Name  -        -        3            blocked (dirty)",
        "B          1.0.0    v1.0.0   0            ok",
    ]


@pytest.mark.parametrize(
    "argv",
    [["release"], ["release", "X", "--stale"], ["release", "--stale", "--set", "1.0.0"]],
)
def test_release_argument_errors_exit_1(argv: list[str]) -> None:
    assert main(argv, FakeRunner({})) == 1


def test_audit_of_empty_root_exits_0(tmp_path: Path) -> None:
    assert main(["audit", "--root", str(tmp_path)], FakeRunner({})) == 0
