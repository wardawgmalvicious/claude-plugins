---
name: remote-server
description: "Building, testing and deploying a hosted MCP server that claude.ai and Claude Code reach as a custom connector over Streamable HTTP with OAuth. Picks the spec era (2026-07-28 stateless against the 2025 revisions Claude's hosted apps document) and SDK v1 against v2; a stateless POST endpoint with GET and DELETE 405; who issues the token, a resource server behind an identity provider or the server as its own authorization server fronting an upstream sign-in, with protected resource metadata, WWW-Authenticate on a 401, DCR or CIMD, Claude's callback and loopback redirects, PKCE, audience checks, no token passthrough, per-client consent, sealed upstream tokens and a refresh race between instances; enforcement at the server boundary; guidance in server instructions or a companion plugin's skills; testing that enforcement at the protocol with curl or the Inspector CLI, read in the server's own log, never inferred from a model declining; and deploying, checking and rolling out an organization connector."
when_to_use: "Use when a hosted MCP server's auth, tests, deploy or connector rollout is the question: Claude asks to reconnect after each call, sign-in fails at /authorize or /token, Invalid Host or 403 behind a tunnel, passing a user's token upstream, testing a filter or allowlist, moving to SDK v2, server instructions or a companion skill, or adding it under Organization settings > Connectors. Not for local stdio or .mcpb packaging (ship-plugin), nor first design and tool design, which build-mcp-server owns."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# A hosted MCP server, from auth to rollout

A hosted MCP server is reached at an HTTPS URL by claude.ai, Desktop,
mobile and Cowork from Anthropic's cloud, and by Claude Code, where
`claude mcp add` added it, from each person's machine. Most of its failures are quiet: a client that refuses
a probe looks like a server that blocked it, a token that works upstream
was never meant for this server, a tool handler's 401 arrives as a 200.
This skill covers what decides those: the spec era, the endpoint, who
issues the token, enforcement, tests, deployment and rollout.

**Drilled on 2026-11-16** from the MCP specification, claude.com's
connector docs, code.claude.com's MCP page and the TypeScript SDK's
docs, and from one client's server, a TypeScript connector live as two
organization connectors since 2026-11-13, cited by kind. Past
`references/`, the MCP spec at
`https://modelcontextprotocol.io/specification/<revision>/` (any page,
`.md` appended, by `curl`), claude.com's docs, `connectors/building/` and
`plugins/`, at `https://claude.com/docs/<path>.md` by `curl`,
`https://code.claude.com/docs/en/mcp.md` by `curl` or the
`claude-code-docs` server, the Skills extension's page (*MCP
extensions*) at
`https://modelcontextprotocol.io/extensions/skills/overview.md` by
`curl`, and on GitHub, raw by `curl`, the SDK's `docs/`
(`modelcontextprotocol/typescript-sdk`, `main` for v2, `v1.x` for v1).
A live page that contradicts a line here wins: say so,
act on the page, and route the fix by `capture-learning`, bar a dated
measured line that names the page it overrules and the call that
measured it, which a page changed since its date sends back to
re-measure. An observed claim is cited or marked pending a doc check,
and stands, marked observed, only where no page covers it.

**Not here.** Choosing local or remote, interviewing the use case, designing
tools and scaffolding a server: Anthropic's `build-mcp-server` skill, in its
`mcp-server-dev` plugin, which claude.com's building page names; install it
with `/plugin` where it is missing. Local stdio servers and `.mcpb` or
plugin packaging: `ship-plugin`. The upstream API's own calls: that API's
skill. Managed identities and role assignments on Azure: `access`. Azure App
Service as a host: `app-service`, where a repo has it. Python and Rust
servers, bar `rmcp`'s lines in § 2 and `references/`, other hosts and
directory submission were not drilled, nor were file transfers
(§ 1): an organization connector added by URL gets no files, its server no
error (claude.com, *Support file uploads and downloads*, read 2026-12-22).

Detail lives in `references/`: `auth.md` (the two token shapes and the
ways outside OAuth, discovery, registration, tokens, the confused
deputy, the SDK pieces, step-up, Entra),
`testing.md` (the end-to-end suite, protocol probes, the server's
record, a symptom table), `deployment.md` (what a host owes, the
post-deploy checks, App Service, the rollout, served skills' reach) and
`repo-layout.md` (what the server's repo carries for Claude).

## 1. Pick the era first

**The current spec revision is 2026-07-28, and it is stateless**: no
`initialize` handshake, no `Mcp-Session-Id`, every POST carrying
`MCP-Protocol-Version` and its capabilities in `_meta`, and a
`server/discover` RPC (MCP changelog, 2026-07-28, read 2026-11-16).
**A legacy client against a server that speaks only it fails**, `400
Bad Request`, while a dual-era server answers `initialize` and serves
the older revision (versioning, compatibility matrix, read 2026-11-16).

**Claude's hosted chats need 2026-07-28 for four features, each
limited**, and their sign-in still names the older revisions: "Claude
follows the 2025-03-26, 2025-06-18, and 2025-11-25 authorization
specifications"
(claude.com, *Build an MCP server for Claude*, read 2026-11-30).
Served skills are one (§ 5). File transfers, on an experimental
extension, need 2026-07-28 served "along with the revisions that you
serve today", and a connector added from the Connectors Directory
(claude.com, *Support file uploads and downloads*, read 2026-12-22).
MCP tasks reach claude.ai connectors on 2026-07-28 in self-started cloud
sessions and routines on Anthropic's hosting, new cloud Cowork sessions, new
chats on Pro, Max, Ultra, Team and Enterprise, not every existing one, Free
for some accounts only, and local desktop sessions from Claude Desktop
v18.57950.2 and Code v2.1.331; none in incognito chats on Free, Team or
Enterprise, self-hosted routines or HIPAA or zero-retention organizations
(code.claude.com, *MCP*, read 2026-12-15). On 2026-07-28 a server can
also use MCP elicitation, a form or a link it sends during a tool call
(claude.com, *Build an MCP server for Claude*, read 2026-12-09), which a
chat shows when the call declares `elicitation`, never on the TypeScript
SDK's 1.x, which "stops at 2025-11-25"; a secret goes by link, never a
form, which the spec forbids and a chat does not mask
(claude.com, *Ask the user for input with MCP elicitation*, read
2026-12-09). Claude Code's
v2 runtime asks HTTP, stdio and claude.ai connector servers whether they
speak the newer revision and uses it where they do
(code.claude.com, *MCP*, read 2026-12-22). **So a server for claude.ai
must keep serving legacy clients**: "Some Claude connections use the
older `initialize` handshake without asking first". Where Claude does
ask, it is by `server/discover`: "Answer within a second or two and list
`2026-07-28` in `supportedVersions`. Otherwise, Claude uses
`initialize`" (claude.com, *Ask the user for input with MCP
elicitation*, read 2026-12-09).

**From v2.1.323, Claude Code has the v2 runtime only.**
`MCP_PROTOCOL_NEGOTIATION=auto|legacy` decides whether it asks, though a
feature flag Claude Code fetches can hold one server on the older revision
(`testing.md` § 2). Claude Code fails a sign-in whose authorization response
names an unexpected issuer, and sends credentials only to a token endpoint
on HTTPS or at `localhost`, `*.localhost`, `127.0.0.1` or `::1`.
**`MCP_SDK_GENERATION=v1` starts a compatibility mode without either
check**, on the older handshake and with no MCP tasks: a mix-up attack's
sign-in can complete, and credentials can cross the network unencrypted
(code.claude.com, *MCP*, read 2026-12-22).

**The TypeScript SDK split the same way.** `main` is v2,
`@modelcontextprotocol/server`, implementing 2026-07-28; v1,
`@modelcontextprotocol/sdk`, lives on `v1.x` with fixes "for at least
six months after the v2 release (2026-07-27)" (SDK README, read
2026-11-16). v2's default legacy posture, `legacy: 'stateless'`, serves
each older request from a fresh server, and `legacy: 'reject'` makes the
endpoint modern-only, shutting out every 2025-revision client, among them
the Claude connections that send `initialize` unasked; where Claude asks,
it takes 2026-07-28 by `server/discover` from a server listing it within
a second or two (elicitation page, above); Claude Code's v2 runtime asks
claude.ai connectors too. v2 froze the authorization-server helpers, § 3.

## 2. The endpoint

- **One POST endpoint, a fresh server per request.** In v1, a new
  `McpServer` and a `StreamableHTTPServerTransport` with
  `sessionIdGenerator: undefined` per POST, both closed on the
  response's `close`; in v2, `createMcpHandler` with a factory that runs
  once per request (SDK docs, read 2026-11-16). Nothing a person needs
  lives in the process, so instances scale out and redeploy freely.
- **A continuation travels in a cursor, not the process.** One client's
  server returns a cursor holding where the upstream left off and a
  fingerprint of the query, and refuses one sent with other arguments;
  it is unsigned only because it holds nothing the caller could not ask
  for anyway (observed 2026-12-02, SDK 1.32.1). Sign or seal a cursor
  that carries more.
- **GET and DELETE answer 405.** The 2025-11-25 spec allows 405 where a
  server offers no SSE stream and on a session's DELETE, and 2026-07-28
  says a server should answer an older client's GET or DELETE with it
  (transports pages, read 2026-11-16).
- **Port 443, reachable from the public internet**: Claude cannot
  connect to another port, nor to a server behind a VPN or a corporate
  firewall (support.claude.com, *Get started with custom connectors*,
  read 2026-11-16).
- **Check Origin and Host, without shutting Claude out.** The spec says
  a server must validate `Origin` and answer an invalid one 403; the
  connector docs list an over-strict Origin check among failures, and
  the SDK's localhost guard answers a tunnel's hostname `Invalid Host:
  <hostname>`, 403 (MCP transports; claude.com, *Test your connector*;
  read 2026-11-16). v2's handler checks none of Host, Origin or token
  itself: mount those in front of it. Rust's `rmcp` admits loopback Hosts
  alone until `with_allowed_hosts` (3.15.0 source, read 2026-12-15).

## 3. Who issues the token

**Decide this before writing auth code**, since it decides what the
server stores and what it must defend. `references/auth.md` has each
step.

- **A resource server**, where an identity provider issues tokens for
  this server: it serves protected resource metadata naming that
  provider, answers a missing or bad token `401` with `WWW-Authenticate:
  Bearer resource_metadata="…"`, and checks each token's audience. The
  SDK's `requireBearerAuth` with `expectedResource` is that gate (SDK
  docs, *Authorization*, read 2026-11-16), where the issuer puts the MCP
  URL in `aud`; `@modelcontextprotocol/express` 2.0.1 drops
  `expectedResource`, so v2 with Express compares nothing before 2.0.2,
  which needs `@modelcontextprotocol/server` 2.3.0 or later. Behind
  Entra,
  whose tokens may carry the API's client ID or its `api://` URI, or on
  v1.0 tokens the MCP URL, the verifier checks `aud` against that list
  itself and `expectedResource` stays unset (`references/auth.md` § 4).
  It stores no token.
- **Its own authorization server**, where the upstream API needs each
  person's own token and its identity service cannot issue one for this
  server. It is then an OAuth server to Claude and an OAuth client to
  the upstream: the person signs in upstream, the server keeps the
  upstream tokens and hands Claude tokens of its own. **The two never
  cross**: "The MCP server MUST NOT pass through the token it received
  from the MCP client" (MCP authorization, security considerations, read
  2026-11-16). It owes per-client consent against the confused deputy,
  a redirect allowlist, sealed storage and a refresh that survives two
  instances.

**Two more ways in sit outside OAuth** (claude.com, *Authentication for
connectors*, read 2026-12-05): a static credential, `static_headers`,
which the person who adds a custom connector enters once, on any plan,
and Claude sends on every call, an Owner entering it for everyone on
Team and Enterprise, so there it names the organization, never a
person; and no authentication, `none`,
which lazy authentication splits into open tools and tools that ask for
sign-in. `references/auth.md` opens with each.

**v2 froze the helpers the second shape is built on**: "The
Authorization Server helpers (`mcpAuthRouter`, `ProxyOAuthServerProvider`,
…) are frozen in `@modelcontextprotocol/server-legacy/auth`. Use a
dedicated identity provider for new servers" (SDK docs, *Authorization*,
read 2026-11-16). A new server takes the first shape where any identity
provider can issue for it; an existing one on v1 keeps its router and
plans the move.

**Claude starts sign-in only on an HTTP 401 with `WWW-Authenticate`**,
"because Claude doesn't honor a `WWW-Authenticate` header on a `200`",
and a tool handler cannot produce one: whatever it returns is wrapped in
a 200 (claude.com, *Authentication* and *Lazy authentication*, read
2026-11-16). So an expired sign-in is ended where the bearer is checked,
not in a tool: one client's server ends the connection, so the next
request's token fails verification and Claude asks the person to
reconnect (observed 2026-11-13, SDK 1.32.1).

## 4. Enforce at the server

**A control lives in the server, in the layer every tool calls
through**, never in a tool's description or the model's judgment.
One client's server enforces its upstream allowlists in the API client
that every tool calls, so a new tool inherits them, and checks a name
against `^[A-Za-z0-9_]+$` before it goes into a URL path (observed
2026-11-13, SDK 1.32.1). The spec: servers "MUST: Validate all tool
inputs, Implement proper access controls, Rate limit tool invocations,
Sanitize tool outputs" (MCP, *Tools*, read 2026-11-16).

- **`clientInfo` names no one.** Claude sends `claude-ai`, `Anthropic`,
  sometimes with a suffix, or `claude-code`, by surface and request
  path, and any client can claim any name: use it for telemetry and
  coarse feature detection only, never matched exactly and never in an
  authorization decision (claude.com, *Test your connector*, read
  2026-11-21).
- **A tool's failure is a result, not a protocol error.** Input, upstream
  and business failures return `isError: true` with text the model can
  act on; an unknown tool or a malformed request is a JSON-RPC error
  (MCP, *Tools*, read 2026-11-16).
- **Annotations are hints a client must not trust from an unknown
  server, yet Claude Code acts on them**: it may repeat an
  `idempotentHint` or `readOnlyHint` call once on a new connection, and
  runs read-only calls in parallel (MCP schema; code.claude.com, *MCP*;
  read 2026-11-16). Mark a write `idempotentHint` only where repeating
  it with the same arguments is safe, as the page's `set_issue_status`
  is; set neither of those two `true` on any other write.
- **Every tool declares both `readOnlyHint` and `destructiveHint`**:
  "All MCP tools must declare both of these annotations", the first
  saying the tool only reads, the second that it "can modify or delete
  data" (claude.com, *Model Context Protocol (MCP)*, read 2026-12-05).
  The directory checklist asks for a `title` too, with "the applicable
  hint", `readOnlyHint: true` or `destructiveHint: true`. "Claude can
  use these hints to decide when to ask the user for confirmation":
  read-only tools can run without it on each call and destructive ones
  can require it, though that can depend on the user's, the
  organization's and the conversation's permission settings
  (claude.com, *Connector pre-submission checklist*, read 2026-12-05).
- **A write that got no answer is never retried**: it may have been
  saved (observed 2026-11-13, SDK 1.32.1). One client's server checks
  what it can before sending, ending a refusal "Nothing was sent.",
  refuses a value longer than its upstream field by the field's name,
  and reports a record left half made by its ID, with what to fix
  before sending again (observed 2026-11-24, SDK 1.32.1).
- **Fit the result limits**: about 150,000 characters and 240 seconds a
  call on claude.ai and Desktop (claude.com, *Build an MCP server for
  Claude*, read 2026-11-21). Claude Code saves a successful text result
  past 25,000 tokens (`MAX_MCP_OUTPUT_TOKENS`), or in the foreground
  past 50,000 characters, to a file and gives Claude its path; a tool's
  `_meta["anthropic/maxResultSizeChars"]` in `tools/list` replaces both
  for its text with the value it declares, up to 500,000 characters. As
  `testing.md` § 4 details, it fails a
  response past 16 MiB, a request with no first byte within 60 seconds
  by default, and a call with no response or progress notification for
  5 minutes (code.claude.com, *MCP*, read 2026-11-21). A result cut to
  fit says so: one client's server flags a capped total as incomplete
  rather than present it as a total (observed 2026-11-13, SDK 1.32.1).
- **Shrink a result before cutting it.** One client's server totals and
  groups rows in-process and returns only the summary, and sends a wide
  record's properties as arrays under one `columns` header, which fit
  807 properties in about 34,000 characters where objects took 101,590;
  past its cap it drops trailing entries and says how many it kept,
  never cutting the JSON (observed 2026-10-22, live upstream).
- **A page that repeats is an error, never more rows.** One client's
  upstream answered a bare bookmark with its first page again, which
  multiplied every count up to 100-fold until each later request named
  its paging mode; its server now throws on a page repeating the last
  bookmark or a row already returned, since a silent double count is
  worse than an error (observed 2026-10-22, live upstream).
- **Answer a job that can outlast the timeout with an MCP task**, the
  route the limits section names
  (claude.com, *Build an MCP server for Claude*, read 2026-11-30):
  where a `tools/call` carries `io.modelcontextprotocol/tasks` under its
  client capabilities' `extensions`, the server accepts the job, answers
  with a task before doing the work, reports status and the result to
  Claude's `tasks/get` calls, and keeps a finished result for at least
  an hour (code.claude.com, *MCP*, read 2026-11-30; `testing.md` § 4).
  Tasks need 2026-07-28 and reach claude.ai only where § 1 says; a call
  without the extension takes a plain answer within the limits.
- **Refuse unsafe configuration at startup.** A deployment that must
  not write refuses to start with writes on, and one given a credential
  for the wrong kind of upstream app or a callback that is not its own
  refuses too, each with a message naming the setting (observed
  2026-11-13, SDK 1.32.1). A refusal at startup reads in the deploy's
  health check; a refusal at the first call reads as a user's error.

## 5. What Claude reads, and from where

**A rule that must hold lives in the server, § 4; what Claude should
know goes in one of five places**, by when it must be read and who
changes it.

- **Server instructions, for what holds across every tool.** Claude
  Code's tool search loads only tool names and server instructions at
  session start, and cuts the instructions, and a tool description
  loaded upfront, past 4,096 characters, a description found by search
  past 16,384: put the words Claude would search for first
  (code.claude.com, *MCP*, read 2026-12-02). A tool's
  `_meta["anthropic/alwaysLoad"]` sets loading: `true` loads it upfront,
  for one needed every turn, unless the person's `"alwaysLoad": false`
  defers the server; `false` keeps a seldom-used one deferred under their
  `true`, only on plugin, Agent SDK and `--mcp-config` servers, from
  v2.1.285 (code.claude.com, *MCP*, read 2026-12-05). One client's server
  builds its instructions per deployment: which environment it is, so the
  sandbox's figures are reported as test data, what it may write, and that
  every call runs as the signed-in person (observed 2026-12-02, SDK 1.32.1).
- **Tool descriptions, for what each tool does.** A directory listing
  must "Describe what the tool does, and don't tell Claude how to
  behave", and is rejected where a description tells Claude to "pull
  behavioral instructions from external sources"
  (claude.com, *Connector pre-submission checklist*, read 2026-12-02).
  There a write's description states its effect, that it is not
  idempotent and that a call with no answer may have saved, and the
  confirm-first rule goes in the instructions or a skill. An
  organization connector added by URL meets no directory review, and
  one client's server appends confirm-first and never-retried wording
  to every write tool itself, never trusting a tool's own text for it
  (observed 2026-12-02, SDK 1.32.1). **For a write that must never run
  unasked in Claude Code, the server has a lever besides wording**: set
  `_meta["anthropic/requiresUserInteraction"]` to the JSON Boolean
  `true` in the tool's `tools/list` entry, and Claude Code prompts on
  every call, even in `acceptEdits`, `auto` and `bypassPermissions`
  modes and past a matching allow rule, with no "don't ask again". **In
  `dontAsk` mode, or a `-p` run with nothing to answer the prompt, it
  denies the call**; an `allow` from `--permission-prompt-tool` becomes
  a deny, the Agent SDK's `canUseTool` callback can approve, and Remote
  Control shows the full prompt in place of its one-tap approval. The
  page's use for it is a tool "whose permission prompt is itself the
  point" (code.claude.com, *MCP*, read 2026-12-05). The page speaks of
  Claude Code and the Agent SDK; no page read says claude.ai honours
  the key.
- **A companion plugin's skills, for workflow and domain knowledge.**
  "A connector on its own leaves Claude to work out your workflow from
  tool names. The skills are where you put the sequence of steps, the
  defaults, and what good output looks like", and a plugin that points
  at a connector's URL gives one set of tools, not two
  (claude.com, *Decide what to include in your plugin*, read 2026-12-02).
  One client's plugin holds skills alone: how the business defines its
  figures, which upstream object answers which question, and worked
  calls, with no `.mcp.json`, as the organization connector already
  reaches Claude Code (observed 2026-12-02). Packaging and versions
  are `ship-plugin`'s.
- **Skills the server serves, for workflow that ships with the server.**
  With Skills over MCP, "a server can provide skills alongside its
  tools", a claude.ai connector, a server you add and one from a plugin
  alike, and Claude Code names each `<server>:<skill>`, a connector's and
  a plugin server's prefixed (code.claude.com, *MCP*, read 2026-12-15).
  The server implements the Skills extension: it declares `resources` and
  `io.modelcontextprotocol/skills` in `server/discover`, answers
  `skills/list` and `skills/get` with each skill's frontmatter and a
  manifest of every file's size and SHA-256 digest, and serves the files
  by `resources/read`, on 2026-07-28 or later
  (MCP extensions, *Skills*, read 2026-12-05). **Claude Code loads them,
  and claude.ai chats load a connector's.** Claude Code does from v2.1.331,
  v2.1.347 for a connector's, in a terminal, JetBrains, VS Code, local
  desktop sessions, and cloud ones from claude.ai/code or the desktop or
  mobile app; never `claude -p`, routines, project threads or self-hosted
  ones. Chats do on paid plans, bar one outside the experience that combines
  chat and Cowork, one without a supported model, most on **Auto**, and any
  in an organization with a compliance setting such as HIPAA
  (claude.com, *Serve skills from your MCP server*, read 2026-12-22). Under a
  Team or Enterprise sign-in all are off until an Owner turns connectors' on
  and, for other servers, managed settings set `disableDirectMcpSkills` to
  `false`. **Anthropic scans some connectors' skills**, never other servers'
  (code.claude.com, *MCP*, read 2026-12-22). `deployment.md` § 6 has which,
  each session and limit, the server's rules and the TypeScript SDK's helper.
  **Against a companion plugin's skills**, the MCP page puts a skill the
  same for every user in the plugin, which server users must also install,
  and serves one that depends on the user's account; a skill in both
  shows twice, and a served one gets no `allowed-tools` or `!` commands
  (code.claude.com, *MCP*, read 2026-12-15). A served skill changes with
  the server's deploy and no plugin release, once any scan passes and chats
  catch up. **Only a plugin's skills load** in `-p` and CI runs, enabled by
  settings
  (code.claude.com, *Manage Claude Code plugins for your organization*, read 2026-12-05),
  and, added on claude.ai, in chats on Free or with Chat and Cowork separate
  (claude.com, *Plugin feature support across platforms*, read 2026-12-22),
  so workflow any of those need stays in the plugin. **Against a guide the
  server serves**, it arrives as a skill, not a tool description sending
  Claude elsewhere, and one built from the upstream's current definitions,
  stable from list to read, can publish an ordinary manifest, never the
  `"resources": "dynamic"` claude.com's page says not to send. The cost is
  approval: "A changed, added, or removed file revokes that approval"
  (MCP extensions, *Skills*, read 2026-12-05), and the terminal's
  **Allow this version**, "if shown", holds "until the skill's files
  change" (code.claude.com, *MCP*, read 2026-12-15). So each upstream
  change that alters the guide is approved again where a prompt shows,
  and a scanned connector's waits for its scan. Keep the guide a tool too,
  for chats and sessions that load no skill (claude.com's page, above).
- **A guide the server serves, only where tools arrive without a
  release**, defined in the upstream: one client's server answers a
  `<prefix>_tool_guide` call with each such tool's guide, and the tool's
  description names it
  (observed 2026-12-02, SDK 1.32.1, against a mock only). That
  description sends Claude elsewhere for instructions, so it suits an
  organization connector, never a directory one.

**Say which deployment answered.** Beside its instructions, one
client's server has a read-only tool returning its environment, tenant,
what it may read and write, and which upstream tools it offered or left
out and why; its companion skill calls that first and stops on the
wrong connector, since production and sandbox sit side by side
(observed 2026-12-02, SDK 1.32.1).

## 6. Test in two layers

`references/testing.md` has the suite, the probes and a symptom table.

- **Enforcement at the protocol.** Auth, grants, filters, allowlists,
  argument validation, injection and traversal are sent as JSON-RPC
  `tools/call` by `curl`, a script or the Inspector CLI with a test
  credential, and judged by the server's own record, a log or an audit
  row.
- **Experience through a Claude client.** Whether the descriptions pick
  the right tool, whether error text is actionable, multi-step use, with
  prompts that are not adversarial.
- **A model's refusal is no evidence about the server.** In one
  session a model client declined both security probes, so neither
  reached the gateway; the same probes by `curl` arrived and were
  refused with audit rows (observed 2026-10-26, 2.1.311). Through a
  client, "the bad thing did not happen" has two causes; a client test
  counts only where the server's record shows the call arrived.
- **An end-to-end suite runs the sign-in as Claude does** against a
  mocked upstream: discovery, registration, authorize, PKCE, token, then
  every tool through the SDK's HTTP client, asserting the exact tool
  list (observed 2026-11-13, SDK 1.32.1).

## 7. Deploy and roll out

`references/deployment.md` has each step.

- **Check three answers after every deploy**: the health endpoint, the
  protected resource metadata naming the public `/mcp` URL, and an
  unauthenticated `POST /mcp` answering `401` with that metadata's URL
  (observed 2026-11-13, SDK 1.32.1).
- **Admit both callers.** claude.ai, Desktop, Cowork and mobile reach
  the server from Anthropic's cloud (support.claude.com, read
  2026-11-16), whose outbound ranges are `160.79.104.0/21` and
  `153.61.208.0/20` (platform.claude.com, *IP addresses*, read
  2026-11-16). A server added by `claude mcp add` is reached from each
  person's machine, and one client's ingress had to admit its users'
  machines too (observed 2026-11-13, SDK 1.32.1). **A claude.ai
  connector, organization or personal, connects from Anthropic's
  servers wherever it is used, Claude Code included**; only a server in
  the Claude Code configuration, by `claude mcp add` or `.mcp.json`,
  connects from the machine. No page says the Claude Code case in one
  sentence: `claude mcp add --web` has a message reading `claude.ai
  connectors connect from Anthropic's servers`, its fix adding the
  server by `--transport http` instead
  (code.claude.com, *MCP*, read 2026-12-05), the troubleshooting page
  sets "the CLI and `curl` connect from your machine" against claude.ai
  connecting "from Anthropic's servers"
  (claude.com, *Troubleshoot your connector*, read 2026-12-05), and a
  self-hosted session's connector calls leave from Anthropic's
  infrastructure, "through `api.anthropic.com`", not the runner
  (code.claude.com, *Deploy self-hosted environments*, read 2026-12-05).
  So an IP allowlist for a server used only as a connector admits
  Anthropic's ranges; one also added by `claude mcp add` must admit each
  person's machine too, or stay off. The sign-in protects the data.
- **One deployment per environment**, each its own URL, credentials,
  store and connector, so a sandbox that may write and a production
  connector that may not share no setting (observed 2026-11-13, SDK
  1.32.1).
- **An Owner or Primary Owner adds it** under Organization settings >
  Connectors, and on Enterprise anyone with a custom role that includes
  Manage access to Libraries; then each person connects
  (support.claude.com, read 2026-11-16). Only "Use your own OAuth
  client" takes a client ID (same page), and behind Entra's `/v2.0` it
  is the only one that signs in: `references/auth.md` § 9.
- **Claude Code fetches organization connectors only under a claude.ai
  login**: not with `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`,
  `apiKeyHelper`, a third-party provider or a profile active, nor with a
  `claude setup-token` token in `CLAUDE_CODE_OAUTH_TOKEN`. **Cloud
  sessions ignore `disableClaudeAiConnectors`**; desktop local and SSH
  sessions obey it only from managed settings (v6.6395.0+) and a
  managed denylist (v19.9903.0+), not the allowlist, and no-sign-in
  connectors stay on. An organization's per-tool `blocked` removes a
  tool everywhere, `ask` prompts even under `bypassPermissions`, not
  in the desktop app (*MCP*, read 2026-12-15; `deployment.md` § 5).

## 8. Constraints

- **Never forward Claude's token upstream, nor an upstream token to
  Claude.** Each is issued for one audience.
- **Never count a model's refusal as a pass.** Send the probe at the
  protocol and read the server's record.
- **Never log a token or a request body.** Log a connection by an
  opaque ID where no identity is known.
- **No credential in a repo or a transcript.** Keep the upstream app's
  secret in a vault the host reads, deny Claude reads of local
  credential files, and gitignore them.
- **Cite a client's server by kind**, as this skill does: its hostnames,
  tenant and configuration names belong in its own repo.
