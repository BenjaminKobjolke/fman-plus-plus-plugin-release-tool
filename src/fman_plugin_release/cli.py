"""Command line: `audit` lists plugins that need a release, `release` publishes them."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from fman_plugin_release.app_logger import AppLogger
from fman_plugin_release.audit import audit, find_plugins, format_table
from fman_plugin_release.plugin_json import Part
from fman_plugin_release.release import ReleaseError, ReleaseRequest, release_plugin
from fman_plugin_release.repo_state import RepoState, Status, read_state
from fman_plugin_release.runner import CommandError, Runner
from fman_plugin_release.settings import Settings

_log = AppLogger.get(__name__)


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    args = _parser(Settings.from_env()).parse_args(argv)
    AppLogger.configure(args.verbose)
    runner = runner or Runner(dry_run=getattr(args, "dry_run", False))
    try:
        if args.command == "audit":
            return _audit(args.root, runner)
        return _release(args, runner)
    except (CommandError, ReleaseError, ValueError, OSError) as e:
        _log.error("Error: %s", e)
        return 1


def _audit(root: Path, runner: Runner) -> int:
    states = audit(find_plugins(root), runner)
    _log.info(format_table(states))
    return 1 if any(state.status is not Status.OK for state in states) else 0


def _release(args: argparse.Namespace, runner: Runner) -> int:
    request = ReleaseRequest(part=args.part, set_version=args.set_version, assets=tuple(args.asset))
    if args.stale == bool(args.plugins):
        raise ReleaseError("Name plugin folders or pass --stale, not both")
    if args.stale and (args.set_version or args.asset):
        raise ReleaseError("--set and --asset apply to one plugin; not with --stale")
    if args.stale:
        states = [s for s in audit(find_plugins(args.root), runner) if s.status is not Status.OK]
    else:
        states = [read_state(Path(path).resolve(), runner) for path in args.plugins]
    failed = 0
    for state in states:
        failed += not _release_one(state, request, runner)
    return 1 if failed else 0


def _release_one(state: RepoState, request: ReleaseRequest, runner: Runner) -> bool:
    try:
        tag = release_plugin(state, request, runner)
    except (CommandError, ReleaseError) as e:
        _log.error("%s: %s", state.path.name, e)
        return False
    _log.info("%s: %s %s", state.path.name, "dry run of" if runner.dry_run else "released", tag)
    return True


def _parser(settings: Settings) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fman-plugin-release", description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)

    audit_cmd = commands.add_parser("audit", help="list plugins and their release state")
    audit_cmd.add_argument("--root", type=Path, default=settings.plugin_root)

    release_cmd = commands.add_parser("release", help="release plugins as vX.Y.Z")
    release_cmd.add_argument("plugins", nargs="*", help="plugin folders")
    release_cmd.add_argument("--stale", action="store_true", help="every plugin the audit flags")
    release_cmd.add_argument("--root", type=Path, default=settings.plugin_root)
    bump = release_cmd.add_mutually_exclusive_group()
    bump.add_argument("--major", dest="part", action="store_const", const=Part.MAJOR)
    bump.add_argument("--minor", dest="part", action="store_const", const=Part.MINOR)
    bump.add_argument("--patch", dest="part", action="store_const", const=Part.PATCH)
    bump.add_argument("--set", dest="set_version", metavar="X.Y.Z")
    release_cmd.add_argument("--asset", type=Path, action="append", default=[])
    release_cmd.add_argument("--dry-run", action="store_true")
    release_cmd.set_defaults(part=Part.PATCH, set_version=None)
    return parser
