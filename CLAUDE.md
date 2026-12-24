# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A Claude Code plugin marketplace, `.claude-plugin/marketplace.json`,
named `wardawgmalvicious`, so each plugin installs as
`<plugin>@wardawgmalvicious`. Plugins go under `plugins/<name>/`, one
per audience, each listed in `README.md`'s table.

**The plugins are exported here from a private source repository**, and
each export overwrites what it ships. Never write a plugin's content
here by hand: a fix belongs in the source, and a contributor's accepted
pull request is ported back there by hand (`CONTRIBUTING.md`). Name no
source repository in a file here.

**The manifests are this repo's own, not the export's**: each
`plugins/<name>/.claude-plugin/plugin.json` and its entry in
`.claude-plugin/marketplace.json`. The export writes neither. It
compares the two only for a plugin whose hooks, agents, scripts or
README it ships and whose source keeps a `plugin.json`: there it names
a key that holds behaviour, such as `dependencies`, in a `NOTE` where
the source's differs, for the owner to carry here or decline. It never
compares the identity and listing keys: `name`, `version`,
`description`, `author`, `homepage`, `repository`, `license` and
`keywords`. So on each export's pull request, check by hand that each
plugin's `description` and `keywords` still cover what its skills now
do, and, for a plugin it did not compare, that its `dependencies` still
name every plugin its skills call; fix them here. Read as exported
content, a manifest stays stale, as azure-core's description was left
after PR #23 (2026-12-04).

**Nothing carries a `version`**, neither a marketplace entry nor a
`plugin.json`, so installs track commits. Each plugin entry should list
its `skills` paths, which the second install route, `npx skills add`,
reads from the same file.

**A plugin ships no earlier than what it depends on.** A bare name in
`dependencies` resolves in this marketplace, and a plugin whose
dependency is not installed stays disabled, `Dependency "<name>" is
not installed`, so a dependency's folder and entry land in the same
change as the first export that declares it, or before. A plugin with
no `plugin.json` takes its `dependencies` in its entry here, by hand,
as the source's entry has them. After `claude plugin update`, a new
dependency installs on `/reload-plugins`, and the marketplace's
auto-update, off by default here until a user turns it on, installs it
itself (Claude Code docs, plugins/dependencies and plugins/install,
read 2026-11-18). Untested from this marketplace: read
`claude plugin list --json`'s `errors` in a throwaway
`CLAUDE_CONFIG_DIR` before announcing one.

## Checks

```bash
claude plugin validate .
for plugin in plugins/*/; do claude plugin validate "$plugin"; done
pre-commit run --all-files
```

- **Never pass `--strict` to `validate`**: it fails every warning,
  among them the one for a plugin with no `version`, which the root
  reports once per plugin.
- On the root, `validate` reads only `marketplace.json`, hence the loop.
  CI's loop runs under `shopt -s nullglob`, so with no `plugins/` it
  runs zero times instead of once on the literal pattern.
- `pre-commit install --install-hooks` wires three git hooks: gitleaks
  on the staged diff, and `identity-guard` on the commit, its message
  and the push. `identity-guard` runs the maintainer's own scanner from
  the Claude Code config folder and passes silently where that is
  absent, as on a CI runner.

## CI

`.github/workflows/ci.yml` has two jobs, `plugins` and `pre-commit`.

- `plugins` installs Claude Code from `.github/plugin-validate/`'s
  lockfile, pinned to the version the source repository's CI validates
  with; raise both together.
- `pre-commit` runs gitleaks as its own step over every commit, since
  the hook scans only the index, empty in CI, then every other hook.
  `GITLEAKS_VERSION` and `GITLEAKS_SHA256` move together, and with the
  `rev:` in `.pre-commit-config.yaml`.
- **`uses:` lines keep their tags; `.github/workflows/actions.lock`
  pins each to a commit.** After changing a `uses:` line, run
  `gh actions-lock` and commit the lockfile, or the job fails for want
  of an entry.

## Visibility

The repo is **public**, and its visibility is the owner's call: don't
change it. Keep any employer, client or account name out of every file,
commit message and pull request, and check before the push: a pushed
branch is readable at once, merged or not, and a later commit that
removes a name leaves it in the history.
