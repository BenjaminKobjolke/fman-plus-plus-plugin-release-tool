"""Runs git and gh. Read-only queries always run; mutations are skipped in dry-run mode."""

import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

from fman_plugin_release.app_logger import AppLogger

_log = AppLogger.get(__name__)


class CommandError(Exception):
    def __init__(self, cmd: Sequence[str], output: str) -> None:
        super().__init__(f"{' '.join(cmd)} failed: {output.strip()}")
        self.output = output


class Runner:
    def __init__(self, dry_run: bool = False) -> None:
        self.dry_run = dry_run

    def query(self, cmd: Sequence[str], cwd: Path) -> str:
        """Runs a command that changes nothing and returns its stdout."""
        result = subprocess.run(
            [self._resolve(cmd[0]), *cmd[1:]],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if result.returncode != 0:
            raise CommandError(cmd, result.stderr or result.stdout)
        return result.stdout.strip()

    def mutate(self, cmd: Sequence[str], cwd: Path) -> None:
        """Runs a command that changes a repository or GitHub, streaming its output."""
        if self.dry_run:
            _log.info("  would run: %s", " ".join(cmd))
            return
        _log.debug("  run: %s", " ".join(cmd))
        result = subprocess.run(
            [self._resolve(cmd[0]), *cmd[1:]], cwd=cwd, stdin=subprocess.DEVNULL
        )
        if result.returncode != 0:
            raise CommandError(cmd, f"exit code {result.returncode}")

    @staticmethod
    def _resolve(executable: str) -> str:
        path = shutil.which(executable)
        if path is None:
            raise CommandError([executable], f"{executable} is not on PATH")
        return path
