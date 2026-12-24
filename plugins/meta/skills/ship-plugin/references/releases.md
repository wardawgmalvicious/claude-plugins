# Releases, versions, tags and `engines`

Mostly the detail of `SKILL.md` step 4's `engines` bullet: the value,
the clients that reject it, what `claude plugin validate` says of it,
and how a client outside the newest release's range gets an earlier
one. The first section is what moves a computed version, and the last a
plugin that stays old in the desktop app. Each section names the
code.claude.com pages it was read from, or the calls that measured it,
and when.

## What moves a version computed from a commit SHA

plugins/loading § "How Claude Code computes the version" gives a
relative path "The commit SHA of the installed directory", which reads
as the folder's last commit. It is the marketplace repository's `HEAD`
(measured 2026-12-09, plugins/loading). On 2.1.341, with the
marketplace added by git URL and no `version` set unless a row says so:

| Change committed | `claude plugin update` |
| --- | --- |
| a file outside every plugin, relative path | new version |
| the entry's `description` alone, relative path | new version |
| the entry gains `dependencies`, relative path | new version, `(+ 1 dependency: dep)` |
| the entry's `description` alone, `git-subdir` from another repository | `already at the latest version` |
| a file outside the subdirectory, in that other repository | new version, the path hash unchanged |
| the entry gains `dependencies`, its `version` unchanged | `already at the latest version (1.0.0)` |
| then the entry's `version` bumped | new version, `(+ 1 dependency: dep)` |

The unbumped row also printed `Some of the marketplace's changes to
"rel" aren't applied. They arrive with the next version. To take them
now, if you trust them, uninstall and reinstall.` The calls, in
`SKILL.md` step 6's throwaway `CLAUDE_CONFIG_DIR`, after each commit:

```bash
CLAUDE_CONFIG_DIR=<scratch>/config claude plugin marketplace update <marketplace>
CLAUDE_CONFIG_DIR=<scratch>/config claude plugin update <plugin>@<marketplace>
CLAUDE_CONFIG_DIR=<scratch>/config claude plugin list
```

## The value and the clients that reject it

`engines` is an object holding a semver range under the `claude-code`
key, as `"engines": { "claude-code": ">=2.1.400" }`, in `plugin.json`
or a marketplace entry, and needs Claude Code v2.1.323 or later. **v2.0.15
to v2.1.75 reject it**: a `plugin.json` holding it fails,
`Unrecognized key`, and one entry holding it fails the whole
`marketplace.json`, so omit it while those clients matter
(plugins/manifest-reference, plugins/marketplace-reference, read
2026-11-21).

`claude plugin validate` errors on a value that is no range,
`Must be a version range such as ">=2.1.0"`, and on a marketplace
entry warns on an `engines` that is no object; the value is then
ignored at load (plugins/marketplace-reference,
plugins/troubleshooting, read 2026-11-21).

## An earlier compatible release

A user whose Claude Code is outside the newest release's range, on
v2.1.323 or later, gets an earlier release that supports their version
when they install from the marketplace or update from a lower version,
if the author tagged one (plugins/publish § "Offer an earlier
compatible release", read 2026-12-05). For a `github`, `url`,
`git-subdir` or relative-path source, the page sets six conditions:

- **Tag each release**: set `version` in `plugin.json`, then push its
  `<name>--v<version>` tag to the repository that hosts the plugin,
  the tags a dependent's range resolves against. To tag a past release,
  check out its commit first.
- **Keep a compatible release among the five highest tags**: Claude
  Code tries up to five, highest first, skipping pre-release versions
  and tags at or above the out-of-range release's version, so raise
  `version` whenever the range changes.
- **Match the names**: the entry's `name` equals `plugin.json`'s, as
  tags are looked up by the entry's name.
- **Leave `engines` out of the entry**: set the range in `plugin.json`.
  Claude Code applies the entry's range to an earlier release that sets
  none, which can exclude the very users it is for.
- **Leave the source unpinned**: no `ref` or `sha`. For a relative
  path, users add the marketplace's git repository with no ref such as
  `#stable`.
- **Users with no GitHub SSH key**: for a source written `owner/repo`,
  or a relative path in a marketplace added that way, they set
  `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1`, so the tag lookup uses HTTPS.

A dependency resolves the same way: where the highest tag in a
dependent's range does not support the user's Claude Code version, the
user can get an earlier release that satisfies the range
(plugins/dependencies, read 2026-12-05).

To test it, the page's four steps:

1. Install a Claude Code version, v2.1.323 or later, that the earlier
   release supports and the newest does not.
2. Add the marketplace from its git host.
3. With the plugin not yet installed, run
   `claude plugin install <plugin>@<marketplace>` in a shell.
4. Look for text such as
   `Installed 1.4.0, the newest that works on your version`.

Install it in `SKILL.md` step 6's throwaway `CLAUDE_CONFIG_DIR`, never
the user's own config. Nothing here was run on this machine.

## A plugin that stays old in the desktop app

A plugin installed from a marketplace can stay at an old version in the
desktop app. Where it is not on the user's claude.ai account
(plugins/loading § "Synced plugins"), update it from a terminal
(plugins/troubleshooting § "A plugin doesn't update in the desktop
app", read 2026-12-22):

1. Open a terminal in the session's folder. For an SSH session, open one
   on the SSH host and another on the user's computer, since the plugin
   can be on either.
2. In each, install Claude Code if the machine has no `claude` command,
   then run `claude plugin list` for the plugin's name and scopes.
3. In each terminal whose list shows the plugin, update it once for each
   scope, as `claude plugin update <plugin>@<marketplace> --scope
   project`.
4. Start a new session in the desktop app to load the new version.

For automatic updates in local sessions, check which marketplaces and
plugins auto-update (plugins/loading § "Which marketplaces and plugins
auto-update"). Settings errors stop auto-update there: run `claude
doctor` in a terminal in the session's folder to find them. After
changing auto-update or settings, quit and reopen the desktop app (the
same troubleshooting section). Nothing here was run on this machine.
