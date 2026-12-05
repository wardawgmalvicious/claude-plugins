---
name: log-analytics
description: "Queries an Azure Monitor Log Analytics workspace read-only by az rest against the Logs query API (api.loganalytics.io/v1/workspaces/{workspace-guid}/query), no CLI extension needed. Finds the workspace GUID (customerId) from its name or a Function app's Application Insights resource, writes the KQL to a file and posts it as a JSON body, prints the PrimaryResult table as TSV, and reads a PartialError, a 204 and the API's errors: BadArgumentError, SYN0002, SEM0100, InsufficientAccessError, InvalidAuthenticationTokenAudience, PathNotFoundError, 429, 504. Carries KQL templates for a Function app's logs (AppRequests failures, AppExceptions by ProblemId, AppTraces warnings, everything around a timestamp, one OperationId, executions parsed from Executed traces, FunctionAppLogs) and for an App Service web app's restarts, outages and slow starts (AppServicePlatformLogs, AppServiceHTTPLogs, AppServiceConsoleLogs). Never writes to Azure, installs an extension or suggests an allow rule for az rest."
when_to_use: "Use when asked to read, query or search Log Analytics, Application Insights, or a Function app's or App Service web app's logs from the terminal, to run KQL against a workspace, to find why a function failed or a web app restarted or stopped answering, or when az monitor log-analytics query is missing or wants an extension, or when asked for an allow rule so its az rest queries stop prompting for permission. Not for a Fabric Eventhouse or KQL database (rti-items) or granting Log Analytics Reader (access)."
# model: inherit  # any model: value blocks Copilot slash invocation
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Log Analytics: query a workspace's logs, read-only

Runs KQL against a Log Analytics workspace through the Azure Monitor Logs
query API, by one `az rest` call per query, and prints the result as
TSV. It needs no CLI extension: `az monitor log-analytics query` is not
in core `az`, which lists only `cluster`, `query-pack` and `workspace`
under `az monitor log-analytics` (observed 2026-11-17, azure-cli 2.90.0),
and installing the extension is a write to the user's CLI that this
skill never makes.

**Drilled from Microsoft Learn, local `az` 2.90.0 and Microsoft's public
demo workspace on 2026-11-17.** The call, the TSV and the error shapes
ran against the demo workspace with its key. Step 1's lookup and step
3's call, `--resource` as written, ran with a user's token against a
real workspace, about twelve queries, `union isfuzzy=true` and `bin()`
among them, by a caller holding only Reader (observed 2026-12-03,
azure-cli 2.90.0).

Detail lives in `references/`: `api.md` (the request and response, the
error codes with what to do, the limits, the access a query needs),
`queries.md` (KQL templates for a Function app's logs) and
`app-service.md` (KQL templates for an App Service site's restarts,
outages and starts, with what its three tables told in one estate).
Each cites the Learn page behind its claims. Past them, Learn, by
`microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no
server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented,
read 2026-11-07). A live page that contradicts a line here wins: say so,
act on the page, and route the fix by `capture-learning`, bar a dated
measured line that names the page it overrules and the call that
measured it, which a page changed since its date sends back to
re-measure. An observed claim is cited or marked pending a doc check,
and stands, marked observed, only where no page covers it.

**Not here.** A Fabric Eventhouse or KQL database, which is
`rti-items`'. Granting a role, and a `401` or `403` past `api.md`'s
table, which are `access`'. The Application Insights query API and a
classic Application Insights resource's own tables. Basic and Auxiliary
table plans, search jobs and restores. Any write to Azure.

## 1. Pin the tenant, then find the workspace GUID

**Pin the tenant before any `az` call**, as `access` says: set
`AZURE_CONFIG_DIR` to the directory kept for that tenant, since unset it
is the shared `~/.azure`, then check `az account show`. Where a
user-scope `CLAUDE.md` names a directory per tenant, take that one.

**The API takes the workspace's GUID, its `customerId`, never its ARM
resource ID**
([request-format](https://learn.microsoft.com/azure/azure-monitor/logs/api/request-format),
read 2026-11-17). From the workspace's name and resource group:

```bash
az monitor log-analytics workspace show -g <resource-group> -n <workspace> --query customerId -o tsv
```

That is Learn's own lookup, in its Container Apps and Container
Instances samples (read 2026-11-17); `--ids <workspace-resource-id>`
replaces `-g` and `-n`.

**From a Function app, go through its Application Insights resource**,
whose `WorkspaceResourceId` names the workspace (Learn's
`containers/kubernetes-open-protocol` sample, read 2026-11-17). List
the resource group's Application Insights resources, then read the one
the app uses:

```bash
az resource list -g <resource-group> --resource-type Microsoft.Insights/components --query "[].name" -o tsv
az resource show -g <resource-group> -n <app-insights> --resource-type Microsoft.Insights/components --api-version 2020-02-02 --query properties.WorkspaceResourceId -o tsv
```

Then `workspace show --ids` with that ID. `az monitor app-insights` is
an extension too, absent from core (observed 2026-11-17, azure-cli
2.90.0). **An empty `WorkspaceResourceId` is a classic resource**, whose
telemetry this skill does not query (reported: `microsoft/azure-skills`
`azure-diagnostics`, 2026-11-17). `FunctionAppLogs` follows the app's
diagnostic setting instead
([monitor-functions](https://learn.microsoft.com/azure/azure-functions/monitor-functions),
read 2026-11-17), whose `workspaceId` names its workspace; with none,
stop and say so. The `--query` path is untried against a real app
(2026-11-17):

```bash
az monitor diagnostic-settings list --resource <function-app> --resource-group <rg> --resource-type Microsoft.Web/sites --query "[].workspaceId" -o tsv
```

**Name the app, not its resource ID**, from Git Bash: the ID's leading
`/` is rewritten into a path under the Git install, and az answers
`ERROR: usage error: --resource ID | --resource NAME ...`, naming no
path (observed 2026-12-04, azure-cli 2.90.0).
`MSYS2_ARG_CONV_EXCL='/subscriptions'` on the command keeps the ID whole.

**An App Service site's tables follow its diagnostic setting too**
([monitor-app-service](https://learn.microsoft.com/azure/app-service/monitor-app-service),
read 2026-12-03): the same command, on the site's name.

**Read no app settings to find it**: their values print in full.

## 2. Write the query and its body

**Write the KQL with the Write tool to `<scratchpad>/query.kql`**, from
a template in `references/queries.md` or `references/app-service.md`,
or whole. Then build the body:

```bash
b=; jq -b -n 1 >/dev/null 2>&1 && b=-b
jq $b -n --rawfile q "<scratchpad>/query.kql" --arg t "PT1H" '{query: $q, timespan: $t}' > "<scratchpad>/body.json"
```

**The KQL reaches no command line**, `jq`'s included, so its quotes and
pipes need no escaping and its length meets no argument limit (observed
2026-11-17, jq 1.8.2). `-b` stops native Windows `jq` writing CRLF, and
the first line passes it only to a jq that takes it, on any OS: jq added
it in 1.7, and 1.6's option parser has none, so an older jq rejects it
(jq's NEWS.md and 1.6's `src/main.c`, read 2026-12-03).

**Always pass a `timespan`**: omitted, the query reads all data
([request-format](https://learn.microsoft.com/azure/azure-monitor/logs/api/request-format),
read 2026-11-17). It is an ISO 8601 duration, `PT6H` or `P1D`, or a
`start/end` pair of UTC times ending `Z`. Times in results end `Z` too
(observed 2026-11-17, azure-cli 2.90.0): say a moment in UTC, and
convert the user's local time before writing it.

**Spell the scratchpad as a Windows path, `C:/…`, wherever `az` reads
it**: `az` is a native program, and the demo runs read `@C:/…` bodies
(observed 2026-11-17, azure-cli 2.90.0).

## 3. Run it

```bash
az rest --method post --url "https://api.loganalytics.io/v1/workspaces/<workspace-guid>/query" --resource "https://api.loganalytics.io" --headers "Content-Type=application/json" --body "@<scratchpad>/body.json" --only-show-errors > "<scratchpad>/result.json"
```

**This is Learn's POST sample, host and `--resource` paired**
(request-format, read 2026-11-17): the token's audience is
`https://api.loganalytics.io`. `api.loganalytics.azure.com` is the newer
host, but `az` derives no token resource from it (observed 2026-11-17,
azure-cli 2.90.0), so keep the pair as written.

**A query that may run past 3 minutes adds `"Prefer=wait=600"`** to
`--headers`, beside the `Content-Type`: 3 minutes is the default and 10
the most, and past its wait the API answers `504`
([timeouts](https://learn.microsoft.com/azure/azure-monitor/logs/api/timeouts),
read 2026-11-17).

**Each query asks the user's permission, and that stays so.** No allow
rule makes `az rest` read-only: given `--method get` then `--method
post`, `az` sends the last, so a rule on a GET prefix approves a write,
and `--resource` attaches the token to whatever host `--url` names
(observed 2026-10-27, azure-cli 2.90.0). Suggest no rule for it.

## 4. Read the result

```bash
b=; jq -b -n 1 >/dev/null 2>&1 && b=-b
jq $b -r '.tables[0] | (.columns | map(.name)), .rows[] | @tsv' "<scratchpad>/result.json"
jq $b -c '.error // empty' "<scratchpad>/result.json"
```

The first prints a header and the rows, a tab or newline inside a cell
escaped as `\t` or `\n` (observed 2026-11-17, jq 1.8.2). The second
prints nothing on a full result; **a `PartialError` arrives with a
`200` and tables that may be incomplete**
([response-format](https://learn.microsoft.com/azure/azure-monitor/logs/api/response-format),
read 2026-11-17): report it beside the rows. After a `union
isfuzzy=true`, read each `details[].innererror.message`: one reading
`Failed to resolve table …` names a table the union dropped, as the
workspace lacks it or the caller cannot read it
([union operator](https://learn.microsoft.com/kusto/query/union-operator),
read 2026-12-03), and any other entry is a real partial failure.
**Neither a missing `error` nor entries that all name a table shows
every parenthesized leg ran**: one with a bad column is dropped
silently, so run alone a leg that returned nothing
(`references/queries.md` § "summary").

- **An empty `result.json` is a `204`, a workspace with no data, or an
  empty `200`**, a POST without its JSON body or `Content-Type`
  (timeouts, read 2026-11-17). Check the body file before blaming the
  workspace.
- **No rows for the last few minutes proves little**: resource logs are
  usually queryable 3 to 10 minutes after the event
  ([data-ingestion-time](https://learn.microsoft.com/azure/azure-monitor/logs/data-ingestion-time),
  read 2026-11-17).
- **A result caps at 500,000 records and about 100 MiB**
  ([service-limits](https://learn.microsoft.com/azure/azure-monitor/fundamentals/service-limits),
  read 2026-11-17): summarize or `take` before printing, and never page
  a large table into the conversation.
- **A failed query exits 1** with one stderr line, `ERROR: Bad
  Request({…})`, and nothing on stdout. The innermost `code` says why:
  `SYN0002` is a parse error at the `line` and `pos` it names, `SEM0100`
  a table or column the workspace lacks (observed 2026-11-17, azure-cli
  2.90.0). `api.md`'s table has every code and what to do.

## 5. A Function app's logs, and an App Service site's

**A workspace-based Application Insights resource writes `AppRequests`,
`AppDependencies`, `AppTraces` and `AppExceptions`**, filtered by
`AppRoleName`, and `FunctionAppLogs` exists only where a diagnostic
setting sends it: `references/queries.md` says which, with the
classic-name map. Its templates, each run against the demo workspace:

| Template | Answers |
| --- | --- |
| `summary` | which apps and tables hold rows; run first, to learn the `AppRoleName` |
| `failures` | failed requests by operation and result code |
| `exceptions` | exceptions grouped by `ProblemId` |
| `warnings` | traces at Warning or above |
| `around` | the 200 rows nearest a moment, in order |
| `operation` | everything one `OperationId` logged |
| `executions` | runs, results and durations parsed from `Executed` lines |
| `function-app-logs` | the platform log's warnings and errors |
| `kql` | anything else, written whole |

**Start a failure at `around` or `failures`, then follow an
`OperationId` with `operation`**: the first two find the rows, the third
tells their story.

**An App Service site's restart, outage or slow start reads from three
resource-log tables**, `AppServicePlatformLogs`, `AppServiceHTTPLogs`
and `AppServiceConsoleLogs`, filtered by `_ResourceId` and present only
where the site's diagnostic setting sends them.
`references/app-service.md` holds the templates, which parsed against
the demo workspace, whose three tables are empty, and what each table
told in one estate:

| Template | Answers |
| --- | --- |
| `start-durations` | how long each start took, over days; a plan's sites starting together is the sign of a platform move |
| `restart-timeline` | the console's lines, the platform's starts and stops and the 499s, 502s and 503s around one restart, per site in order |
| `status-per-minute` | status codes per minute, to see a gap or a burst |

**Start a restart at `start-durations`, then read one start's minutes
with `restart-timeline`**, and pair it with the activity log, as the
reference says: no operation at that time points at the platform, not a
deploy. **Project `AppServiceHTTPLogs`' columns by name**: its rows
carry cookies and client IPs.

## 6. Constraints

- **Read-only.** The only POST is a query to the query API's
  `/query` path; the lookups are `show` and `list`. Never pass `az rest`
  another method or host, and never install an extension: if the user
  wants `az monitor log-analytics query`, installing it is theirs.
- **No allow rule for `az rest`**, for the reason step 3 gives.
- **Rows are the workspace owner's data**: App tables carry user IDs
  ([AppExceptions](https://learn.microsoft.com/azure/azure-monitor/reference/tables/appexceptions),
  read 2026-11-17). Keep results in the scratchpad and the session; a
  client's rows and names go in no repo but its own.
- **Read no secrets on the way**: no app settings, keys or connection
  strings; the GUID and the resource ID are all a query needs.
