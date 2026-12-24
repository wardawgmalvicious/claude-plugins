# toolchain

Makes `jq` and `uv` available to the skills and hooks of the plugins
that list this one as a dependency, and checks that `gh` is installed
and signed in. **A copy you installed yourself always wins**: the
plugin fetches a tool only when it is missing from your `PATH`, and a
machine that already has both, with `gh` installed and signed in,
fetches and prints nothing. It also names a clone whose `pre-commit`
hooks are not installed (§ "A clone without its pre-commit hooks").
Signed in means `gh` holds a login: one GitHub no longer accepts passes
the check, and `gh auth login` renews it.

You rarely install it by name. A plugin that needs it, such as `git` or
`fabric`, lists it in `dependencies`, and Claude Code installs it with
that plugin from the marketplace. **A plugin you turn on from claude.ai
needs `toolchain` turned on there too**, or installed from the
marketplace (Claude Code docs, plugins/dependencies, read 2026-11-18).
To install it alone:

```bash
claude plugin install toolchain@<marketplace>
```

## Setting up a Windows machine

**[scripts/setup-windows.ps1](scripts/setup-windows.ps1) installs the
tools these plugins share, in order and for you alone**, with no admin;
`az`, which it does not install, stays the `fabric` plugin's own check.
In order:
Git for Windows first, since without Git Bash no plugin hook starts and
Claude Code has no Bash tool; then `gh` and its sign-in, with the
`project` scope the board skills' `gh project` needs and a default
sign-in lacks; then `pwsh` 7, `uv` and `jq`, and `pre-commit`. Bare, it
only reads: a row per tool, where it is found and at what version, then
the commands still owed, in order. It is written for Windows PowerShell
5.1, so it runs before `pwsh` exists:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File <folder>\setup-windows.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File <folder>\setup-windows.ps1 -Install
```

**Run `-Install` from a terminal outside Claude Code, not elevated**: it
refuses both. A `PATH` written from a session reaches no session already
running, and from the desktop app it may stay inside the app's package;
elevated, Git would install for all users. Then restart Claude Code and
the app or terminal it was started from. `gh auth login` prompts, so
`-Install` runs it only where a keyboard can answer, and lists it as
owed otherwise.

**Where the script is.** Once a plugin that needs this one is installed,
in your user folder under
`.claude\plugins\cache\<marketplace>\toolchain\<version>\scripts`, and
the session-start message names its full path once two or more tools are
owed. Before any plugin, as on a machine with no Git, download it from
this plugin's scripts folder in the marketplace's repository.

Where Group Policy sets PowerShell's execution policy, `-ExecutionPolicy
Bypass` cannot override it (about_Execution_Policies, read 2026-12-03):
a policy that turns scripts off, or allows only signed ones, or only
local ones for a downloaded copy, refuses it with `cannot be loaded`.
A policy stops it running, not its commands, which `Get-ToolState`
builds. **Run them by hand from a window outside Claude Code, not
elevated**, for the reasons `-Install` refuses both, one step at a time
and only where `<tool>.exe --version` prints no version or the step
says so: the `.exe` skips an extensionless wrapper script on `PATH`,
such as one written for Git Bash, which PowerShell cannot run. **After
each install, open a new window from the Start
menu and check `<tool>.exe --version` answers there before the next
step**, which needs the `PATH` the install wrote: a tab of a running
app, such as an editor's terminal, can keep the one it started with.
Without `winget`, install App Installer from the Microsoft Store first.

1. Git:
   `winget install --id Git.Git --exact --source winget --scope user`
2. gh:
   `winget install --id GitHub.cli --exact --source winget --scope user`.
   Where it answers that gh is already installed, run
   `winget uninstall --id GitHub.cli --exact` and then the install
   again, even if the uninstall finds no package (§ "When something is
   missing").
3. gh's sign-in, read by
   `gh.exe auth status --active --hostname github.com`. Where it does
   not say `Logged in to github.com`, run
   `gh.exe auth login --scopes project`; where it does, but its
   `Token scopes` line lacks `'project'`, run
   `gh.exe auth refresh --scopes project`. With no `Token scopes` line,
   as for a fine-grained token, nothing is owed: a refresh would replace
   it with a broad one. Where GitHub cannot be reached, through a proxy
   or TLS failure, signing in again fails too.
4. pwsh 7:
   `winget install --id Microsoft.PowerShell --exact --source winget --installer-type msix`
5. uv: `winget install --id astral-sh.uv --exact --source winget`
6. jq: `winget install --id jqlang.jq --exact --source winget`
7. pre-commit: `uv tool install pre-commit`, then `uv tool update-shell`.

Then restart Claude Code, and the app or terminal it was started from:
neither sees a `PATH` written after it started. On macOS and Linux,
the `jq`, `uv` and `gh` install lines are in § "When something is
missing", and `pre-commit`'s in § "A clone without its pre-commit
hooks".

## What it fetches, and from where

At each session start, a `SessionStart` hook checks each tool:

| Tool | Version | Source |
| --- | --- | --- |
| `jq` | 1.8.2 | `https://github.com/jqlang/jq/releases/download/jq-1.8.2/` |
| `uv` and `uvx` | 0.13.7 | `https://github.com/astral-sh/uv/releases/download/0.13.7/` |

[hooks/tools.lock](hooks/tools.lock) pins each platform's file, from
the release itself, with its SHA-256 taken from the release's published
sums. A download whose SHA-256 differs is deleted, as is one that will
not run `--version`, and you see the install line instead. Builds exist
for Linux, macOS and Windows on x86_64 and arm64.

`gh` is never fetched: it needs you to sign in, so the plugin only
names its install line, or `gh auth login`. `pwsh` is not checked here;
on Windows the setup script above lists it.
Nor is `az` here: plugins that never call it depend on this one too,
`git` among them, so the `fabric` plugin, whose skills do, checks it
with a session-start hook of its own (2026-11-20).

## Where it saves them

In the plugin's own data folder, `${CLAUDE_PLUGIN_DATA}/bin/`: under
`~/.claude`, `plugins/data/toolchain-<marketplace>/bin/`, which Claude Code
keeps across plugin updates and **deletes when you uninstall the
plugin**. Nothing is written anywhere else, and nothing is added to your
shell's `PATH` outside Claude Code. Uninstalling a plugin that pulled
this one in leaves it installed: `claude plugin prune` removes it then.

## Where the tools reach

- **The Bash tool**: the hook appends the folder to `PATH` through
  `CLAUDE_ENV_FILE`, for every Bash command in the session.
- **Not the PowerShell tool**, on any OS: the line holds an unescaped
  `$PATH`, so Claude Code passes PowerShell none of the file's
  variables, and on Windows none holding a `/` or `\` either (hooks
  docs, read 2026-12-01). The session message names the install line
  for a copy that works everywhere.
- **Not other plugins' hooks, nor hooks in your settings**, which do
  not see that `PATH` (observed on Claude Code 2.1.327, 2026-11-18). A
  dependent's hook looks in the folder itself, as the next section says.
- **Not an MCP server**, its command or its `headersHelper`, which run
  with the environment Claude Code started with: in probes, a
  `--mcp-config` server's helper ran twice before a hook that put a
  folder on `PATH` this way and twice after, and a stdio server's
  command once before and once after, and none of them found the
  folder, where the Bash tool did (Claude Code 2.1.333, 2026-12-01; the
  stdio probe on Windows). A `.mcp.json` server, unprobed, runs the
  same way by the MCP docs, so a repo whose server runs `uv` needs it
  on your own `PATH`: list `uv` among its prerequisites, with the
  install line below. The session message says so where the project's
  `.mcp.json` runs the tool, as the next section says.

## When something is missing

The hook stays silent while every tool is present, on your `PATH` or
fetched before, unless the project's MCP servers need one (below).
Otherwise it shows one message at session start, saying what it fetched
or what is missing and how to install it, and tells Claude the same, so
a skill whose script fails says why:

| Tool | Windows | macOS | Linux |
| --- | --- | --- | --- |
| `jq` | `winget install jqlang.jq` | `brew install jq` | `sudo apt install jq`, or your package manager's |
| `uv` | `winget install astral-sh.uv` | `brew install uv` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| `gh` | `winget install --id GitHub.cli --exact --scope user` | `brew install gh` | [cli/cli's install page](https://github.com/cli/cli#installation) |

**On Windows, with two or more lines owed**, an install or a sign-in
each, the message ends on one more naming the setup script by its full
path, with `-Install` (§ "Setting up a Windows machine"). Each tool's
own line stays, since it says what was fetched and why.

**A fetch's message says only the Bash tool finds the copy**, on every
OS: MCP servers, other hooks and the PowerShell tool do not, so it names
the install line above for a copy that works everywhere. **A later
session reusing the copy speaks only where the project's `.mcp.json`
runs the tool**, as a server's command or argument or in its
`headersHelper`, and nothing on Claude Code's own `PATH` answers for it:
that server will not connect in any session until you install the
tool, so the message names the file each session. Servers at user scope
or from a plugin are not read.

**On Windows, `gh`'s line installs it for you alone**, from winget's
zip, which needs no admin; without `--scope user` winget picks a
machine-wide installer, which does (2026-11-30). **Where that install
is there but off your `PATH`**, its link deleted by an upgrade, the
message names `winget uninstall --id GitHub.cli --exact`, then the
install line, since an install alone answers that it is already
installed and changes nothing. Your `gh` sign-ins survive the uninstall.

The hook never blocks a session, and every failure, a download blocked
by a proxy included, ends at that message. It needs `bash`, `curl` or
`wget`, and `sha256sum` or `shasum`, all of which Git for Windows ships,
plus one tool to unpack `uv`: `tar` on Linux and macOS, and on Windows
the `tar.exe` in Windows' own `System32` folder. Where that is missing
or fails it tries `unzip`, which Git for Windows v2.56.1(2) does not
ship (2026-12-22). On
Windows without Git for Windows the hook cannot start, since Claude Code
runs it in PowerShell, where `sh` is not found: **the plugin then
provides nothing**, fetching no tool and naming none missing, and Claude
Code shows a `hook error` notice each session: run the setup script,
which installs Git first. A PowerShell copy of the
hook could name what is missing, but not put a fetched tool on `PATH`:
a hook run in PowerShell cannot write `CLAUDE_ENV_FILE`, and without
Git Bash Claude Code registers no Bash tool for its `PATH` to reach
(hooks docs, read 2026-11-30). **Nor does a PowerShell entry name the
setup script** where no Git Bash is found: it would start PowerShell at
every session on every Windows machine to help a machine's first
sessions only, which the `hook error` notice and this section already
reach (declined 2026-12-03).

## A clone without its pre-commit hooks

**Where the project's root holds `.pre-commit-config.yaml` and the
clone lacks any of the git hooks `pre-commit install` installs for it,
the session-start message says so**,
since once a repo carries the config every clone owes the install, and
until then a missing hook's stage runs only where CI names it, which a
plain `pre-commit run --all-files` does for `pre-commit` alone. It
names:

```bash
pre-commit install --install-hooks
```

with a `-t <type>` for each missing type, such as
`-t pre-push -t commit-msg`, where any but `pre-commit` is missing, as
`pre-commit` before 2.18.0 ignores `default_install_hook_types` and
installs the `pre-commit` hook alone (its changelog, read 2026-12-04).

Where `pre-commit` is not on your `PATH` either, it names
`uv tool install pre-commit` first, and `uv tool update-shell` where uv
warns that its tool folder is not on `PATH` (uv's docs, concepts/tools,
read 2026-12-03); until a new session finds `pre-commit`, run it by its
full path in `uv tool dir --bin`. Once installed, the hook runs by the
Python `pre-commit` was installed with, so it checks each commit with
`pre-commit` off `PATH` too. On Windows that line counts toward the
setup script's closing line, as the script installs `pre-commit`.

Those hooks are the types the config's `default_install_hook_types`
lists, or `pre-commit` where it lists none, and only every one of them
in place keeps the message away: a config that installs only `pre-push`
never gets a `pre-commit` hook, and a clone made before the config
added `pre-push` holds `pre-commit` alone. Every listed type in the
hooks folder is the only way to quiet it: a clone that skips one on
purpose, by `pre-commit install -t pre-commit`, hears it each session.
An explicit `[]` installs nothing, so nothing is owed. A type other
than `pre-commit` counts in `.git/hooks` only where `pre-commit`
wrote it, as `git lfs install` writes a `pre-push` hook of its own. In
a project with the config, the check runs `git` once, to read
`core.hooksPath`, as git runs no hook from `.git/hooks` while that is
set. Unset, the hooks folder is `.git/hooks`, and a linked worktree's
hooks, in the main clone's `.git`, count as its own. Set,
`pre-commit install` refuses to run, so a hook there counts, whoever
wrote it, where it names `pre-commit` outside a comment: one that never
does, such as `git lfs`'s own, or a husky stub whatever the script it
hands to runs, is named. Every
listed type in that folder keeps the message away; one missing makes it
name the setting instead, its install line with a `-t` for every listed
type, as `.git/hooks` takes over once the setting is unset.
Whether to unset it is the repo's call.

## Turning the downloads off

Set **Fetch missing tools** off in `/config`, or from your shell:

```bash
printf '{"fetch":"false"}' | claude plugin configure toolchain@<marketplace> --values-stdin
```

The hook then fetches nothing and names each missing tool's install
line. An unset option counts as on.

## For a plugin that needs these tools

List it in `dependencies`, in `plugin.json` or the marketplace entry,
naming its marketplace, the `name` in the `marketplace.json` this
plugin is installed from:

```json
"dependencies": [
  { "name": "toolchain", "marketplace": "<marketplace>" }
]
```

**Name the marketplace even when it is your plugin's own.** A plugin
turned on from claude.ai loads as `<name>@synced`, with no marketplace,
and Claude Code counts its dependency as met by a claude.ai plugin of
the same name only when the entry names a marketplace. A bare
`"toolchain"` names none: it resolves in the declaring plugin's own
marketplace, which a synced plugin lacks (Claude Code docs,
plugins/dependencies, read 2026-11-18). From a marketplace install, the
bare name, `"toolchain@<marketplace>"` and the form above each
installed `toolchain` with `fabric` (a throwaway config, 2.1.327,
2026-11-18). A plugin in another marketplace also needs that
marketplace's `marketplace.json` to list `<marketplace>` in
`allowCrossMarketplaceDependenciesOn`, unless `toolchain` is already
installed and enabled at the same scope.

A skill's commands then find the tools on `PATH`. A hook does not: look
for the tool on `PATH`, then
in `<your data folder>/../toolchain-*/bin/`, and run it there by its
full path, as the `fabric` plugin's
[edit gate](../fabric/hooks/fabric-edit-gate.sh) does. A `C:/` path
globs as it is, but its colon splits a `PATH` entry.

**Adding the dependency to an installed plugin disables it** until
toolchain is installed beside it: `claude plugin list` reads
`Dependency "toolchain@<marketplace>" is not installed`, and
`claude plugin install toolchain@<marketplace>` clears it. A fresh
install of the dependent installs toolchain with it, `(+ 1 dependency:
toolchain)` (both seen in a throwaway config, 2.1.327, 2026-11-18).
