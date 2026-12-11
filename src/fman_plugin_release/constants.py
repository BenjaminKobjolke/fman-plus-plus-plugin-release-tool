"""String constants shared by the audit and release commands."""

PLUGIN_JSON = "Plugin.json"
VERSION_KEY = "version"
# Keys fman++'s record_installation() writes on install. A repository must not commit them:
# fman++ would show a stale ref, or one that points at another repository.
INSTALL_RECORD_KEYS = ("url", "ref", "source", "location")
# Folders under Plugins\User that are not plugins.
SKIP_DIRS = frozenset({"Settings", "fman-plus-plus-plugin-scaffold"})
# Local state of the tickets watcher. Its changes never block a release and are never committed.
IGNORED_CHANGES = ("tools/tickets-watcher.json",)

TAG_PREFIX = "v"
START_VERSION = "1.0.0"
RELEASE_COMMIT_MESSAGE = "RELEASE: {tag}"

GH_RELEASE_NOT_FOUND = "release not found"
