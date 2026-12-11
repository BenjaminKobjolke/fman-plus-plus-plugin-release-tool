"""Reads and writes a plugin's Plugin.json, and computes semver versions."""

import json
import re
from enum import Enum
from pathlib import Path
from typing import Any

from fman_plugin_release.constants import INSTALL_RECORD_KEYS, PLUGIN_JSON, VERSION_KEY

_SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


class Part(Enum):
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"


def read(plugin_dir: Path) -> dict[str, Any]:
    path = plugin_dir / PLUGIN_JSON
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a JSON object")
    return data


def write(plugin_dir: Path, data: dict[str, Any]) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    (plugin_dir / PLUGIN_JSON).write_text(text, encoding="utf-8", newline="\n")


def with_version(data: dict[str, Any], version: str) -> dict[str, Any]:
    """Drops the install-record keys and sets the version; other metadata is kept."""
    result = {key: value for key, value in data.items() if key not in INSTALL_RECORD_KEYS}
    result[VERSION_KEY] = version
    return result


def version_of(data: dict[str, Any]) -> str | None:
    value = data.get(VERSION_KEY)
    return value if isinstance(value, str) and is_semver(value) else None


def is_semver(text: str) -> bool:
    return _SEMVER.match(text) is not None


def bump(version: str, part: Part) -> str:
    match = _SEMVER.match(version)
    if match is None:
        raise ValueError(f"Not a semver version: {version!r}")
    major, minor, patch = (int(group) for group in match.groups())
    if part is Part.MAJOR:
        return f"{major + 1}.0.0"
    if part is Part.MINOR:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"
