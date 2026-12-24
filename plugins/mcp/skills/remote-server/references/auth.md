# Auth for a hosted MCP server

Read from `SKILL.md` § 3, once the server's shape is chosen: a resource
server behind an identity provider that issues tokens for it, or the
server as its own authorization server in front of an upstream sign-in.
Every section below but § 9 applies to the second; § 1 to § 3, § 7 to
§ 9 and § 4's first two bullets to the first as well.

**Two ways in sit outside OAuth** (claude.com, *Authentication for
connectors*, read 2026-12-05):

- **A static credential, `static_headers`, on custom connectors on
  Free, Pro, Max, Ultra, Team and Enterprise plans**: the person who
  adds the connector enters an API key or bearer token once, and Claude
  sends it as a request header on every call. On Team and Enterprise an
  Owner adds the connector and enters it for everyone in the
  organization, so every member's requests carry the same key: it names
  the organization, never a person, and a tool that acts as the person
  needs OAuth. `authorization`, `x-api-key` and `x-auth-token` work for
  every connector, and any other header name needs approval from
  `mcp-review@anthropic.com` first; never read it from the URL.
- **No authentication, `none`**: anyone with the URL is let in. To
  leave some tools open and ask for sign-in on the rest, lazy
  authentication answers a protected call with § 1's 401.

## 1. Discovery

- **Protected resource metadata is required**: "MCP servers MUST
  implement the OAuth 2.0 Protected Resource Metadata ([RFC9728])
  specification", found by one of `resource_metadata` in
  `WWW-Authenticate` or the path-suffixed well-known URI
  (`/.well-known/oauth-protected-resource/mcp` for `/mcp`), else the
  root (MCP authorization, 2026-07-28, read 2026-11-16). Claude needs
  the header on the 401 (claude.com, *Authentication*, read
  2026-11-16), so send both.
- **Its `authorization_servers` must list the issuer first**: "If you
  list more than one, Claude uses the first entry and doesn't fall back
  to later entries" (claude.com, *Authentication*, read 2026-11-16).
- **Hosted Claude tries RFC 8414, then OpenID Connect discovery**:
  `/.well-known/oauth-authorization-server`, then
  `/.well-known/openid-configuration`, so a 404 on one is expected where
  the other answers; most hosted identity providers, Entra among them,
  serve only the second (claude.com, *Troubleshoot your connector*,
  read 2026-11-21).
- **An authorization server on another host is discovered from
  Anthropic's egress range too**, so a WAF or CDN in front of the
  identity provider must admit the range `deployment.md` § 1 names,
  even when the MCP server is reachable (claude.com, *Authentication for
  connectors* and *Troubleshoot your connector*, read 2026-11-21).
- **The 401 must come from HTTP, before the MCP SDK runs**: a
  `WWW-Authenticate` on a 200 is ignored, and a tool handler's answer
  is always a 200 (claude.com, *Authentication* and *Lazy
  authentication*, read 2026-11-16). **An invalid token gets the 401, an
  outage stays a 5xx.** Behind `requireBearerAuth` the verifier throws,
  for a token that is invalid, the invalid-token error its gate tests
  for; a missing scope is § 8's 403 instead. A plain
  error, such as a JWT library's own, answers `500`, so the verifier
  rethrows as invalid only what faults the token, never a failed
  signing-key fetch, which would send every connected person to sign in
  again (SDK `bearerAuth.ts`, `v1.x` and `main`, read 2026-12-22). The
  lazy authentication page's example server has its own gate, whose
  check returns `false` to refuse, and there a check that throws answers
  `500`, even for public tools, while Claude starts sign-in only on a
  `401` (claude.com, *Lazy authentication for MCP servers*, read
  2026-12-22).
- **Claude Code reads the resource metadata first**, then falls back to
  RFC 8414 metadata at `/.well-known/oauth-authorization-server`; its
  page names no OpenID Connect step, and `oauth.authServerMetadataUrl`
  points it at another metadata URL. It treats a 401 or a 403 as needing
  sign-in; for a server whose `Authorization` header is configured, in
  `headers` or a `headersHelper`, one while connecting is reported as
  failed instead, and one on a tool call flags the server in `/mcp`, a
  `headersHelper` first re-run and the call retried once
  (code.claude.com, *MCP*, read 2026-11-21). **Hosted Claude restarts
  sign-in on a 403 only for step-up**, and shows any other 403 as a
  terminal error: § 8.
- **The metadata's `resource` is the public URL**, so a server behind a
  proxy or on a custom domain is told its public URL; one client's
  server takes it as a setting and its deploy checks the metadata
  against it (observed 2026-11-13, SDK 1.32.1).
- **With no readable resource metadata, Claude takes the MCP server's
  origin as the authorization server**, so sign-in opens an `/authorize`
  that does not exist on the MCP host and fails there, or the connection
  fails as `Couldn't reach the MCP server` (claude.com, *Troubleshoot your
  connector* and *Authentication for connectors*, read 2026-11-21).
- **Claude caches discovery for about five minutes**: the resource
  metadata and the authorization server metadata it points to, one entry
  per URL shared by every user, staging and production apart. The first
  authorization after the window that re-runs discovery picks up a
  change for everyone, and a failed refresh serves the stale entry
  (claude.com, *Lazy authentication for MCP servers*, read 2026-11-21).
  So a changed `scopes_supported` or issuer reaches no one sooner.

## 2. Client registration

- **Claude uses CIMD only when both are advertised**: "Claude normally
  selects CIMD only when your authorization server metadata advertises
  both `"client_id_metadata_document_supported": true` and `"none"` in
  `token_endpoint_auth_methods_supported`, and otherwise falls back to
  DCR" (claude.com, *Authentication*, read 2026-11-16). **Where the
  metadata lists `private_key_jwt`, CIMD can be a confidential client**:
  Claude can present a second metadata document, its URL ending
  `/confidential_client`, and authenticate with a signed client
  assertion, on Enterprise Managed Auth exchanges even with `"none"`
  unlisted, and on other sign-ins **only for some servers**
  (claude.com, *Authentication*, read 2026-12-05). The 2026-07-28
  spec deprecates DCR for new implementations.
- **DCR registers a client on every fresh connection** (same page), so
  registrations need an expiry: one client's server drops a client
  unused for 30 days (observed 2026-11-13, SDK 1.32.1).
- **Behind Entra there is no DCR to fall back to**, and the discovery
  document of its `/v2.0` issuer advertises no CIMD either, so there
  the connector needs a client registered in the tenant; the OAuth 2.1
  profile identifier, which Microsoft's guide has the server advertise,
  advertises CIMD, though for `organizations` it does not reliably list
  `"none"`, which this section's first bullet needs beside it: § 9.
- **Admit only Claude's redirects.** Hosted apps: exactly
  `https://claude.ai/api/mcp/auth_callback`. Claude Code: a loopback
  redirect on any port, `http://localhost/callback` and
  `http://127.0.0.1/callback` matched with the port ignored (claude.com,
  *Authentication*, read 2026-11-16). One client's server refuses a
  registration naming any other URI, `InvalidClientMetadataError`, and
  also rejects a loopback URI carrying a username or password (observed
  2026-11-13, SDK 1.32.1).
- **No `client_credentials`**: Claude does not support a
  machine-to-machine grant (claude.com, *Authentication*, read
  2026-11-16).

## 3. The authorization request

- **PKCE S256 on every request**: Claude sends `code_challenge_method=S256`
  (claude.com, *Authentication*), and a spec client "MUST refuse to
  proceed" when `code_challenge_methods_supported` is absent from the
  metadata (MCP authorization, security considerations; both read
  2026-11-16).
- **Claude asks for the 401's `scope`**, from its `WWW-Authenticate`,
  else every scope in the resource metadata's `scopes_supported`, which
  can make the consent over-broad, and adds `offline_access` where the
  authorization server metadata lists it in `scopes_supported`, to get
  a refresh token (claude.com, *Authentication for connectors* and *Lazy
  authentication for MCP servers*, read 2026-11-21). Where the provider
  issues a refresh token only for `offline_access`, leaving it out of
  that list leaves Claude nothing to refresh with.
- **`resource` names this server** in both the authorization and token
  requests, as its canonical URI (MCP authorization, 2026-07-28, read
  2026-11-16), whose form § 4 gives.
- **2026-07-28 adds `iss`** to the authorization response, which a
  client validates per RFC 9207 (same page).
- **`/token` accepts form-encoded bodies**, and Claude waits 10 seconds
  for discovery, registration and token endpoints, 30 for a refresh,
  then fails the flow even if the server finishes later (claude.com,
  *Authentication*, read 2026-11-16). An upstream exchange inside
  `/token` spends from those 10 seconds.
- **Toward the upstream, the server is a client of its own**, with its
  own PKCE and `state`, its callback registered exactly as it sends it
  (observed 2026-11-13, SDK 1.32.1).

## 4. Tokens

- **Check the audience**: "MCP servers MUST validate that access tokens
  were issued specifically for them as the intended audience", and
  "MUST NOT accept or transit any other tokens" (MCP authorization,
  2026-07-28, read 2026-11-16). Claude sends `resource` as the
  canonical MCP URL, path kept: lowercase scheme and host, no trailing
  slash, fragment or default port. So compare `aud` with that canonical
  value, not byte for byte with what the person typed (claude.com,
  *Troubleshoot your connector*, read 2026-11-21). **That holds only
  where the issuer puts `resource` in `aud`, as Entra can for a v1.0
  token requested by the MCP URL: a v2.0 token carries the API's client
  ID there.** So a server behind Entra allows the client ID and its
  `api://` URI, and on v1.0 tokens the MCP URL as well, as § 9 says;
  allowing the MCP URL alone, it refuses every v2.0 token and Claude
  asks to reconnect after each call. In the SDK the check is
  `requireBearerAuth`'s `expectedResource`, one `URL` compared with the
  `resource` the verifier reports (SDK 1.32.1's `bearerAuth.d.ts`, read
  2026-12-04), so it cannot hold that list or a bare client ID: behind
  Entra the verifier checks `aud` against the list itself, and
  `expectedResource` stays unset. Where the check relies on
  `expectedResource`, in v2 with Express, `@modelcontextprotocol/express`
  before 2.0.2 drops it, so nothing is compared: 2.0.2 passes it on and
  needs `@modelcontextprotocol/server` 2.3.0 or later (npm,
  `@modelcontextprotocol/express` 2.0.1's and 2.0.2's `dist/index.mjs`
  and 2.0.2's `peerDependencies`, read 2026-12-04).
- **No passthrough, either way**: the upstream token is "a separate
  token, issued by the upstream authorization server" (same spec page).
- **Store server tokens as hashes and upstream tokens sealed.** One
  client's server mints random opaque tokens, keeps their SHA-256
  hashes, seals upstream tokens with AES-256-GCM under a key from the
  vault bound to the record's key, issues access tokens for 1 hour and
  refresh tokens for 30 days, rotated on use; every token of a
  connection dies with it, and revoking one revokes the upstream refresh
  token too (observed 2026-11-13, SDK 1.32.1). Changing the sealing key
  signs everyone out.
- **Claude refreshes on a 401, and up to five minutes before the stored
  expiry**, so the refresh endpoint answers a refresh token no longer
  valid `invalid_grant`, per RFC 6749, never `invalid_request` or a code
  of its own. The endpoint rotates refresh tokens for a public client, as
  DCR registers Claude and CIMD normally does, returning the new one in
  the response that voids the old (claude.com, *Authentication for
  connectors*, read 2026-11-21): the rotation on use above is what the
  spec asks of a public client.
- **Claude Code, refused a stored token, refreshes, reconnects and
  retries once**, flagging the server in `/mcp` only if that fails; with
  no refresh token it connects once without a token, and if that is
  refused `/mcp` shows the server needs authentication; to sign in
  again, run `/mcp`, select the server, and sign in from its menu. A
  connector a cloud session delivers is reconnected at
  claude.ai/customize/connectors instead
  (code.claude.com, *MCP*, read 2026-12-15).
- **The store is shared**, since any instance serves any request:
  registrations, pending authorizations (10 minutes), codes (1 minute,
  single use) and connections, each with an expiry, in table storage
  reached by managed identity; an in-memory store only for local runs
  (observed 2026-11-13, SDK 1.32.1).
- **A rolling upstream refresh token races between instances.** When
  each refresh returns a new refresh token and spends the old, save the
  new pair before using it, with a write conditional on the record's
  ETag; the instance that loses re-reads for a few seconds and uses the
  winner's, and only then ends the connection. Refresh within 5 minutes
  of expiry and after an upstream 401, deduplicated per connection in
  the process (observed 2026-11-13, SDK 1.32.1).
- **Tell a refused grant from an outage**: a 400 or 401 from the
  upstream token endpoint ends the sign-in, so the person reconnects;
  an outage keeps it (observed 2026-11-13, SDK 1.32.1).

## 5. The confused deputy

**A proxy is open to it when all four hold**: it uses a static client
ID with a third-party authorization server, lets MCP clients register
dynamically, the third-party server sets a consent cookie, and the proxy
has no per-client consent (MCP security best practices, read
2026-11-16). Then "MCP proxy servers MUST implement per-client consent":
keep a registry of approved `client_id` values per user and check it
before starting the upstream flow, match `redirect_uri` exactly, and
set `state` once, after consent (same page). Check whether the
upstream's sign-in sets such a cookie before deciding a consent screen
is moot.

## 6. Rate limits

**The v1 auth router rate-limits per IP by default**: authorize 100, and
token and revoke 50 each, per 15 minutes, register 20 per hour, each
switched off with `rateLimit: false` in its options (SDK `v1.x` source,
`src/server/auth/handlers/`, read 2026-11-16). claude.ai reaches a
server from a few shared addresses, so a per-IP limit throttles a whole
organization as one client; one client's server turns all four off
(observed 2026-11-13, SDK 1.32.1). The spec still asks servers to rate
limit tool invocations (MCP, *Tools*, read 2026-11-16): key a limit
by connection, not address.

## 7. The SDK pieces

| Piece | v1 (`@modelcontextprotocol/sdk`) | v2 (`@modelcontextprotocol/server`) |
| --- | --- | --- |
| Bearer gate | `requireBearerAuth` | `requireBearerAuth`, from `@modelcontextprotocol/express` or `/server` |
| Resource metadata only | `mcpAuthMetadataRouter` | `mcpAuthMetadataRouter` |
| Own authorization server | `mcpAuthRouter` over an `OAuthServerProvider` | frozen in `@modelcontextprotocol/server-legacy/auth` |
| Proxy to another OAuth server | `ProxyOAuthServerProvider` | frozen, as above |

Sources: SDK docs, *Authorization* (`main`), and the `v1.x` router's
doc comment, which says to use `mcpAuthMetadataRouter` "if your MCP
server is only a resource server" and that `mcpAuthRouter` "MUST be
installed at the application root" (read 2026-11-16).

**Rust's `rmcp` fills no row**: its `auth`, `auth-client-credentials-jwt`
and `auth-enterprise-managed` features build a client, `AuthClient` and
`AuthorizationManager` over `oauth2` and `reqwest`, and its Streamable
HTTP server reads no `Authorization` header (rmcp 3.15.0 source,
`src/transport.rs` and `src/transport/streamable_http_server/`, read
2026-12-15). The bearer gate, § 1's 401 and the metadata routes are the
server's own middleware in front of the SDK's service.

## 8. Step-up: a missing scope is a 403

**Hosted Claude re-authorizes on a 403 only with `WWW-Authenticate:
Bearer error="insufficient_scope"`**, then retries the same call with
the new token; any other 403 reaches the person as a terminal error
(claude.com, *Lazy authentication for MCP servers*, read 2026-11-21).
Send it from § 1's HTTP gate, as the 401, never inside a tool result.

- **Name every scope still needed in the 403's `scope`**, not only the
  missing one: Claude requests the union of that `scope` and the
  discovery scope, the 401's `scope` or else the resource metadata's
  `scopes_supported`, and scopes from an earlier step-up are not
  reliably carried forward. A 403 with `insufficient_scope` and no
  `scope` falls back to discovery's choice: the 401's `scope`, then the
  resource metadata's `scopes_supported`, then the authorization server
  metadata's (same page).
- **In Claude Code the call can fail instead**, `needs additional
  permissions` naming the scope, and `/mcp` then shows the server as
  needing authentication. Signing in again requests the scope the server
  named, unless `oauth.scopes` or `authServerMetadataUrl` is set, when
  it requests that setting's scopes instead, so a scope missing from a
  pinned `oauth.scopes` is added to the pin first (code.claude.com,
  *MCP*, § "Add a scope the server asks for", and *Error reference*,
  § "MCP server needs you to sign in again", read 2026-12-22).

## 9. Entra as the identity provider

**Entra refuses Claude's token request, `AADSTS9010010`, sometimes
shown as `invalid_target`, unless the MCP URL is an Application ID URI
on the API's app registration**: `identifierUris` in the manifest, under
Expose an API, matching the URL exactly, path included and no trailing
slash, since Claude sends that URL as `resource`. The default
`api://{client-id}` alone is not enough (claude.com, *Troubleshoot your
connector*, read 2026-11-21). The page's steps, cited, not run here:

1. **On a domain the tenant has not verified**, such as
   `*.azurewebsites.net`, set the manifest's
   `api.requestedAccessTokenVersion` to `2` before adding the URL (same
   page). Where the tenant's identifier-URI policy is on, which
   Microsoft enabled by default in some tenants, a v1.0 registration
   refuses such a URI, `Failed to add identifier URI {uri}. All newly
   added URIs must contain a tenant verified domain, tenant ID, or app
   ID`, and a v2.0 one is exempt; with it off, an `https://` URI can
   still need a verified domain (Learn, *Restrictions on identifier URIs
   of Microsoft Entra applications*, read 2026-11-21).
2. **That changes every caller's tokens for this API**: `iss` ends in
   `/v2.0`, `aud` becomes the API's client ID and `upn` is absent by
   default; while the URL stays registered, going back to v1.0 takes a
   tenant administrator's exemption. Where a caller cannot take v2.0,
   the page offers a registration for the MCP server alone, a custom
   domain verified in the tenant, or the `aud` optional claim with
   `use_guid`, which makes `aud` the API's client ID in every caller's
   access token (claude.com, *Troubleshoot your connector*, read
   2026-11-21).
3. **Add the MCP URL** under Expose an API as another Application ID URI
   (same page).
4. **Where the server checks the audience**, as App Service
   Authentication does, its **Allowed token audiences**, not Allowed
   client applications, take the API's client ID and its `api://` URI,
   and on v1.0 tokens the MCP URL as well (same page).
5. **With the client and the API registered apart**, the client holds an
   admin-consented permission for the API's scope (same page).

**The server's own side is Microsoft's guide for this case**, which
supports v2.0 access tokens only (Learn, *Secure a Model Context
Protocol server with Microsoft Entra ID*, read 2026-12-15). No live
sign-in was run here for any line below:

- **Set `api.requestedAccessTokenVersion` to `2` on the API's
  registration, on a verified domain too**: null, the default, means
  v1.0, whichever endpoint the client uses (Learn, *Understand the app
  manifest*, read 2026-12-16), and a v1.0 token fails the issuer and
  client checks below. Step 2 above says what that changes for the API's
  other callers.
- **Advertise the scope fully qualified, and expect it short**: the
  metadata's `scopes_supported` and the 401's `scope` carry the
  Application ID URI and the scope's name,
  `https://mcp.contoso.com/mcp/mcp.access`, while the token's `scp`
  holds `mcp.access` (same page). A server matching `scp` against the
  advertised string refuses every token.
- **Advertise Entra's OAuth 2.1 profile identifier in
  `authorization_servers`**,
  `https://login.microsoftonline.com/<tenant-id>/oauth21/2026-08`, the
  identifier alone, with no `/.well-known` path: "Its metadata includes
  the PKCE support that MCP clients check for before sign-in" (the
  guide, read 2026-12-19), and its discovery document adds
  `client_id_metadata_document_supported` to what `/v2.0`'s carries
  (Learn, *OAuth and OpenID Connect protocol versions and standards
  support*, read 2026-12-19). **It changes no access token**: `iss`
  keeps the `/v2.0` form, while this document's own `issuer` ends
  `/oauth21/2026-08` (observed 2026-12-15 by `curl`; the guide, read
  2026-12-19), so set the issuer the server expects to the `/v2.0` one:
  "Don't equate the versioned discovery identifier with the token's
  tenant-specific `/v2.0` issuer" (Learn, *Configure a client to use a
  Client ID Metadata Document*, read 2026-12-19). For `organizations`,
  validate it as the next bullet's Learn section says.
  **For a client registered in
  the tenant, the profile changes sign-in**: PKCE is required, the
  implicit and password flows are gone, and a redirect URI must match
  exactly, encoded characters included (Learn, *OAuth and OpenID
  Connect protocol versions*, § "What changes from v2.0", read
  2026-12-19). No page says whether Entra still ignores a loopback
  redirect's port there, which § 2's Claude Code redirect on any port
  needs, and no sign-in was run here: test a Claude Code `--client-id`
  sign-in against the profile before relying on it.
- **Name the tenant by its ID in `authorization_servers`, never its
  domain**: Entra's discovery document for `<name>.onmicrosoft.com`
  gives the ID form as its `issuer`, for the `/v2.0` and the versioned
  identifier alike (observed 2026-12-15 by `curl`, on one tenant), and
  a client "MUST NOT use the metadata" whose `issuer` differs from
  the identifier it built the URL from (MCP, *Authorization Server
  Discovery*, 2026-07-28, read 2026-12-15). So a domain-form entry fails
  every spec client at discovery, while the server's own validation,
  which takes the issuer from the `/v2.0` document it fetched, still
  passes. For a server any organization's people sign in to, the guide
  names `organizations` in the ID's place (read 2026-12-19). **Each
  token's `iss` then names the signer's own tenant**, so an issuer
  copied from either discovery document refuses every token: validate
  it as Learn's *Access tokens in the Microsoft identity platform*,
  § "Multitenant applications", says (read 2026-12-19). The CIMD bullet
  below weighs `organizations`' document.
- **Entra has no Dynamic Client Registration**: it "doesn't publish an
  RFC 7591 registration endpoint" (Learn, *Configure dynamic client
  registration*, read 2026-12-15), and its `/v2.0` document advertises
  no CIMD either (observed 2026-12-15 by `curl`). So behind that issuer
  the connector takes a client registered in the tenant: its client ID
  in the custom connector's dialog, with a secret only for a
  confidential client (claude.com, *Authentication for connectors*, read
  2026-12-15), and `--client-id` for Claude Code (code.claude.com,
  *MCP*, read 2026-12-15). A redirect URI under Web makes the
  registration confidential, refused without its secret as
  `AADSTS7000218`, and one under Mobile and desktop applications makes
  it public (Learn, *Error AADSTS7000218 when a confidential client
  application authenticates to Microsoft Entra ID*, read 2026-12-15).
  **A server still advertising `/v2.0` meets a second gap**: that
  document omits `code_challenge_methods_supported`, which § 3 has a
  spec client refuse, where the profile identifier's lists
  `["plain","S256"]` (observed 2026-12-15 by `curl`). The
  TypeScript SDK's client proceeds without the field and refuses only a
  list lacking S256 (SDK `client/auth.ts`, `v1.x` and `main`, read
  2026-12-15). Claude Code 2.1.348's binary holds the SDK's refusal,
  `Incompatible auth server: does not support code challenge method`,
  but not readably its condition, and no page says what either Claude
  does, so test a sign-in from each before keeping `/v2.0`.
- **Behind the profile identifier, Claude can sign in by CIMD, in
  public preview**, as `/v2.0` cannot: where CIMD "isn't discovered",
  Microsoft's fix is the versioned discovery document (Learn,
  *Configure a client to use a Client ID Metadata Document*, read
  2026-12-19). Microsoft lists Claude and Claude Code as tested CIMD
  clients, yet says to prefer a registered client where one is possible,
  and its
  preview processes no keys in a metadata document, so § 2's
  `/confidential_client` route has nothing to authenticate with (Learn,
  *Client ID Metadata Documents in Microsoft Entra ID*, read
  2026-12-15). One tenant's ID-form document there listed both values
  § 2 names in 8 fetches of 8, but `organizations`' listed `"none"` in
  only 3 of 8 (observed 2026-12-15 by `curl`, the same minute): fetched
  without it, § 2 has hosted Claude skip CIMD, and with no DCR the
  sign-in fails unless the connector holds a registered client ID.
  By default a user can grant a CIMD client only basic scopes, such as
  `openid` and `User.Read`, so an administrator approves the server's
  scope, or adds each Claude CIMD URL as an agent identity and grants it
  the scope before anyone connects (Learn, *Manage CIMD clients in
  Microsoft Entra ID*, read 2026-12-15). Microsoft's table gives two,
  `https://claude.ai/oauth/mcp-oauth-client-metadata` for Claude and
  `https://claude.ai/oauth/claude-code-client-metadata` for Claude Code
  (*Client ID Metadata Documents*), each its own app ID.
- **Expect a v2.0 token's claims, and check each**: `iss` is
  `https://login.microsoftonline.com/<tenant-id>/v2.0`, `aud` the API's
  client-ID GUID and `scp` the short scope; validate signature, issuer,
  audience, lifetime, tenant, client and permissions with a supported
  library (the guide). Its checklist adds `tid` as a tenant the server
  allows (Learn, *Secure a web API with Microsoft Entra ID*, read
  2026-12-15).
- **Require the delegated scope**: `scp` is "Only included for user
  tokens" (Learn, *Access token claims reference*, read 2026-12-15), and
  a daemon's app-only token comes without it (Learn, *Secure
  applications and APIs by validating claims*, § "Validate the actor",
  read 2026-12-15). So a server checking signature, issuer and audience
  alone admits an app-only token: answer a token lacking the scope 403,
  with § 8's `insufficient_scope`, and admit an app role in `roles` only
  on purpose, as the guide's policy does.
- **Check the client, `azp` on v2.0 tokens, against the clients the
  server admits**: the guide names the client among its checks, its
  checklist asks that "The authorized-party claim identifies an allowed
  client or blueprint where the API restricts callers" (*Secure a web
  API*), and `azp` "may be used in authorization decisions" (*Access
  token claims reference*). The allowlist holds each registered client's
  Application (client) ID and each CIMD client's app ID, which Entra
  derives from its CIMD URL and shows in sign-in logs (*Manage CIMD
  clients*), so Claude and Claude Code take two entries; ask the
  tenant's administrators which route they chose before filling it.
