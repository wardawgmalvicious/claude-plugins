# Surfaces and organization sync

What each surface loads from one plugin folder, what an organization
sync demands of the repository, and the detail of two of `SKILL.md`
step 1's routes, managed settings and the skills directory, each section
under its own read date. Read 2026-10-22 from claude.com's
`plugins/platform-support`, `plugins/org-sync`, `plugins/admin` and
`plugins/org-rollout`. Nothing here was run in chat or Cowork.

## What each surface loads

Chat is claude.ai on the web, desktop and mobile; Cowork is Cowork tasks
in the desktop app; Claude Code is the terminal, the IDE extensions and
the desktop app's Code tab. "Ignored" skips the component; "refused"
rejects the whole plugin.

| Component | Chat | Cowork | Claude Code |
| --- | --- | --- | --- |
| Skills, `skills/<name>/SKILL.md` | loads | loads | loads |
| Commands, `commands/*.md` | loads as a skill | loads, run as `/plugin-name:command` | loads |
| Agents, `agents/*.md` | ignored | loads | loads |
| Hooks, `hooks/hooks.json` | ignored | loads | loads |
| Remote MCP server, `http` or `sse`, fixed URL | listed on the plugin's **Connectors** tab; works once connected there | loads; connect it on that tab | loads |
| Local MCP server, a command the app starts, `.mcpb` included | ignored | loads when the session runs on the user's computer | loads |
| MCP server referencing `${user_config.*}` | ignored when the URL holds the reference | ignored when a referenced option has no default; never prompts | loads and prompts |
| Executables in a top-level `bin/` | refused | refused | loads |
| LSP servers, output styles, themes | ignored | ignored | loads |
| Workflows, `workflows/*.js` | no page says | no page says | loads, run as `/<plugin>:<meta.name>` |
| `settings`, a root `settings.json` or the manifest key | ignored | ignored | its `agent` key alone, deprecated (Claude Code `CHANGELOG.md`, read 2026-11-14); `SKILL.md` step 3 |

**The hooks row's Chat cell is claude.com's, and may be stale on
macOS**: Claude Desktop v7.37095.0 (2026-11-24) "changed how plugin
hooks run on macOS in Cowork and Chat" and lets some hooks block what
they did not before (Claude Desktop release notes, read 2026-11-30),
which implies Chat runs hooks there, while `plugins/platform-support`
still read "Ignored" for Chat that day. The cell stays until the page
changes; whether Chat runs hooks on Windows or the web is unknown, and
nothing here was run in Chat.

**The workflows row is code.claude.com's**, its `workflows` and
`plugins/manifest-reference` pages (read 2026-11-30): claude.com's
table has no workflows row, so what chat and Cowork do with one is
unknown, and a page that names it wins.

## Managed marketplaces

**A marketplace in managed `extraKnownMarketplaces` will auto-update by
default**, in a release on or after 2026-11-30: an entry opts out with
`"autoUpdate": false` (Claude Code `CHANGELOG.md`, 2.1.331, read
2026-11-30). No release through 2.1.332 named it as shipped, and
code.claude.com's `plugins/loading` § "Which marketplaces and plugins
auto-update" still listed no managed default that day, giving the default
as off for any marketplace it does not name, so re-check both before
telling an admin what the default is. A `ref` pinned to a full commit SHA
holds a managed marketplace still either way (`SKILL.md` step 1).

**A marketplace managed settings declare replaces a user's of the same
name** and sets its plugins' options and secrets aside, which
`claude plugin restore-set-aside <plugin>@<marketplace>` restores, or
`--discard` deletes, from v2.1.321; the replacement waits while the
declared source or `installed_plugins.json` cannot be read
(plugins/cli-reference, plugins/troubleshooting, read 2026-11-21).

## Skills-directory plugins

**A folder holding `.claude-plugin/plugin.json` under
`~/.claude/skills/` or a project's `.claude/skills/` is a plugin**,
`<name>@skills-dir` by its manifest's `name`, enabled by the manifest's
`defaultEnabled` unless a settings file sets that id. It loads in place,
never copied, at session start or `/reload-plugins`. So nothing installs
it, and no dependency install runs, an inference: that install runs only
into a copied version directory (plugins/loading, read 2026-11-30).
`claude plugin init <name>` scaffolds one at `~/.claude/skills/<name>/`,
loaded from the next session, and has no flag for another place;
`claude plugin list --json` gives its `version` as the manifest's, or
`unknown` when it declares none, and its `scope` as `user` or `project`
(plugins/cli-reference, read 2026-11-30).

A project's copy is how a repository shares a plugin with no
`enabledPlugins` entry and no install, and it loads only (plugins/loading,
read 2026-11-30):

- **After the folder's trust check**, the one project allow rules
  take: trusting a parent folder or running with `-p` isn't enough.
- **With fewer components.** Its MCP servers take a project
  `.mcp.json`'s per-server approval; one declared as an MCP bundle, a
  `.mcpb` or `.dxt` file, or from a file outside the plugin is skipped;
  its background monitors do not load.
- **From the session's primary working directory's `.claude/skills/`**,
  with no parent search, so a session started in a subdirectory misses
  a plugin at the repository root: start at the root, or `/cd` there
  from v2.1.246. From the desktop app in a worktree, the main checkout's
  copy loads, not the worktree's.

None of these limits applies to a copy under `~/.claude/skills/`. Both
copies are skipped, with no plugin and no error in `/plugin` or
`claude plugin list`, while managed settings hold any
`strictPluginOnlyCustomization` lock, a `strictKnownMarketplaces`
allowlist without `{ "source": "skills-dir" }`, or a
`blockedMarketplaces` list naming that source; a `SKILL.md` at the
folder's root still loads as a plain skill unless skills are locked.
`/status` lists `Enterprise managed settings` on its `Setting sources`
line where that can be the cause, and a marketplace the organization
allows, or `--plugin-dir` for one session where that flag is still on,
loads the whole plugin (plugins/loading, read 2026-11-30).

Of two plugins sharing a manifest name, an installed marketplace plugin
or a `--plugin-dir` one wins over a skills-directory one, and the
`~/.claude/skills/` copy over the project's, the loser named in a
`/plugin` row (plugins/loading, read 2026-11-30).

## Where installs live

- **Chat and Cowork read plugins from the claude.ai account**, for the
  organization the user is in; Claude Code reads them from the machine,
  at user, project or local scope.
- **An account install travels to Claude Code** as a synced plugin at the
  next session start; a command-line install stays on that machine.
- **An Anthropic-hosted cloud session gets the account's plugins and
  those its server-managed settings install**: synced plugins download
  as it starts, while a plugin installed on a machine, or a marketplace
  a repository declares in `extraKnownMarketplaces`, never reaches it.
  A self-hosted environment also takes a repository's `enabledPlugins`
  and `extraKnownMarketplaces` outside a project thread. It withholds
  account plugins and server-managed settings from a session that sends
  its model requests to Bedrock or Agent Platform, and a Claude Tag
  session gets no server-managed settings either, only the runner
  image's managed file (plugins/loading, plugins/install, plugins/org,
  cloud-environments, read 2026-12-01;
  self-hosted-environments-configuration, managed-settings, read
  2026-12-04). A client repo's project thread loaded the organization's
  two synced plugins and none of the four its settings enabled
  (observed 2026-12-01).
- **Account limits**: 25 marketplaces a user adds, per organization; each
  plugin up to 5,000 files and 200 MB. Claude Code has no account limits.
- **A marketplace a user adds on claude.ai** may be on GitHub or GitHub
  Enterprise, or a public GitLab or Bitbucket repository; Claude Code
  takes any git repository, URL or local path.

## Organization sync

Set up in **Organization settings > Plugins & skills**, **Add**, then
**Sync from GitHub** or **Sync from GitLab**. It reads the default
branch through the organization's GitHub App or GitLab token, so members
need no access to the repository.

The repository must pass these, or the plugin is rejected:

- **Visibility**: on github.com and gitlab.com, private or internal.
- **Plugin sources**: `github`, `url`, `git-subdir`, or a relative path
  starting `./`. A bare name under `metadata.pluginRoot` is rejected as
  an unsupported source.
- **Private sources**: a github.com source sharing the marketplace
  repository's owner, a GitHub Enterprise source with the App installed,
  or a `url` or `git-subdir` source on the same GitLab host (on
  gitlab.com, under the same top-level group or user). Any other source
  must be public on github.com, gitlab.com or bitbucket.org. Keeping
  each plugin inside the marketplace repository, by relative path,
  avoids the question: the sync packages it.
- **No top-level `bin/`**: rejected with `Plugin contains a top-level
  bin/ directory`, by sync or upload; the rest of the marketplace syncs.

When it syncs: on **Re-sync**, or on each push to the default branch
while **Sync automatically** is on, which needs the repository webhook.
Nothing syncs on a schedule, and tags are not read.

In Claude Code a change arrives as each `<name>@synced` plugin syncs at
the next session start, or, for a plugin installed from the marketplace
added by `claude plugin marketplace add --claudeai <name>` (2.1.273 or
later, registered under a name starting `claudeai-`), by auto-update,
on by default for such a marketplace and off for one added by source
(plugins/install, read 2026-11-06).

**A signed-in terminal session can still get no synced plugin.** Claude
Code neither downloads nor loads one, even after `/login`, in a session
where (plugins/loading, read 2026-11-30):

- `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN` or an `apiKeyHelper`
  script supplies the credential in place of the claude.ai sign-in;
- feature flags are not fetched from Anthropic, as with
  `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` set;
- it runs in bare mode or under `--safe-mode`;
- it starts with a `--setting-sources` list that leaves out `user`.

## Availability and its limits

Each plugin's **Default access**, labelled **Distribution**, **Audience**
or **Group access…** elsewhere in the admin pages:

| Setting | Members see | Can remove it |
| --- | --- | --- |
| **Not available** | nothing; hidden and unloaded, even where installed | not applicable |
| **Available to install** | it under **Discover** | yes |
| **Installed by default** | it installed | can turn it off |
| **Required** | it installed and always on | no |

**Claude Code keeps a Required plugin on too**: it loads even where the
member disabled it earlier, `claude plugin disable` refuses with `Plugin
"<name>@synced" is required by your organization and can't be disabled
here. Contact your admin to change it.`, and `claude plugin list` marks
it `required by your org` (plugins/loading, read 2026-11-30).

- **A marketplace has its own Default access**, in its page's
  **Default settings** section: the level of every plugin from it that
  has no setting of its own, plugins added to it later included, so a
  plugin pushed to a synced marketplace arrives at that level. For
  Anthropic's directory the choices are **Not available** and
  **Available to install** only (admin, read 2026-11-07).
- **Availability adds no connector.** For a plugin installed by default
  or required, an Owner also adds its connector in **Organization
  settings > Connectors**, and members connect with their own accounts.
- **A synced item cannot be reverted**; an uploaded one can, from
  **Version history**. Fix forward in the repository and **Re-sync**,
  with the plugin **Not available** meanwhile, and on Enterprise any
  group with its own setting too.
- **Delete source** "permanently deletes every plugin in that
  marketplace for every member".
- **Both routes at once**: a developer whose managed settings install the
  plugin and whose account syncs it gets the managed copy, and the synced
  copy reports as not loaded.
- **Two switches stop synced plugins loading in Claude Code.** Turning
  **Skills** off in **Organization settings > Plugins & skills >
  Policy** stops it for the whole organization, and turns off plugins
  and the organization's own skills in claude.ai too: members read
  **Skills must be enabled in order to use plugins.** on **Customize >
  Plugins**. `syncClaudeAiPlugins: false` in Claude Code managed
  settings stops only the sync into Claude Code, leaving plugins on in
  claude.ai and Cowork (admin, read 2026-11-07).
