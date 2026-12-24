# Deploying and rolling out a hosted MCP server

Read from `SKILL.md` § 7. What any host owes, the checks after each
deploy, the pipeline, what Azure App Service did to one server, the
rollout as an organization connector, and where skills the server
serves load. Identity and role assignments on Azure are `access`'s,
and the rest of App Service `app-service`'s, where a repo has it.

## 1. What any host owes

- **A public HTTPS URL on port 443**, reachable from Anthropic's ranges,
  `160.79.104.0/21` and `153.61.208.0/20`, Anthropic's outbound
  addresses, which carry a claude.ai connector's calls in Claude Code
  too (`SKILL.md` § 7). Connector traffic comes from `160.79.104.0/21`
  or `153.61.216.0/21`, the `/20`'s narrower range, which a rule for
  the `/20` covers (platform.claude.com, *IP addresses*, read
  2026-12-15; claude.com's *Authentication* page now only links to
  it). For a server added by `claude mcp add`, also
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

What one client's two apps showed, each with its first remedy
(observed 2026-11-13, Linux Node 24). The rest of the host, a second
instance against host moves and an alert on its health check among
it, is the `app-service` skill's, where a repo has it.

- **A first deploy can report a failure that is not one**: `az webapp
  deploy` printed `Site failed to start` while the app ran. Check the
  § 2 answers first; a rerun on the running app passed.
- **A Key Vault reference can hold a failure**: both apps' references
  still read `SecretNotFound` after the secrets were set and the apps
  restarted. App Service caches reference values and refetches them
  every 24 hours or on a configuration change, and an authenticated
  POST to
  `https://management.azure.com/<resource ID>/config/configreferences/appsettings/refresh?api-version=2022-03-01`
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
   2026-11-16). **Behind Entra, which has no DCR, the published
   identity is CIMD** (claude.com, *Add a connector that isn't in the
   directory*, read 2026-12-19), so it signs in only where the server
   advertises Entra's OAuth 2.1 profile identifier and an administrator
   has approved its scope, with the rest of `auth.md` § 9's CIMD bullet
   met; behind `/v2.0`, only your own OAuth client does.
   **On a Pro, Max or Ultra plan, with no organization**,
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
   2026-12-15):

   | Session | Gets connectors | Governed by |
   | --- | --- | --- |
   | Terminal, VS Code, JetBrains, Agent SDK | fetches them | `disableClaudeAiConnectors`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, `allowAllClaudeAiMcps`, managed MCP configuration |
   | Cloud | from its host | the organization's settings; `allowedMcpServers` and `deniedMcpServers`, though a `serverUrl` for the connector's own URL can miss, as the host can pass the connector in under another URL, and in a self-hosted environment the proxy paths below admit them; any `managed-mcp.json` on the host that runs it |
   | Desktop app, local and SSH | in-process | `blocked` tool controls, and `disableClaudeAiConnectors` from managed settings that reach the session (Claude Desktop v6.6395.0 or later); a denylist entry in managed settings from v19.9903.0. The allowlist and `managed-mcp.json` don't filter there |

   **To block connectors in a cloud session**, set an allowlist limited
   to managed settings that lists only your own servers by `serverUrl`
   or `serverCommand`, for example in server-managed settings, as a URL
   entry may not match. **A `managed-mcp.json` on a self-hosted
   runner host** makes Claude Code skip the connectors the control
   plane delivers, apart from a few exceptions
   (code.claude.com, *MCP*, read 2026-12-15; *Customize sessions* for
   the self-hosted environment, read 2026-12-15).

   **In a self-hosted environment, a URL allowlist blocks delivered
   connectors** unless it also lists the Anthropic proxy paths they
   arrive through, as `serverUrl` entries:
   `https://api.anthropic.com/v2/ccr-sessions/*`,
   `https://api.anthropic.com/v1/code/sessions/*` and
   `https://api.anthropic.com/v1/code/mcp/*`
   (code.claude.com, *Deploy self-hosted environments*, read 2026-12-05).

   **The organization's per-tool controls**: `ask` prompts on every
   call, even under `bypassPermissions`, except in the desktop app's
   local and SSH sessions, which apply their ordinary permission rules
   instead. In `dontAsk` mode, or a `-p` run with nothing to answer the
   prompt, Claude Code denies the call; a cloud scheduled task can run
   without the tool rather than wait for approval, so where a task needs
   it, an Owner removes the `ask` restriction. `blocked` removes the
   tool in Claude Code, the desktop app and claude.ai chat alike
   (code.claude.com, *MCP* and *Automate work with scheduled tasks*,
   read 2026-12-22).
5. **Retire what it replaces**: a local server or a plugin's `.mcp.json`
   for the same API, so a person does not hold two (observed
   2026-11-04, a client's design).

## 6. Where skills the server serves load

Read from `SKILL.md` § 5. Served skills load in claude.ai chats, from
connectors alone, and in Claude Code, from connectors and other servers:

- **Chats.** On the web and in the desktop and mobile apps, on Pro, Max,
  Ultra, Team and Enterprise plans. Never in a chat outside the unified
  Claude experience, which combines chat and Cowork: a message box that
  offers a choice of **Chat** or **Cowork** means the account doesn't have
  it. Nor in one without a supported model, the next bullet's list, in
  most with **Auto** selected in the model picker, or in an organization
  with a compliance setting such as HIPAA. For members who sign in on a
  Team or Enterprise plan, the organization turns skills on first, by the
  connectors' settings below. Claude can ask the user before it loads one
  (claude.com, *Serve skills from your MCP server*, read 2026-12-22).
- **Claude Code sessions.** v2.1.331 or later, and v2.1.347 for a claude.ai
  connector's skills, which show tools but no skills before it
  (code.claude.com, *MCP*, read 2026-12-18); a Fable model or Opus 4.8, Sonnet 5,
  Haiku 5.5 or later, in a terminal, JetBrains, the VS Code extension
  or the desktop app's local sessions, and in cloud sessions started at
  claude.ai/code or from the desktop or mobile app. In
  `claude remote-control` server mode, only from v2.1.349, never on a
  Team or Enterprise plan, and in a session started at claude.ai/code or
  in the desktop or mobile app. Never in `claude -p`, GitHub Actions or the
  Agent SDK, nor in cloud sessions started by `claude --cloud`, Slack,
  scheduled tasks, claude.ai project threads or a self-hosted
  environment. **On any cloud provider** (Amazon Bedrock, Claude
  Platform on AWS, Google Cloud's Agent Platform, Claude Models on
  Google Cloud, Microsoft Foundry), Claude Code doesn't check the
  Anthropic organization's compliance settings, so HIPAA or zero data
  retention is the administrator's call there; skills work from Claude
  Code v2.1.347, once managed settings in the highest-ranked admin
  source that reaches cloud provider sessions set
  `disableDirectMcpSkills` to `false`, and not through a Claude apps
  gateway, nor when `ANTHROPIC_BEDROCK_BASE_URL` or a similar variable
  points at a proxy or LLM gateway. **On a direct connection to
  Anthropic**, which needs feature flag fetching on, skills are off
  through a custom `ANTHROPIC_BASE_URL`, `apiKeyHelper` or
  `ANTHROPIC_AUTH_TOKEN`, in an organization under HIPAA, and in cloud
  sessions under zero data retention. In some other organizations,
  customer-managed keys among them, a connector's skills are unsupported
  in desktop app and cloud sessions (code.claude.com, *MCP*, read
  2026-12-18). From a phone or
  browser, Remote Control into an interactive terminal session: ask
  Claude to use the skill, or from v2.1.332 send its command, which,
  like a command typed at the prompt, can load the skill without
  approval (code.claude.com, *MCP*, read 2026-12-18).
- **In the desktop app's Claude Code sessions, by server.** Skills from
  claude.ai connectors load in local ones and are unsupported in SSH and
  WSL ones. Desktop extensions and servers from
  `claude_desktop_config.json` serve none
  (code.claude.com, *MCP*, read 2026-12-22).
- **Sign-in.** On under `/login` on Pro, Max and Ultra, with an API key
  or a Console login, and with a long-lived token from a Pro, Max,
  Ultra, Team or Enterprise plan, where the organization's default does
  not apply, though an API key, a Console login or a token loads no
  claude.ai connector, so only other servers' skills. All three sign-ins
  are off where the organization uses zero data retention or
  customer-managed encryption keys, or has product feedback turned off
  (code.claude.com, *MCP*, read 2026-12-18).
- **The organization's settings.** Off under a Team or Enterprise
  `/login` until an Owner turns on **Skills over MCP** in Organization
  settings > Connectors, with the organization's **Plugins and skills**
  setting on, or, for other servers, plugin servers included, managed
  settings set `disableDirectMcpSkills` to `false`, in the highest-ranked
  admin source used, and in server-managed settings for cloud sessions.
  To block one connector's skills and keep its tools, an Owner turns off
  its **Skills from this connector** switch. Its **Default restriction
  for unconfigured tools**, at **Restrict to Always ask** or **Restrict
  to Blocked**, holds the skills and every tool with no restriction of
  its own together, since per-tool controls do not reach skills. An
  Enterprise organization with custom roles also turns on the **Skills
  over MCP** permission in Organization settings > Roles for each role
  whose members need connectors' skills. **On 2027-01-21 they turn on by
  default** under a Team or Enterprise `/login`, bar an organization with
  a compliance setting such as HIPAA, zero data retention or
  customer-managed keys. To keep them off, before that date an Owner
  selects **Keep disabled** for **Skills over MCP** in Organization
  settings > Connectors, where no such button means connector skills do
  not change, and managed settings set `disableDirectMcpSkills` to
  `true`, since left unset it turns other servers' skills on in
  terminal, VS Code and local desktop sessions from v2.1.347. Turning
  on **Plugins and skills** after that date can turn **Skills over
  MCP** on too, so the Owner checks it is still off
  (code.claude.com, *MCP*, read 2026-12-18).
- **The scan goes by how the server was added.** Anthropic scans skills
  from a third-party Directory connector added on claude.ai, and from a
  custom connector while an Enterprise organization keeps security
  scanning on in the **Policy** tab of Organization settings, a setting
  named **Plugin security scanning** or **Skill and plugin security
  scanning**, and loads a version only once it passes, bar some
  organizations, those with zero data retention or customer-managed keys
  among them, whose connector skills load unscanned once an Owner turns
  on **Skills over MCP** (code.claude.com, *MCP*, read 2026-12-18). It scans no
  other connector's or server's, "including Directory servers added
  with `claude mcp add`", so the same server's
  skills can wait for the scan and meet its limits as a connector,
  `claude mcp add --web`'s included (§ 5), and do neither once
  `claude mcp add --transport http` writes it to Claude Code's own
  config. A scanned skill with a `.zip` archive or a system file such as
  `.DS_Store` does not load, and one with compiled or minified code, or an
  archive the scan can't open, can fail the scan
  (code.claude.com, *MCP*, read 2026-12-22). A changed, added or removed
  file makes a new version, and the scan starts when Claude first tries to
  load it, fetching the listed files from the server; it can take several
  minutes. Return them all in less than 55 seconds in total, and keep each
  path to 400 bytes and 10 segments, the skill's folder included, in
  letters, digits, `.`, `-` and `_`
  (claude.com, *Serve skills from your MCP server*, read 2026-12-22).
- **Limits on every skill.** 100 skills and 512 KiB of list per server;
  512 files and 16 MiB per skill, which the MCP page gives for scanned
  skills alone; and 1 MB per `SKILL.md`, with 32 KiB of frontmatter as
  JSON. For a server added directly, as by `claude mcp add`, Claude Code
  skips the frontmatter limit and the scan's, so a skill that loads there
  can still fail as a connector's: check both sets yourself
  (claude.com, *Serve skills from your MCP server*, read 2026-12-22).
- **What the server owes.** Serve 2026-07-28 over Streamable HTTP, or
  stdio for Claude Code, and keep answering `initialize` for the revisions
  already served. In the results of `skills/list`, `skills/get` and
  `resources/read`, send `resultType: "complete"`, an integer `ttlMs` and
  a `cacheScope` of `"public"` or `"private"`, and answer all three even
  where a request's capabilities don't name the extension. Each load from
  a connector calls `skills/get`, and Claude Code also calls
  `resources/list`, where an empty list is enough. Name no skill
  `anthropic-skills`, a reserved name for which Claude can hide all the
  server's skills, and never send `"resources": "dynamic"`. A tool that
  does a skill's job stays in `tools/list`, its calls accepted even where
  the request declares the extension, for the chats and sessions that load
  no skill
  (claude.com, *Serve skills from your MCP server*, read 2026-12-22).
- **The SDKs.** TypeScript's `@modelcontextprotocol/server` 2.5.0 declares
  the extension, computes the digests and answers the three methods, served
  with `createMcpHandler` or `serveStdio`: a server started by
  `server.connect()` on a Streamable HTTP or stdio transport refuses
  `server/discover`, and Claude lists no skills. Python's `mcp` 2.3.0 has
  no skills helper
  (claude.com, *Serve skills from your MCP server*, read 2026-12-22). The
  TypeScript `extensions` option is experimental: its wiring "may change in
  a minor release"
  (ts.sdk.modelcontextprotocol.io, *Skills*, read 2026-12-22).
- **Skills that don't show.** Anthropic keeps skills off for some
  connectors, so ask the provider whether it serves skills to Claude Code;
  and where a connected server's `/mcp` page has no **Protocol** row, the
  page says to confirm it serves 2026-07-28 or later
  (code.claude.com, *MCP*, read 2026-12-22). After a connector starts to
  serve 2026-07-28 its skills can take a day to show, and a changed list
  can take hours to show in chats
  (claude.com, *Serve skills from your MCP server*, read 2026-12-22). Some
  servers list skills only to v2.1.332 or later: on v2.1.331 that shows as
  a **Protocol** row with no **View skills** option (code.claude.com,
  *MCP*, read 2026-12-09).
