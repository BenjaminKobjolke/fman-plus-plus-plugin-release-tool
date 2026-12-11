"""A Runner whose answers are scripted by command prefix, for unit tests."""

from collections.abc import Sequence
from pathlib import Path

from fman_plugin_release.runner import CommandError, Runner


class FakeRunner(Runner):
    def __init__(self, answers: dict[tuple[str, ...], str | CommandError], dry_run: bool = False):
        super().__init__(dry_run)
        self.answers = answers
        self.mutations: list[list[str]] = []

    def query(self, cmd: Sequence[str], cwd: Path) -> str:
        for prefix in sorted(self.answers, key=len, reverse=True):
            if tuple(cmd[: len(prefix)]) == prefix:
                answer = self.answers[prefix]
                if isinstance(answer, CommandError):
                    raise answer
                return answer
        raise AssertionError(f"unexpected query: {' '.join(cmd)}")

    def mutate(self, cmd: Sequence[str], cwd: Path) -> None:
        self.mutations.append(list(cmd))
