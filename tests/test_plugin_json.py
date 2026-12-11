import json
from pathlib import Path

import pytest

from fman_plugin_release import plugin_json
from fman_plugin_release.plugin_json import Part


@pytest.mark.parametrize(
    ("part", "expected"),
    [(Part.PATCH, "1.2.4"), (Part.MINOR, "1.3.0"), (Part.MAJOR, "2.0.0")],
)
def test_bump(part: Part, expected: str) -> None:
    assert plugin_json.bump("1.2.3", part) == expected


def test_bump_rejects_non_semver() -> None:
    with pytest.raises(ValueError):
        plugin_json.bump("0.1", Part.PATCH)


def test_with_version_drops_install_record_and_keeps_metadata() -> None:
    data = {"name": "X", "url": "https://github.com/a/b", "ref": "release", "author": "me"}
    assert plugin_json.with_version(data, "1.0.0") == {
        "name": "X",
        "author": "me",
        "version": "1.0.0",
    }


def test_version_of_ignores_non_semver() -> None:
    assert plugin_json.version_of({"version": "1.0"}) is None
    assert plugin_json.version_of({"version": "1.0.0"}) == "1.0.0"


def test_read_missing_is_empty_and_write_round_trips(tmp_path: Path) -> None:
    assert plugin_json.read(tmp_path) == {}
    plugin_json.write(tmp_path, {"name": "Ü", "version": "1.0.0"})
    assert plugin_json.read(tmp_path) == {"name": "Ü", "version": "1.0.0"}
    assert b"\r\n" not in (tmp_path / "Plugin.json").read_bytes()


def test_read_rejects_non_object(tmp_path: Path) -> None:
    (tmp_path / "Plugin.json").write_text(json.dumps([1]), encoding="utf-8")
    with pytest.raises(ValueError):
        plugin_json.read(tmp_path)
