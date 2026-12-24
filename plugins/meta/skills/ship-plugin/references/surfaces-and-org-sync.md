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
| Agents, `agents/*.md` | ignored, except in a unified conversation (below) | loads | loads |
| Hooks, `hooks/hooks.json` | ignored, except in a unified conversation (below) | loads | loads |
| Remote MCP server, `http` or `sse`, fixed URL | listed under **Connectors** on the plugin's page; works once added or connected there | loads; connect it under **Connectors** on the plugin's page | loads |
| Local MCP server, a command the app starts, `.mcpb` included | ignored | loads when the session runs on the user's computer | loads |
| MCP server referencing `${user_config.*}` | ignored when the URL holds the reference | ignored when a referenced option has no default; never prompts | loads; may prompt (below) |
| Executables in a top-level `bin/` | refused | refused | loads |
| LSP servers, output styles, themes | ignored | ignored | loads |
| Workflows, `workflows/*.js` | no page says | no page says | loads, run as `/<plugin>:<meta.name>` |
| `settings`, a root `settings.json` or the manifest key | ignored | ignored | its `agent` key alone, deprecated (below) |

**Claude Code does not prompt for every unset `userConfig` option.**
Installing with `/plugin` or `/plugin install` opens the configuration
dialog only for an unset option marked `required` that has no `default`,
and enabling from the **Installed** tab for any unset one
(plugins/components, read 2026-12-09). The shell `claude plugin install`
never prompts (the same page).

**Claude Desktop can miss a command a marketplace entry defines by
name**, in a plugin with no `plugin.json` of its own: to keep it, ship it
as a file in the plugin's `commands/` folder
(claude.com cowork/changelog v18.19841.1, read 2026-12-05).

**Save a plugin's MCP file, such as `.mcp.json`, without a byte-order
mark.** Claude Desktop loads no connectors from a file that starts with
one, and the plugin's page names the file and says how to fix it; the
exception is a plugin an organization provisions in a third-party
deployment (claude.com cowork/changelog v18.35363.2, read 2026-12-05).
Claude Code can't load such a file either, and before 2.1.336 `/plugin`
showed no error for it
(Claude Code `CHANGELOG.md` 2.1.336, read 2026-12-05).

**A unified conversation is one in the new Claude experience, which
merges chat and Cowork** with no mode to choose, and is the exception to
chat ignoring agents and hooks (plugins/platform-support, read
2026-12-05). It is rolling out gradually to Pro, Max and Ultra plans on
web, desktop and mobile, and on Team and Enterprise plans is available
where **Chat and Cowork unified** is turned on. A Pro, Max or Ultra
account whose message box still shows **Chat** and **Cowork** options
does not have it yet, and one that has it can't switch back
(support.claude.com article 16761823, "Claude Cowork and chat are one
Claude", read 2026-12-05). The article names neither agents nor hooks,
and nothing here was run in such a conversation.

**A plugin's `agent` setting is deprecated**: 2.1.323 deprecated it,
warning at startup, in `claude plugin list` and in `claude plugin
validate`, and removed the `subagentStatusLine` setting (Claude Code
`CHANGELOG.md`, read 2026-11-14). Each form, a root `settings.json` or
the manifest's `settings` key, still ran the plugin's agent as the main
thread, its prompt and model (observed 2026-11-14, 2.1.325).
code.claude.com no longer documents the component, so a page that covers
it later wins. Build no new plugin on it: point users to their own
`agent` setting or `--agent`, as the warning does.

**The workflows row is code.claude.com's**, its `workflows` and
`plugins/manifest-reference` pages (read 2026-11-30): claude.com's
table has no workflows row, so what chat and Cowork do with one is
unknown, and a page that names it wins.

## Managed marketplaces

**A marketplace in managed `extraKnownMarketplaces` will auto-update by
default**, in a release on or after 2026-11-30: an entry opts out with
`"autoUpdate": false` (Claude Code `CHANGELOG.md`, 2.1.331, read
2026-11-30). Three code.claude.com pages read 2026-12-22 still name no
managed default: `plugins/loading` § "Which marketplaces and plugins
auto-update" and `plugins/install` give the default as off for most other
marketplaces, and `plugins/org` says a managed entry that leaves the field
unset keeps the user's toggle. So set `autoUpdate` on the entry rather
than rely on a default, and re-check those pages before telling an admin
what the default is. A `ref` pinned to a full commit SHA holds a managed
marketplace still either way (`SKILL.md` step 1).

**A marketplace managed settings declare replaces a user's of the same
name** and sets its plugins' options and secrets aside, which
`claude plugin restore-set-aside <plugin>@<marketplace>` restores, or
`--discard` deletes, from v2.1.321; the replacement waits while the
declared source or `installed_plugins.json` cannot be read
(plugins/cli-reference, plugins/troubleshooting, read 2026-11-21).

**Managed `allowManagedPermissionRulesOnly` makes Claude Code ignore the
`allowed-tools` field of a plugin's skills and commands**, unless the
plugin's source is exempt: the plugin still loads, and developers can get
permission prompts for tools it pre-approves. In v2.1.284 or later the
setting applies to that field in plugins from every source except these
(plugins/org, read 2026-12-05):

- **Marketplaces in managed settings**: declared in
  `extraKnownMarketplaces`, or matched by a `strictKnownMarketplaces`
  entry other than a `hostPattern` or `pathPattern` one; an embedding
  host's parent settings don't count.
- **The organization's claude.ai marketplaces**: one it added, or a
  default marketplace claude.ai hosts, while the developer is signed in
  to that organization, with or without an `extraKnownMarketplaces`
  entry. A marketplace of a member's own uploads doesn't count.
- **Anthropic's**: built-in plugins, and an official marketplace
  registered from Anthropic's GitHub organization with no `ref` or
  `path`; in cloud sessions, synced plugins claude.ai marks official too.
- **Session-only plugins**, such as `--plugin-dir`'s, which
  `disableSideloadFlags` blocks, apart from the Claude Desktop and
  `anthropic-skills` cases the `settings-reference` page's entry for the
  setting lists (plugins/org, read 2026-12-05).

To exempt your own marketplace's plugins, declare it in the managed
`extraKnownMarketplaces`. Where `/status` lists a skill from it as
ignored, check that the marketplace's entry meets the conditions for its
type, for example: a `github` entry in `strictKnownMarketplaces` has the
`path` the marketplace was added with, or both omit it; a marketplace
defined by the `settings` source has no `command` plugin entries, and
gives each `npm` entry a `registry` and a bare `package` name, with no
version, URL or `npm:` alias in it (plugins/org, read 2026-12-05).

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

In a terminal session, of two plugins sharing a manifest name, an
installed marketplace plugin or a `--plugin-dir` one wins over a
skills-directory one, and the `~/.claude/skills/` copy over the project's,
the loser named in a `/plugin` row. In the Desktop app, a plugin the
organization requires loads ahead of a same-named `--plugin-dir` or
skills-directory one (plugins/loading § "Name conflicts", read
2026-12-22).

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

Set up in **Organization settings**: **Add** on the **Plugins & skills**
page, or **Add plugins** on the **Plugins** page, then **Sync from
GitHub** or **Sync from GitLab** (plugins/org-sync, read 2026-12-05). It
reads the default branch through the organization's GitHub App or GitLab
token, so members need no access to the repository.

The repository must pass these, or the plugin is rejected:

- **Visibility**: on github.com and gitlab.com, private or internal.
- **Plugin sources**: `github`, `url`, `git-subdir`, or a relative path
  starting `./`. A bare name under `metadata.pluginRoot` is rejected as
  an unsupported source. Claude Desktop on 3P, the deployment that sends
  inference to a third-party provider, a gateway or the Claude API,
  applies the same rule from v19.9903.0, whichever the provider: in a
  marketplace that sets `metadata.pluginRoot`, a plugin stored in the
  marketplace loads only if its `source` starts with `./` and gives its
  full path from the marketplace's root
  (claude.com `third-party/claude-desktop/plugin-marketplaces` and
  `cowork/changelog`, read 2026-12-16). No page says a standard desktop
  install or Claude Code's own loader does the same, and the marketplace
  reference still documents bare names under `pluginRoot`
  (read 2026-12-15).
- **Private sources**: a github.com source sharing the marketplace
  repository's owner, a GitHub Enterprise source with the App installed,
  or a `url` or `git-subdir` source on the same GitLab host (on
  gitlab.com, under the same top-level group or user). Where that
  github.com owner is a personal account and the marketplace is added on
  or after 2026-12-10, the source must also be in the marketplace
  repository itself (plugins/org-sync, read 2026-12-09). Any other source
  must be public on github.com, gitlab.com or bitbucket.org. Keeping
  each plugin inside the marketplace repository, by relative path,
  avoids the question: the sync packages it.
- **No top-level `bin/`**: rejected with `Plugin contains a top-level
  bin/ directory`, by sync or upload; the rest of the marketplace syncs.
  Check by validating the plugin's own folder: on a marketplace root
  whose plugin sat in a subfolder with a file in `bin/`,
  `claude plugin validate --strict` passed, where on that folder it
  failed (observed 2026-12-05, 2.1.336).

**The organization's marketplace lists can refuse the repository**
(plugins/admin § "Restrict which marketplaces can be added", read
2026-12-09). No list is set by default. An Owner sets
`strictKnownMarketplaces`, the allowlist, `blockedMarketplaces`, the
blocklist, or both, under **Managed settings** in
**Organization settings > Claude Code**, a GitHub entry being
`{ "source": "github", "repo": "<owner>/<repo>" }`. claude.ai then checks
each Git repository added as a marketplace and refuses one the lists
don't permit, one on both lists included; **Sync from GitHub** or **Sync
from GitLab** names the repository and the list that refused it.

- Among what claude.ai does not check: Anthropic-built marketplaces,
  uploaded plugins, and a marketplace added before the lists were set or
  changed, which stays.
- A list in a computer's settings file does not reach claude.ai.
- Claude Code applies the same lists to its own marketplaces, the
  official one included: a plugin installed from one they don't permit
  stops loading.
- With Enterprise group configurations, put the lists in every one and in
  the catch-all.

When it syncs: on **Re-sync**, or **Check for updates** where the button
shows that instead (plugins/admin, read 2026-12-05), or on each push to
the default branch while **Sync automatically** is on, which needs the
repository webhook. Nothing syncs on a schedule, and tags are not read.

**The GitLab token** is a personal, group or project access token that
can read the marketplace project and any plugin source project on the
same host (plugins/org-sync, read 2026-12-09):

| To | Legacy token scope | Fine-grained token | Role, at least |
| --- | --- | --- | --- |
| sync | `read_api` | **Project: Read**, **Branch: Read**, **Repository: Read** | Reporter |
| also create the webhook | `api` | the above and **Webhook: Create and Delete** | Maintainer |

**With a token that can't create webhooks, automatic sync starts once the
webhook is added in GitLab** (the same page). Claude shows **Finish
webhook setup in GitLab** with a URL and a token, the token once. In the
project's **Settings > Webhooks**, paste it into **Secret token**, or
select **Generate signing token** and replace the generated value with
it, as the dialog names; turn on **Push events** and save. A lost token
means replacing the webhook: **Configure webhook** beside **Sync
automatically**, **Remove webhook**, **Configure webhook** again, **Enable
webhook**, then in GitLab delete the old webhook and add one with the new
URL and token.

**On Enterprise with security scanning on, a synced version reaches
members only once its scan passes, ends in a warning, or is allowed**
(plugins/scanning, read 2026-12-09). Each sync that brings in a new
version scans the plugin's skills and hooks, not its MCP servers.
Scanning is on by default for an Enterprise organization that had not
chosen before 2026-10-02, and does not apply under customer-managed
encryption keys, zero data retention or HIPAA configurations. A version
the organization had when scanning was turned on keeps working until an
upload, edit or sync replaces it.

| Result | Marked | Can members use it |
| --- | --- | --- |
| **Pass** | nothing | yes |
| **Warning** | **Caution** | yes |
| **Failed** | **Blocked** | no, unless the version is allowed |
| **Still scanning** | **In review**, usually 1–2 minutes | not yet |
| **Couldn't finish** | **Not reviewed** | no |

When a synced plugin's new version fails, members keep the previous
version if the plugin says it's still available; otherwise the plugin is
not available to them until a version passes, ends in a warning or is
allowed (plugins/scanning § "Scan results", read 2026-12-22). Don't count
on the previous one: the page doesn't say what makes a plugin say so. An
Owner, a Primary Owner, or a custom role with **Libraries** set to **Can
manage** allows one by **Allow anyway…**, or **Allow this update
anyway…**; some results can't be allowed.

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
  `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` set. With only
  `DISABLE_TELEMETRY` or `DO_NOT_TRACK` set, plugins can still sync from
  v2.1.341, though not with `ANTHROPIC_BASE_URL` also pointed at a host
  other than Anthropic's (plugins/loading, read 2026-12-09);
- it runs in bare mode or under `--safe-mode`;
- it starts with a `--setting-sources` list that leaves out `user`.

## Availability and its limits

Each plugin's **Default access**, labelled **Audience** in the table and
**Group access…** for a user group. A menu may read **Available** and
**Added by default**, the second label in their rows (plugins/admin,
read 2026-12-05):

| Setting | Members see | Can remove it |
| --- | --- | --- |
| **Not available** | nothing; hidden, can't be installed, unloaded even where installed; a Claude Tag add can still load (below) | not applicable |
| **Available to install**, or **Available** | it listed to find, and install if wanted | yes |
| **Installed by default**, or **Added by default** | it installed | can turn it off |
| **Required** | it installed and always on | no |

**A plugin an admin added in Claude Tag can still load when Claude works
in a Slack channel, even Not available** (plugins/admin, read
2026-12-05). A plugin in the organization's library on claude.ai is
available to Claude, not active: it takes effect only where added in
Claude Tag, and an add or removal applies to new threads only
(claude-tag/admins/add-connections § "Attach plugins", read 2026-12-05).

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
  **Version history**. Fix forward in the repository and **Re-sync** or
  **Check for updates**, with the plugin **Not available** meanwhile, and
  on Enterprise any group with its own setting too.
- **Availability applies to the whole plugin, not to one version**:
  setting it back from **Not available**, or giving more groups access,
  lets the members who gain access open its earlier versions, those
  added while it was hidden included (plugins/admin, read 2026-12-09).
- **No fix or revert removes a file, as every version is kept**: to take
  one out of every version, such as a leaked key, change the key or
  password first, since people may already have a copy, then delete the
  plugin and add it again (plugins/admin, read 2026-12-09, § "Remove a
  file or sensitive information from all versions"):
  - **Synced**: remove the plugin's entry from `marketplace.json` and
    sync; check it is gone from the **Inventory** tab or the **Plugins**
    page; add the fixed plugin back, sync again, and check its
    availability and any group settings. This purges claude.ai's
    versions alone: a Claude Code user who added the same repository by
    source reads `Plugin "<name>" not found in marketplace` while the
    entry is gone, and can lose the plugin where the marketplace sets
    `forceRemoveDeletedPlugins`. That key uninstalls at user scope, and at
    project and local scope only for the folder a session starts in; a
    plugin installed only through managed settings stays, and from v2.1.348
    so does one whose user's `github` or `git` marketplace source has a
    `path` other than `.claude-plugin/marketplace.json` (code.claude.com
    plugins/host-marketplace § "Rename or remove a plugin" and
    plugins/marketplace-reference, read 2026-12-22). Claude Desktop on 3P
    stops loading the plugin in the Claude tab too, from v19.28495.1, until
    it is listed again (claude.com `cowork/changelog` and
    `third-party/claude-desktop/plugin-marketplaces`, read 2026-12-22).
    The repository's
    history and every cached copy keep the file, so changing the key is all
    that reaches them.
  - **Synced, and alone in its marketplace**: removing its entry deletes
    nothing. Use the marketplace's delete option in **Marketplaces**,
    such as **Delete source**, then connect the fixed repository and set
    availability again. **First check the fixed repository passes as a
    fresh add**: the reconnect is one, held to the private-source rules
    and the marketplace lists above, where an add from before them
    stays; one they refuse leaves the plugin deleted with no way back,
    so fix that first, or take **Not deletable yet** below.
  - **Uploaded**: delete it from **Inventory** or **Plugins**, upload the
    fixed plugin, and set its availability and group settings again;
    until then it takes the marketplace's **Default access**.
  - **Not deletable yet**: set it **Not available** for everyone, groups
    with their own setting included, which hides it and deletes nothing.
- **Delete source** "permanently deletes every plugin in that
  marketplace for every member".
- **Both routes at once**: in a terminal session, a developer whose
  managed settings install the plugin and whose account syncs it gets the
  managed copy, and the synced copy reports as not loaded (plugins/loading
  § "Name conflicts", read 2026-12-22).
- **Two switches stop synced plugins loading in Claude Code.** Turning
  off the switch for plugins and skills stops it for the whole
  organization. **Policy**, which holds it, is a tab where
  **Organization settings** lists **Plugins & skills** or **Skills**,
  else a page under **Library**. `syncClaudeAiPlugins: false` in Claude
  Code managed settings stops only the sync into the command line and
  Desktop's **Code** tab, leaving plugins on in claude.ai and Cowork
  (plugins/admin, read 2026-12-05).
- **The organization switch reaches past Claude Code** (plugins/admin
  § "Turn plugins and skills off for everyone", read 2026-12-05):
  - in claude.ai, members can't add or use plugins and the
    organization's own skills are off, with a notice such as **Skills
    must be enabled in order to use plugins.**;
  - Cowork tasks on members' computers start without plugins, those a
    member added to Cowork included, and without synced skills;
  - Desktop's **Code** tab starts without synced plugins and skills,
    while plugins installed by Claude Code on that computer still load;
  - Claude Science stops getting the organization's plugins, and skills
    from claude.ai;
  - when a plugin stops loading, its hooks stop too,
    even for a plugin you set to **Required**.
- **Turning plugins and skills off can lose members' changes for good.**
  Claude Desktop "may remove the synced plugins and skills it saved on
  members' computers, along with any changes members made to them",
  required ones and members' own installs and uploads included; turning
  them back on downloads them again, "but the changes don't
  come back" (the same section).
