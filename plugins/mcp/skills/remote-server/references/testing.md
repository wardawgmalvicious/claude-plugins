# Testing a hosted MCP server

Read from `SKILL.md` § 6. Three kinds of test, each answering what the
others cannot: an automated suite in CI, probes of enforcement at the
protocol, and experience through a Claude client.

## 1. The end-to-end suite

**Run the sign-in the way Claude does, against a mock of the upstream.**
One client's suite starts a mock of the upstream identity service and
API and the built server on free ports with an in-memory store, then
signs people in by plain `fetch` with `redirect: "manual"`: the
resource and authorization server metadata, `/register`, `/authorize`
through the mock's sign-in page, PKCE, and `/token` with `resource` set
to the `/mcp` URL. It then drives every tool with the SDK's `Client`
over `StreamableHTTPClientTransport`, passing the bearer in
`requestInit.headers` (observed 2026-11-13, SDK 1.32.1).

**The mock records what the real upstream would.** It signs in a named
test user at once or refuses one, checks PKCE, rolls refresh tokens,
counts revocations, accepts only tokens it issued, and records whose
token each API request came with; helpers expire a person's access
token or kill their refresh token (observed 2026-11-13, SDK 1.32.1).
The checks that record makes possible:

- two people kept apart: each request upstream carries its own
  person's token;
- refresh rotation, a refresh the upstream refuses, and revocation;
- the startup refusals of unsafe settings;
- the retry after an upstream 401;
- caps and a flagged truncation;
- every allowlist, and an error surfaced as `isError`;
- **the exact tool list**, so a tool added or renamed fails the suite
  until the list is changed with it.

**Name the test files.** A bare `node --test` also ran the suite and
the mock as one opaque test each (observed 2026-10-22, Node 24).

**In v2, test in process**: the SDK's testing guide drives
`handler.fetch` through a real `Client` and `StreamableHTTPClientTransport`
with no port (SDK docs, *Testing*, read 2026-11-16).

## 2. Probes at the protocol

**A probe is judged by the server's record, never by an answer
alone.** Send it without a model in the path, then find it in the
server's log or audit row; a probe with no record did not arrive.

**The Inspector CLI is the shortest client**, since it speaks the
transport's handshake and headers for either era:

```bash
npx @modelcontextprotocol/inspector --cli https://<host>/mcp --transport http \
  --header 'Authorization: Bearer <test token>' \
  --method tools/call --tool-name <tool> --tool-arg <name>=<value> --format json
```

It exits 3 on a 401 or 403, 5 on an `isError` result or an unknown
tool and 11 on a 429, so a script asserts by exit code; with no
`--header` it runs the OAuth flow in a browser, and `--stored-auth-only`
fails at once instead, for CI. `--protocol-era legacy|auto|modern`
picks the revision; the default is `legacy` (Inspector docs, *CLI* and
*Recipes*, read 2026-11-16). Never put a credential in the URL.

**Claude Code holds to one era by `MCP_PROTOCOL_NEGOTIATION`**, set
before it starts: `legacy` keeps it on the older revision, and `auto`
asks each HTTP, stdio or claude.ai connector server for the newer one,
though a feature flag Claude Code fetches can still hold a given server
back. With the variable unset, Claude Code can skip asking a stdio
server for 7 days, for example after the server exits when asked.
**Never test the older revision by `MCP_SDK_GENERATION=v1`**: from
v2.1.323 it starts a compatibility mode with weaker sign-in checks and
no MCP tasks (`SKILL.md` § 1), and `auto` does nothing there. To see
which mode a session ran in, start it with `claude --debug-file <file>`
and search that file for `mcp runtime arm`: in compatibility mode the
line ends `(source: env_v1_compat)`
(code.claude.com, *MCP*, read 2026-12-22).

**By `curl`**, the 2026-07-28 body is a JSON-RPC `tools/call` with
`params.name`, `params.arguments` and a `_meta` naming the protocol
version, client info and capabilities, sent with `MCP-Protocol-Version`,
`Mcp-Method` and `Mcp-Name` headers that match it (MCP, *Streamable
HTTP*, read 2026-11-16). A 2025-era server takes the headers and
handshake its revision's transport page names; read that page before
hand-writing one.

**What to probe**, each with a test credential and on a sandbox
deployment:

| Probe | Expected answer | Expected record |
| --- | --- | --- |
| No token, or a malformed one | `401`, `WWW-Authenticate` naming the metadata | the 401 |
| A token issued for another resource | `401` | the audience refusal |
| A tool the role may not call, a field it may not see, a name off the allowlist | `isError` naming the rule | a denial row |
| Bad arguments: `1/../../products/1`, `..%2fproducts%2f1`, `1?x=1`, `1.5` for an integer id | `isError`, a type error | a bad-arguments row |
| A write tool on a read-only deployment | absent from `tools/list` | none |
| `GET` or `DELETE` on `/mcp` | `405` | none |
| `/register` with a redirect URI not Claude's | refused | the refusal |

The bad arguments are those one session sent by `curl` to a gateway,
each refused as `argument "userId" must be of type integer` with a
`denied_bad_args` audit row (observed 2026-10-26, 2.1.311).

## 3. Experience through Claude

**Add the server as a connector and use it as a person would.** For a
server on a laptop, expose it through a tunnel; with the SDK's
`createMcpExpressApp()`, its DNS-rebinding guard accepts only
`localhost`, `127.0.0.1` and `[::1]` in `Host`, so add the tunnel's
hostname to its allowed hosts or it answers `403 Invalid Host`, and
keep authentication on while tunnelling (claude.com, *Test your
connector*, read 2026-11-16). In Claude Code, `claude mcp add
--transport http <name> <url>`, then `/mcp` to sign in
(code.claude.com, *MCP*, read 2026-11-16).

Judge: whether the descriptions lead to the right tool, whether an
error's text leads to a fix, and multi-step use, with prompts that are
not adversarial. **Leave security to § 2**: in § 2's session the model
declined both security probes, citing the role and calling a value a
path traversal, so neither reached the gateway (observed 2026-10-26,
2.1.311). Whether that repeats across models was not checked.

**Two people, before production**: connect a sandbox deployment as two
different upstream users and check each sees only what the upstream
allows them and that a write lands under the person who made it
(observed 2026-11-13, SDK 1.32.1).

## 4. Symptoms

| What you see | Usually |
| --- | --- |
| Claude never offers sign-in; tools fail | The 401 comes from a tool handler, as a 200, or lacks `WWW-Authenticate` (`auth.md` § 1) |
| Claude asks to reconnect after every call | Tokens are not shared between instances, or the access token outlives nothing: check the store and the expiry. Or no refresh token came: `offline_access` missing from the authorization server metadata's `scopes_supported` (`auth.md` § 3) |
| Sign-in ends at the upstream's page with no callback in the server's log | The upstream refused the person, as an account missing on that deployment's tenant did (observed 2026-11-13, SDK 1.32.1) |
| Sign-in opens `/authorize` on the MCP server's own host and fails | Claude could not read the resource metadata (`auth.md` § 1) |
| Works in Claude Code or the Inspector; claude.ai fails "Authorization with the MCP server failed" | The registered URL answers a `3xx` to another host, and Claude drops `Authorization` on the redirect: `curl -sI` the URL for the `3xx` and its `Location`, and register the target (`deployment.md` § 2; claude.com, *Troubleshoot your connector*, read 2026-12-05) |
| `AADSTS9010010` or `invalid_target` at Entra's token request | The MCP URL is not an Application ID URI on the API's registration (`auth.md` § 9) |
| A 403 shows as an error, with no re-authorization | The 403 lacks `WWW-Authenticate: Bearer error="insufficient_scope"`, or the client is Claude Code (`auth.md` § 8) |
| A discovery change not picked up | Claude's discovery cache (`auth.md` § 1) |
| `Invalid Host: <hostname>`, 403 | The SDK's localhost guard behind a tunnel or proxy |
| `Forbidden: Host header is not allowed`, 403, from a Rust server | `rmcp`'s `StreamableHttpServerConfig` admits only `localhost`, `127.0.0.1` and `::1` until `with_allowed_hosts` names the public host; the call replaces that list, so list loopback too where local tests still reach the server, and a tunnel's hostname where one does. It checks no `Origin` until `with_allowed_origins` sets a list, or `enforce_origin_validation` turns the check on with an empty one, refusing every `Origin` sent (rmcp 3.15.0 source, `src/transport/streamable_http_server/tower.rs`, read 2026-12-15). Test one Host served and another refused (observed 2026-12-15, rmcp 3.15.0) |
| 403 on Claude's requests only | An Origin check stricter than Claude's requests (claude.com, *Test your connector*, read 2026-11-16) |
| A sign-in that works alone fails under load from claude.ai | The auth router's per-IP rate limits (`auth.md` § 6) |
| A sign-in times out though the server completes it | An endpoint past Claude's 10 seconds (`auth.md` § 3) |
| A result replaced by a saved file's path, in Claude Code only | A successful text result past 25,000 tokens (`MAX_MCP_OUTPUT_TOKENS`), or, in the foreground, past 50,000 characters whatever its tokens; a tool's `_meta["anthropic/maxResultSizeChars"]` replaces both for its text with the value it declares, up to 500,000 (code.claude.com, *MCP*, read 2026-11-21) |
| A Claude Code request fails with no answer | No first response byte within the greatest of 60 seconds, the tool timeout and `MCP_TIMEOUT` (code.claude.com, *MCP*, read 2026-11-21) |
| A Claude Code call aborts after 5 minutes | No response and no progress notification for the idle window, 5 minutes for an HTTP server (`CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT`): a long tool sends progress, or answers with an MCP task, after which the call's limits stop unless Claude was set to wait (code.claude.com, *MCP*, read 2026-11-30) |
| `Unsupported result type 'task' for tools/call` | A task answer to a request without the tasks extension, or one with no `taskId` or no valid `status`; before Claude Code v2.1.317, also one missing `createdAt`, `lastUpdatedAt` or `ttlMs`, or with `pollIntervalMs` set to `null` (code.claude.com, *MCP*, read 2026-11-30) |
| `MCP server "<name>" returned a malformed task handle for tool "<tool>"` | A `taskId` that is not at most 1,024 printable ASCII characters with no spaces: too long, or holding a space, a non-ASCII or a control character; before Claude Code v2.1.332 the limit was 128, so keep IDs within 128 for those versions (code.claude.com, *MCP*, read 2026-12-05) |
| A task's result reaches a cloud session or claude.ai chat late | Checks there follow a `pollIntervalMs` from 1000 to 30000, at most 10 seconds apart with none sent, slow to every 10 seconds once a task is a minute old and every 30 after 10 minutes, and can follow a value above 30000 as sent: stay at 30000 or below. Tracking ends at seven days, the job perhaps still running (code.claude.com, *MCP*, read 2026-12-05) |
| A large result fails in Claude Code | One response body or stream event past 16 MiB after decompression: paginate (code.claude.com, *MCP*, read 2026-11-21) |
| Claude sees only an error's start and end | `isError` text past about 11,000 characters keeps its first and last 5,000 (code.claude.com, *MCP*, read 2026-11-21) |
