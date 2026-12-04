# Deploying and rolling out a hosted MCP server

Read from `SKILL.md` § 7. What any host owes, the checks after each
deploy, the pipeline, what Azure App Service did to one server, and the
rollout as an organization connector. Identity and role assignments on
Azure are `access`'s.

## 1. What any host owes

- **A public HTTPS URL on port 443**, reachable from Anthropic's ranges,
  `160.79.104.0/21` for connector traffic (claude.com,
  *Authentication*) and also `153.61.208.0/20` among Anthropic's
  outbound addresses (platform.claude.com, *IP addresses*; both read
  2026-11-16), and, for a server added by `claude mcp add`, from each
  Claude Code user's machine (observed 2026-11-13, SDK 1.32.1). An IP
  allowlist must admit both or stay off.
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
   2026-11-16).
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
   | Cloud | from its host | the organization's settings; `allowedMcpServers` and `deniedMcpServers`, though a `serverUrl` for the connector's own URL misses, as the session's proxy rewrites it; a `managed-mcp.json` on the host drops them all |
   | Desktop app, local and SSH | in-process, as `type: "sdk"` servers | `blocked` tool controls alone; no MCP setting or `managed-mcp.json` |

   **The organization's per-tool controls**: `ask` prompts on every
   call, even under `bypassPermissions`, except in the desktop app,
   which applies its ordinary permission rules instead; `blocked`
   removes the tool in Claude Code, the desktop app and claude.ai chat
   alike (code.claude.com, *MCP*, read 2026-11-21).
5. **Retire what it replaces**: a local server or a plugin's `.mcp.json`
   for the same API, so a person does not hold two (observed
   2026-11-04, a client's design).
