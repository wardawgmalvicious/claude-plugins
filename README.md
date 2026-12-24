# claude-plugins

A [Claude Code plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces)
of skills for Microsoft Fabric, Power BI, git and GitHub work, and
Godot games. The
marketplace is named `wardawgmalvicious`, so each plugin installs as
`<plugin>@wardawgmalvicious`. Most of these skills were written on
Windows and say so where a step is Windows-only.

## Install

Add the marketplace once, in Claude Code:

```text
/plugin marketplace add wardawgmalvicious/claude-plugins
```

Then install a plugin by its name in the table below:

```text
/plugin install <plugin>@wardawgmalvicious
```

The same commands run from a shell as `claude plugin marketplace add …`
and `claude plugin install …`. Plugins carry no version, so an install
tracks this repo's commits, and `/plugin marketplace update wardawgmalvicious`
fetches the latest.

## Plugins

| Plugin | What it covers | Platforms | Install |
| --- | --- | --- | --- |
| `fabric` | Microsoft Fabric and Power BI items, laying out or auditing an environment, sizing, paying for and rescuing a capacity, the REST API and `fab` CLI, deployment, security and governance; an agent and a hook load an item's skill before it is edited | Claude Code | `/plugin install fabric@wardawgmalvicious` |
| `azure-core` | Azure identity and access: picking the identity and role for a resource, or finding why one is refused; Azure Policy definitions, initiatives, assignments and exemptions as Bicep, and reading their compliance; read-only KQL against a Log Analytics workspace by `az rest` | Claude Code | `/plugin install azure-core@wardawgmalvicious` |
| `azure-web` | Hosting on Azure's `Microsoft.Web` provider: a Linux web app on an App Service plan from Bicep, with its deploy baseline, a second instance, a health check and its alert, a custom domain's managed certificate and Key Vault references; HTTP functions on a Flex Consumption plan on Node.js, their limits, package and deploy; role grants and log queries are `azure-core`'s | Claude Code | `/plugin install azure-web@wardawgmalvicious` |
| `entra` | Microsoft Entra through Microsoft Graph: auditing the user attributes and reporting lines Org Explorer and dynamic groups read, groups and their membership rules kept as files, tenant settings under version control by Tenant Configuration Management, joiners and leavers | Claude Code | `/plugin install entra@wardawgmalvicious` |
| `git` | Logical commits, code review, landing a branch through a pull request, pruning branches | Claude Code | `/plugin install git@wardawgmalvicious` |
| `github` | Auditing a repo's settings and community files, a Projects board for issues, a GitHub Actions deploy job's OIDC identity to Azure, its deployment environments and approving a deployment waiting on them, recreating a repo after a pushed leak | Claude Code | `/plugin install github@wardawgmalvicious` |
| `github-issues` | A repository's backlog as issues on a GitHub Projects board: filing an issue as a brief, moving, blocking or unblocking its card, working it from the claim to the branch landed, grouping issues under parents, ordering a set of issues for work, a rundown of what is pending, a sweep of the board for stale cards, and a lead session that lands every branch; it needs a board from `github`'s `provision-board` | Claude Code | `/plugin install github-issues@wardawgmalvicious` |
| `meta` | Claude Code itself: agent setup audits, a repo's architecture diagram, finding past sessions, user-scope `CLAUDE.md`, session cost, instruction placement, shipping plugins, testing a skill in claude.ai's chat | Claude Code | `/plugin install meta@wardawgmalvicious` |
| `mcp` | A hosted MCP server that claude.ai and Claude Code reach as a custom connector over Streamable HTTP: who issues the OAuth token, enforcement at the server, protocol-level tests, deploying and rolling out an organization connector | Claude Code | `/plugin install mcp@wardawgmalvicious` |
| `paycor` | Paycor's Public API on the read path: a backend's sign-in by an admin's activation per legal entity, the token refresh and its yearly deadlines, scopes and Data Access, paging at 100 or 200 records a page, where a sync finds a manager, title, department and custom fields and the events that mark a leaver or a transfer, time card punches and hours and how far back they read, the rate limit, retries, and keeping personal data out of output | Claude Code | `/plugin install paycor@wardawgmalvicious` |
| `essentials` | Your claude.ai Instructions for Claude block, a classic Project's instructions and a coordinator Project's | claude.ai chat, Cowork, Claude Code | `/plugin install essentials@wardawgmalvicious` |
| `admin` | A claude.ai organization's Organization instructions, for its Owners | claude.ai chat, Cowork, Claude Code | `/plugin install admin@wardawgmalvicious` |
| `game-dev` | Godot 4 games from files and the command line on Windows: a pinned editor, static typing, hand-edited scenes, pixel art, headless runs and export, Steam through GodotSteam | Claude Code | `/plugin install game-dev@wardawgmalvicious` |
| `toolchain` | The `jq` and `uv` other plugins run, fetched pinned and checksum-checked into its own data folder when missing, and a check that `gh` is signed in; `fabric`, `entra`, `git`, `github` and `github-issues` install it as a dependency, [see its README](plugins/toolchain/README.md) | Claude Code | `/plugin install toolchain@wardawgmalvicious` |
| `bash-lsp` | Bash language server for `.sh` files; [install the server first](plugins/bash-lsp/README.md) | Claude Code | `/plugin install bash-lsp@wardawgmalvicious` |
| `yaml-lsp` | YAML language server for `.yml` and `.yaml` files; [install the server first](plugins/yaml-lsp/README.md) | Claude Code | `/plugin install yaml-lsp@wardawgmalvicious` |
| `bicep-lsp` | Bicep language server for `.bicep` files; [install the server first](plugins/bicep-lsp/README.md) | Claude Code | `/plugin install bicep-lsp@wardawgmalvicious` |

**The language-server plugins ship no server**: each starts a binary
from your `PATH`, which its README names.

## Other agents: the `skills` CLI

For an agent other than Claude Code, such as Codex or Cursor, the
[`skills` CLI](https://www.npmjs.com/package/skills) reads the same
marketplace file and installs the skills each plugin lists:

```bash
npx skills add wardawgmalvicious/claude-plugins
```

**This route is untested outside Claude Code.** A skill that relies on
something only Claude Code provides, such as `${CLAUDE_SKILL_DIR}` or
the `AskUserQuestion` tool, may not run in another agent.

## Contributing, security and licence

- [CONTRIBUTING.md](CONTRIBUTING.md): how a change here reaches the
  plugins.
- [SECURITY.md](SECURITY.md): report a security hole privately.
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- [MIT](LICENSE).
