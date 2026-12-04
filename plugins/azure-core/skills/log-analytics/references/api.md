# The Logs query API: request, response, errors, limits, access

What the skill's steps rest on, for a case they do not cover. Pages, read
by `microsoft-learn-mcp` on each token's date, named in each line's token
by the last part of the path:
[request-format](https://learn.microsoft.com/azure/azure-monitor/logs/api/request-format),
[response-format](https://learn.microsoft.com/azure/azure-monitor/logs/api/response-format),
[timeouts](https://learn.microsoft.com/azure/azure-monitor/logs/api/timeouts),
[overview](https://learn.microsoft.com/azure/azure-monitor/logs/api/overview),
[access-api](https://learn.microsoft.com/azure/azure-monitor/logs/api/access-api),
[manage-access](https://learn.microsoft.com/azure/azure-monitor/logs/manage-access),
[azure-monitor-rest-api-index](https://learn.microsoft.com/azure/azure-monitor/fundamentals/azure-monitor-rest-api-index),
[azure-resource-queries](https://learn.microsoft.com/azure/azure-monitor/logs/api/azure-resource-queries),
[service-limits](https://learn.microsoft.com/azure/azure-monitor/fundamentals/service-limits),
[data-ingestion-time](https://learn.microsoft.com/azure/azure-monitor/logs/data-ingestion-time).

## Request

- **The endpoint is `https://api.loganalytics.azure.com/v1/workspaces/<workspace-guid>/query`**,
  its version in the path and no `api-version` parameter
  (request-format, read 2026-11-17); Learn's `az rest` samples there
  call the older `api.loganalytics.io` host, which this skill keeps.
  `api.loganalytics.io` "is being replaced by
  `api.loganalytics.azure.com`" and stays supported "for the
  foreseeable future" (access-api, read 2026-11-17).
- **The token's audience is `https://api.loganalytics.io`**, Logs
  query's for either host (azure-monitor-rest-api-index, read
  2026-12-03), passed to `az rest` as `--resource`, as Learn's POST
  sample does with the `.io` host (request-format, read 2026-11-17).
  access-api names `https://api.loganalytics.azure.com` as a client
  credential's audience, and its own token requests further down ask
  for the `.io` one (access-api, read 2026-12-03); the skill keeps the
  `.io` audience with the `.io` host. For the
  `api.loganalytics.azure.com` host, `az` warns
  `Can't derive appropriate Azure AD resource from --url`, so without
  `--resource` it sends no token (observed 2026-11-17, azure-cli 2.90.0).
- **`<workspace-guid>` is the workspace's `customerId`**, not its ARM
  resource ID.
- **GET takes `query`, `timespan` and `workspaces` in the query string;
  POST takes them in a JSON body with `Content-Type: application/json`**
  (request-format, read 2026-11-17). The skill posts, so the KQL is in a
  file and on no command line.
- **`timespan` is an ISO 8601 duration, `PT12H`, or a `start/end`
  interval.** Omitted, the query covers all data; given in both the
  query string and the body, the two intersect (request-format, read
  2026-11-17). A KQL time filter applies on top of it, as the SDK's
  `QueryTimeInterval` says: "applied in addition to any that are
  specified in the query expression" (reported:
  `@azure/monitor-query-logs`, 2026-11-17). An interval of two `Z` times ran (observed 2026-11-17,
  azure-cli 2.90.0).
- **`workspaces` names further workspaces for one query**
  (request-format, read 2026-11-17); its form beyond the name was not
  drilled.
- **A query runs 3 minutes by default and 10 at most; `Prefer:
  wait=<seconds>` sets it, and past it the API answers `504`**
  (timeouts, read 2026-11-17). Learn's `az rest` sample passes it as
  `--headers "Prefer=wait=30" "Content-Type=application/json"`.
  `az monitor log-analytics query` cannot set it (timeouts, read
  2026-11-17).

## Response

- **`tables` holds each result set**, each with `name`, `PrimaryResult`
  for the first, `columns` of `name` and `type`, and `rows` as arrays in
  column order (response-format, read 2026-11-17).
- **A fatal error returns an error status and an `error` object; a
  partial one returns `200` with the tables and an `error` whose code is
  `PartialError`** (response-format, read 2026-11-17): the rows may be
  incomplete, so read `.error` on every `200`.
- **`204` means the workspace has no data; an empty `200` means a POST
  arrived without a JSON body or its `Content-Type`** (timeouts, read
  2026-11-17). Either leaves the output file empty.
- **`az rest` turns an error status into exit 1 and one stderr line**,
  `ERROR: <reason>(<the error object as JSON>)`, with nothing on stdout
  (observed 2026-11-17, azure-cli 2.90.0).

## Errors

From timeouts § "Common API errors", read 2026-11-17, bar the two inner
codes marked observed:

| Status | Code | Means | Do |
| --- | --- | --- | --- |
| 400 | `BadArgumentError`, inner `SyntaxError`, `SYN0002` | the KQL does not parse; `line` and `pos` name the token (observed 2026-11-17, azure-cli 2.90.0) | fix the KQL at that token |
| 400 | `BadArgumentError`, inner `SemanticError`, `SEM0100` | a table or column does not exist here (observed 2026-11-17, azure-cli 2.90.0) | `summary` lists the tables that hold rows; the resource may not send that table |
| 401 | `AuthenticationFailed` | no valid token | `az account show`; `az login` is the user's |
| 403 | `InvalidAuthenticationToken` | the token is malformed or expired | sign in again |
| 403 | `InvalidAuthenticationTokenAudience` | the token is for another resource | pass `--resource https://api.loganalytics.io` |
| 403 | `InsufficientAccessError` | the caller lacks query access | the role, below; a client credential on the direct endpoint shows inner `UnauthorizedClient` |
| 404 | `PathNotFoundError` | the path is wrong | check the URL holds `customerId`'s GUID |
| 429 | | throttled or queued too long | wait, then run one query at a time |
| 504 | | the query outran its wait | `Prefer=wait=600`, or narrow the window |

## Limits

From service-limits, read 2026-11-17: at most 500,000 records and about
100 MiB returned, 10 minutes of run time, 200 requests per 30 seconds
per Microsoft Entra user or client IP, and 5 concurrent queries per
user, 2 on Basic and Auxiliary tables, a query queued past 3 minutes or
behind 200 others answered `429`.

**Logs arrive late**: resource logs, `FunctionAppLogs` among them, are
usually queryable 3 to 10 minutes after the event (data-ingestion-time,
read 2026-11-17), and Application Insights telemetry a few minutes after
(reported: `microsoft/azure-skills` `azure-diagnostics`, 2026-11-17). An
empty result for the last minutes is no proof that nothing happened.

## Access

From manage-access and access-api, read 2026-11-17:

- **Querying needs `Microsoft.OperationalInsights/workspaces/query/read`**,
  and `query/*/read` for every table; the built-in Log Analytics Reader
  role carries both. Reader holds them through `*/read` (manage-access,
  read 2026-12-03), and queried a workspace by the skill's call,
  inherited from a management group (observed 2026-12-03, azure-cli
  2.90.0).
- **A workspace may allow resource-context access**, where a caller
  holding `Microsoft.Insights/logs/*/read` on a resource reads that
  resource's rows, set by the workspace's
  `enableLogAccessUsingOnlyResourcePermissions`. **The skill's
  `/v1/workspaces/<workspace-guid>/query` is workspace-context**: a
  resource's own logs take `/v1/subscriptions/…/query`
  (azure-resource-queries, read 2026-12-03), and a caller holding only
  resource permissions reaches a workspace in resource context alone
  (manage-access, read 2026-12-03), so the skill's query refuses it:
  it needs the role above.
- **A new role can take several minutes to apply**, so a `403` just
  after a grant may clear by itself (overview, read 2026-11-17).

Granting the role, and a `401` or `403` this table does not explain,
are the `access` skill's.
