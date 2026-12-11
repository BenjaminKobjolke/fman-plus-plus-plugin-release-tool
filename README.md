# fman-plugin-release

Audits fman++ plugin repositories and publishes them as GitHub releases.

fman++ *Install plugin* downloads the source of a repository's **latest GitHub release**. It
takes the latest commit only when the repository has no release at all. So a plugin with an old
release installs old code, however many commits came after it. This tool finds those plugins and
releases them.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- `git` and the [`gh` CLI](https://cli.github.com/) on `PATH`, with `gh auth login` done once
  (scope `repo`)

## Setup

```bat
install.bat
```

## Usage

```bat
start.bat audit
start.bat release <plugin folder> [--major | --minor | --patch | --set X.Y.Z] [--asset FILE]... [--dry-run]
start.bat release --stale [--dry-run]
```

The plugin root defaults to `%APPDATA%\fman\Plugins\User`. Change it with `--root DIR`.

### `audit`

Lists every git folder under the root except `Settings` and `fman-plus-plus-plugin-scaffold`:

```
plugin        version  release  new commits  status
JustSearch    -        -        212          blocked (dirty)
FilterByDate  1.0.0    v1.0.0   0            ok
```

- `new commits`: commits on the upstream branch after the latest release, or all of them when
  there is no release.
- `status`:
  - `ok`: the latest release is the latest commit.
  - `needs release`: there is no release, or new commits came after it.
  - `blocked`: uncommitted changes, unpushed commits or no upstream branch.
    Changes to `tools/tickets-watcher.json` (tickets watcher state) do not count, and a release
    never commits them.

The exit code is 1 when any plugin is not `ok`.

### `release`

For each plugin the tool does these steps in order:

1. Refuses when the plugin is blocked. It never commits, stashes or pushes your own work.
2. Picks the version:
   - `--set X.Y.Z` wins.
   - With no `version` in `Plugin.json`, the version is `1.0.0`.
   - A `Plugin.json` version without a tag ships unchanged.
   - Otherwise it bumps the patch number (`--minor` / `--major` bump the others).
3. Writes `version` into `Plugin.json`. It also removes the install-record keys `url`, `ref`,
   `source` and `location`: fman++ writes those on install, so a committed copy is stale.
   It commits `RELEASE: vX.Y.Z` when the file changed.
4. Creates the annotated tag `vX.Y.Z` and runs `git push --follow-tags`.
5. Runs `gh release create vX.Y.Z [assets] --generate-notes`.

`--stale` releases every plugin that the audit does not mark `ok`. Blocked plugins are reported
and skipped. `--dry-run` prints every command that would change something and runs none of them.

Old tags that are not `X.Y.Z` (`release`, `release_v0.0.3`) are ignored when the version is
picked. fman++ asks GitHub for the *latest* release by date, so a new `v1.0.0` replaces a 2021
`v0.1`.

## Tests

```bat
tools\run_tests.bat
tools\run_integration_tests.bat
```

The integration tests use real git repositories with a local bare remote. They fake only `gh`.
