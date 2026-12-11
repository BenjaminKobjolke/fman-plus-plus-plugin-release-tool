"""Environment-derived defaults. No other module reads the environment."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    plugin_root: Path

    @classmethod
    def from_env(cls) -> "Settings":
        appdata = os.getenv("APPDATA", str(Path.home()))
        return cls(plugin_root=Path(appdata) / "fman" / "Plugins" / "User")
