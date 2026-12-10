# Deploying and rolling out a hosted MCP server

Read from `SKILL.md` § 7. What any host owes, the checks after each
deploy, the pipeline, what Azure App Service did to one server, the
rollout as an organization connector, and where skills the server
serves load. Identity and role assignments on Azure are `access`'s.

## 1. What any host owes

- **A public HTTPS URL on port 443**, reachable from Anthropic's ranges,
  `160.79.104.0/21` for connector traffic (claude.com,
  *Authentication*) and also `153.61.208.0/20` among Anthropic's
  outbound addresses (platform.claude.com, *IP addresses*; both read
  2026-11-16), which carry a claude.ai connector's calls in Claude Code
  too (`SKILL.md` § 7), and, for a server added by `claude mcp add`,
  from each Claude Code user's machine (observed 2026-11-13, SDK
  1.32.1). An IP allowlist must admit each route in use or stay off.
- **A public `A` record, and no address that is not globally
  routable.** "Connectors are IPv4-only, so a hostname that only
  publishes `AAAA` records can't be reached", and claude.ai rejects a
  hostname that resolves to a private (`10.0.0.0/8`, `172.16.0.0/12`,
  `192.168.0.0/16`), carrier-grade NAT (`100.64.0.0/10`), loopback or
  link-local address, or to a mix of public and non-public ones. It
  rejects before any HTTP request, so the server's access log shows
  nothing and Claude reports "Couldn't reach"
  (claude.com, *Troubleshoot your connector*, read 2026-12-05).
- **The server knows its public URL**, for its metadata and its
  upstream callback, as a setting checked at startup (observed
  2026-11-13, SDK 1.32.1).
- **Shared state in a store, secrets in a vault**: the sign-in records
  (`auth.md` § 4) where every instance reaches them, the upstream app's
  secret and the sealing key where only this deployment reads them,
  each by managed identity, so no connection string or secret sits in
  app settings (observed 2026-11-13, SDK 1.32.1).
- **A health endpoint** that answers only once startup's checks passed.
- **Logs without request bodies or tokens.**

## 2. After every deploy

Three answers, at the public address Claude uses:

```bash
curl -fsS https://<host>/health
curl -fsS https://<host>/.well-known/oauth-protected-resource/mcp   # its "resource" must be https://<host>/mcp
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<host>/mcp   # 401
curl -s -D - -o /dev/null -X POST https://<host>/mcp | grep -i '^www-authenticate'   # names the metadata URL
```

One client's deploy job retries the health check for two minutes, then
checks the metadata's `resource` against the public URL (observed
2026-11-13, SDK 1.32.1).

**And no redirect at the `/mcp` URL.** Where the registered URL answers
`301`, `302`, `307` or `308` to another host, Claude drops
`Authorization` on the redirect, the target answers `401`, and sign-in
fails "Authorization with the MCP server failed"; the page names it as
the cause of "works in MCP Inspector or Claude Code CLI but not
claude.ai"
(claude.com, *Troubleshoot your connector*, read 2026-12-05). The `401`
check above reads a `3xx` instead; `curl -sI https://<host>/mcp` names
the target in `Location`, and that target is the URL to register.

**And the hostname resolves for claude.ai**: from outside the server's
network, `dig +short <host>` or a public DNS lookup returns an `A`
record, and every address returned is globally routable, as § 1 says.
The `curl` checks above can pass where claude.ai cannot connect, as
under split-horizon DNS
(claude.com, *Troubleshoot your connector*, read 2026-12-05).

**A deploy that changes discovery reaches hosted Claude late**: a
changed `scopes_supported`, issuer or metadata URL waits out Claude's
discovery cache (`auth.md` § 1), so these answers can pass while
Claude still uses the old values.

## 3. The pipeline

- **Test, then the sandbox, then production behind a reviewer.** One
  client's workflow runs the suite, deploys the sandbox, then waits for
  a required reviewer on the production environment (observed
  2026-11-13, SDK 1.32.1).
- **Deploy only what ships.** A workflow on every push to `main`
  redeployed both connectors for a docs merge, and the production review
  had to be rejected by hand; a `paths` filter on the source, the
  package files and the workflows ended it (observed 2026-11-13).
- **One deploy identity per environment**, federated with that GitHub
  environment by OIDC and given rights on its own app only, so no
  secret sits in GitHub and a sandbox job cannot deploy production
  (observed 2026-11-13). A repository created after July 15, 2026
  carries `owner@<id>/<name>@<id>` in its subject (docs.github.com,
  *OpenID Connect reference*, read 2026-11-16), and a federated
  credential written for `owner/name` fails `azure/login` with
  `AADSTS70021` (observed 2026-11-13); `gh api
  repos/<owner>/<repo>/actions/oidc/customization/sub` shows which form
  it uses (observed 2026-11-13).
- **Infrastructure deploys by hand**, apart from the code pipeline, so
  a code merge never changes it (observed 2026-11-13).

## 4. Azure App Service

Observed on one client's two apps, Linux, Node 24, 2026-11-13:

- **A first deploy reported a failure that was not one.** `az webapp
  deploy` polled `Starting the site…` for about 10 minutes, then
  `Site failed to start`, while the log stream showed the app started:
  the container status kept `ContainerStartupFailure` from restarts
  before the app had code. Check the § 2 answers first; a rerun on the
  running app passed.
- **Key Vault references can hold a failure.** Right after the secrets
  were set and the apps restarted, both references still read
  `SecretNotFound`. App Service caches reference values and refetches
  them every 24 hours or on a configuration change, and an authenticated
  POST to `https://management.azure.com/<resource ID>/config/configreferences/appsettings/refresh?api-version=2022-03-01`
  forces it (Learn, *Use Key Vault references as app settings*,
  "Understand rotation", read 2026-11-16).
- **A startup refusal reads as a health check that never passes**: read
  the log stream for the server's own message before the platform's.

Not observed on those apps, which run their own authorization server:
**with Entra issuing tokens for a server on `*.azurewebsites.net`**,
registering the MCP URL as an Application ID URI can take v2.0 tokens,
a change every caller of that API takes, and App Service Authentication's
Allowed token audiences take the API's client ID (`auth.md` § 9).

## 5. Rolling out

1. **Sandbox first.** An Owner or Primary Owner adds it under
   Organization settings > Connectors, Add, Custom, Web, with the `/mcp`
   address; on Enterprise, anyone with a custom role that includes
   Manage access to Libraries can (support.claude.com, read 2026-11-16).
   Under **OAuth client**, pick "Use Claude's published identity" or
   "Register automatically"; a client ID and secret are asked for only
   under "Use your own OAuth client" (support.claude.com, read
   2026-11-16). **On a Pro, Max or Ultra plan, with no organization**,
   `claude mcp add --web <name> https://<host>/mcp`, on Claude Code
   v2.1.330 or later under a claude.ai login, adds it from the terminal
   as a connector on the person's own account, taking a name and an
   `https://` address only, no headers or OAuth options. On Team or
   Enterprise, v2.1.332 or later, it connects only a connector the
   organization already added; a verified directory listing it has not
   added waits for someone who can add connectors, anyone else clicking
   **Request** or asking an Owner; and any other address goes to an
   Owner, in Organization settings > Connectors, so the Owner's step
   stands for a custom server
   (code.claude.com, *MCP*, read 2026-12-05).
2. **Two people connect it**, from claude.ai and from Claude Code, as
   `testing.md` § 3 says.
3. **Production, the same way.** Each person then connects and signs in
   themselves.
4. **Claude Code fetches it only under a claude.ai login.** Connectors
   are not loaded with `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` or
   `apiKeyHelper` active, a third-party provider, a profile supplying
   the credential, or `CLAUDE_CODE_OAUTH_TOKEN` holding a token from
   `claude setup-token`, which can only make model requests. **Where the
   session runs decides what governs it** (code.claude.com, *MCP*, read
   2026-11-21):

   | Session | Gets connectors | Governed by |
   | --- | --- | --- |
   | Terminal, VS Code, JetBrains, Agent SDK | fetches them | `disableClaudeAiConnectors`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, `allowAllClaudeAiMcps`, managed MCP configuration |
   | Cloud | from its host | the organization's settings; `allowedMcpServers` and `deniedMcpServers`, though a `serverUrl` for the connector's own URL misses, as the session's proxy rewrites it, and in a self-hosted environment the proxy paths below admit them; a `managed-mcp.json` on the host drops them all |
   | Desktop app, local and SSH | in-process, as `type: "sdk"` servers | `blocked` tool controls alone; no MCP setting or `managed-mcp.json` |

   **In a self-hosted environment, a URL allowlist blocks delivered
   connectors** unless it also lists the Anthropic proxy paths they
   arrive through, as `serverUrl` entries:
   `https://api.anthropic.com/v2/ccr-sessions/*`,
   `https://api.anthropic.com/v1/code/sessions/*` and
   `https://api.anthropic.com/v1/code/mcp/*`
   (code.claude.com, *Deploy self-hosted environments*, read 2026-12-05).

   **The organization's per-tool controls**: `ask` prompts on every
   call, even under `bypassPermissions`, except in the desktop app,
   which applies its ordinary permission rules instead; `blocked`
   removes the tool in Claude Code, the desktop app and claude.ai chat
   alike (code.claude.com, *MCP*, read 2026-11-21).
5. **Retire what it replaces**: a local server or a plugin's `.mcp.json`
   for the same API, so a person does not hold two (observed
   2026-11-04, a client's design).

## 6. Where skills the server serves load

Read from `SKILL.md` § 5. Skills over MCP is a beta in Claude Code, as
of 2026-12-05:

- **Sessions.** v2.1.331 or later, a Fable model or Opus 4.8, Sonnet 5,
  Haiku 5.5 or later, over a direct connection to Anthropic with
  feature flag fetching on, in a terminal, JetBrains or the desktop
  app's local sessions; in the VS Code extension they are rolling out
  and turn on without a setting. Never in cloud sessions, `claude -p`,
  `claude remote-control` server mode, GitHub Actions or the Agent SDK;
  nor through a cloud provider, a custom `ANTHROPIC_BASE_URL`,
  `apiKeyHelper` or `ANTHROPIC_AUTH_TOKEN`; nor in an organization under
  HIPAA or zero data retention, or, for a connector, customer-managed
  keys (code.claude.com, *MCP*, read 2026-12-05). From a phone or
  browser, Remote Control into an interactive terminal session: ask
  Claude to use the skill, or from v2.1.332 send its command, which
  needs the same approval as a skill Claude loads (code.claude.com,
  *MCP*, read 2026-12-09).
- **Not from the desktop app's own servers**: its connectors, Desktop
  extensions and servers from `claude_desktop_config.json`
  (code.claude.com, *MCP*, read 2026-12-05).
- **Sign-in.** On under `/login` on Pro, Max and Ultra, and with a
  long-lived token from any plan, where the organization's default does
  not apply, though a token loads no claude.ai connector, so only other
  servers' skills; with an API key or a Console login they are rolling
  out, off now (code.claude.com, *MCP*, read 2026-12-05).
- **The organization's settings.** Off under a Team or Enterprise
  `/login` until an Owner turns on **Skills over MCP** in Organization
  settings > Connectors, with the organization's **Skills** setting on,
  or, for a server that is no connector, managed settings set
  `disableDirectMcpSkills` to `false`. An Owner can hold one
  connector's skills at **Restrict to Always ask** or **Restrict to
  Blocked** by its **Default restriction for unconfigured tools**, which
  also restricts its tools that have no restriction of their own, since
  per-tool controls do not reach skills
  (code.claude.com, *MCP*, read 2026-12-09).
- **The scan goes by how the server was added.** Anthropic scans skills
  from a third-party Directory connector added on claude.ai, and from a
  custom connector while an Enterprise organization keeps **Skill and
  plugin security scanning** on, and loads a version only once it
  passes. It scans no other connector's or server's, "including
  Directory servers added with `claude mcp add`", so the same server's
  skills can wait for the scan and meet its limits as a connector,
  `claude mcp add --web`'s included (§ 5), and do neither once
  `claude mcp add --transport http` writes it to Claude Code's own
  config. A scanned skill holds at most
  100 KB a text file and 400 KB a skill, and one with an archive, a
  WebP or OTF file, or text in a folder such as `dist/`, does not load
  (code.claude.com, *MCP*, read 2026-12-05).
- **Limits.** A server shows up to 100 skills; during the beta
  Anthropic keeps skills off for some connectors, which no setting
  changes; and where a connected server's `/mcp` page has no
  **Protocol** row, the page says to confirm it serves 2026-07-28 or
  later (code.claude.com, *MCP*, read 2026-12-05). Some servers list
  skills only to v2.1.332 or later: on v2.1.331 that shows as a
  **Protocol** row with no **View skills** option (code.claude.com,
  *MCP*, read 2026-12-09).
