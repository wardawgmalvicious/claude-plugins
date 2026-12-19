# KQL templates for an App Service site's logs

Templates for the skill's step 2, each a file's whole content as
`queries.md`'s are, for a web app on App Service: why a site restarted
or stopped answering, whether a deploy turns requests away, and where a
start's time goes. Each lists every site that sends to the workspace,
since a platform move shows only across a plan's sites; for one site,
add `| where Site =~ "<site>"` after the `extend`.

**Each template parsed and resolved its columns against Microsoft's
demo workspace, whose three tables hold no rows** (observed 2026-12-03,
the demo workspace): that proves the columns, and nothing of the
readings. **The message texts, timings and readings below are one
estate's on one day**, two Linux Node sites on one plan (observed
2026-12-03, azure-cli 2.90.0): each says what to look for, never what
another site will show. `restart-timeline` ran there without
`WarmUpProbeSucceeded` and `StoppingSite` in its phrase list, added
since for the two lines its reading names.

Pages behind the tables and columns, read 2026-12-03:
[AppServicePlatformLogs](https://learn.microsoft.com/azure/azure-monitor/reference/tables/appserviceplatformlogs),
[AppServiceHTTPLogs](https://learn.microsoft.com/azure/azure-monitor/reference/tables/appservicehttplogs),
[AppServiceConsoleLogs](https://learn.microsoft.com/azure/azure-monitor/reference/tables/appserviceconsolelogs),
[monitor-app-service](https://learn.microsoft.com/azure/app-service/monitor-app-service)
and
[monitor-app-service-reference](https://learn.microsoft.com/azure/app-service/monitor-app-service-reference).

## Which tables

**A site's resource logs reach a workspace only where a diagnostic
setting sends each category** (monitor-app-service, read 2026-12-03),
so the skill's step 1 finds the workspace from that setting. A Linux
site can send all three: `AppServiceConsoleLogs` is its standard output
and error, `AppServiceHTTPLogs` the web server's log and
`AppServicePlatformLogs` the container's operations. On Windows the
console table is Java SE's and Tomcat's alone, and the platform table
reads "TBA" (monitor-app-service-reference, read 2026-12-03).

**Filter by `_ResourceId`, which all three carry**: none has an
app-name column, as `FunctionAppLogs` has (the three table pages, read
2026-12-03). Each template takes the site's name from it, by
`extract(@"sites/([^/]+(?:/slots/[^/]+)?)$", 1, _ResourceId)`, which
reads a deployment slot as `<site>/slots/<slot>` (observed 2026-12-03,
the demo workspace, on a literal ID).

**Project `AppServiceHTTPLogs`' columns by name, never a whole row**:
the table carries `Cookie`, `CIp` and `CsUsername`, the request's
cookie, client IP and signed-in user (AppServiceHTTPLogs, read
2026-12-03), and a cookie can be a session's credential.

## What each table told

Azure logged no reason for the restart read here as a platform move:
that reading is inferred from the signs below.

- **`AppServicePlatformLogs` tells a platform move from a deploy.** A
  move started every site on the plan within seconds, pulled the
  runtime image again, its `Container start method finished after`
  line reading about 61 s against 2 to 14 s on a deploy, and left no
  activity-log entry. In both, the old copy stopped only after the new
  one started: the `WarmUpProbeSucceeded` state line, then `Site
  started.`, then a `StoppingSite` line naming the old copy's start,
  20 s later on a deploy and about 5 minutes later in the move. `Site
  startup probe succeeded after <n> seconds` times each start. The
  identity sidecar logs a `Container start method finished` of its own
  a few seconds before the app's; its container's name holds `_msi`,
  so `!has "_msi"` on that name drops it, in `ContainerId` or the
  message, whichever the rows carry it in (observed 2026-12-03,
  azure-cli 2.90.0).
- **`AppServiceHTTPLogs` says whether anyone was turned away.**
  `TimeTaken` is the request's milliseconds (AppServiceHTTPLogs, read
  2026-12-03), and a row is written when the request ends, so its
  start is `TimeGenerated` less `TimeTaken`. In the move, requests
  arriving after it began were held and ended as 499s, 50 to 220 s
  long, the moment the new copy started: an outage with no 5xx at all.
  A deploy cost one 502, a request in flight when the old copy
  stopped. A 499 recurring about every 5 minutes at about 295 s was
  one client's long-held request, no part of either (observed
  2026-12-03, azure-cli 2.90.0).
- **`AppServiceConsoleLogs` breaks a start into its parts**, on the
  Node Linux image: the certificate update, 20 to 37 s, the module
  extraction, 5.6 to 18.5 s, and Node to the app's first line, 8 to
  17 s. The startup probe passed 0.06 to 0.9 s after the app's
  listening line in all five starts measured, so the probe waits on
  the app, and a warm-up setting would buy nothing there (observed
  2026-12-03, azure-cli 2.90.0).

**Pair a restart with the activity log**, by core `az`, each time ISO
8601 ending `Z`. With neither time it reads the last 6 hours, and it
returns 50 events unless `--max-events` says more (its `-h`, azure-cli
2.90.0):

```bash
az monitor activity-log list -g <resource-group> --start-time <utc-start> --end-time <utc-end> --max-events 1000
```

No operation at the restart's time points at the platform, as the
move's did; a result as long as the cap was cut short, and a missing
operation in it proves nothing. Resource Health gave nothing there: `availabilityStatuses`
returned the current state alone, `Unknown`, and refused a `$filter`
using `ge` (observed 2026-12-03, azure-cli 2.90.0).

An alert on the site's health check, and running a second instance
against these moves, are the `app-service` skill's, where a repo has it.

## restart-timeline

The console's lines, the platform's start and stop lines and the
requests that ended 499, 502 or 503, per site in order: the first look
at one restart. Give the body's `timespan` the minutes around it, since
the console's lines come unfiltered.

```kusto
union isfuzzy=true
  (AppServiceConsoleLogs
     | project TimeGenerated, _ResourceId, Table = "Console", Text = ResultDescription),
  (AppServicePlatformLogs
     | where Message has_any ("Starting container", "Container is running", "Container start method finished", "startup probe", "Site started", "WaitingForSiteWarmUpProbe", "WarmUpProbeSucceeded", "StoppingSite")
     | project TimeGenerated, _ResourceId, Table = "Platform", Text = Message),
  (AppServiceHTTPLogs
     | where ScStatus in (499, 502, 503)
     | project TimeGenerated, _ResourceId, Table = "HTTP", Text = strcat(ScStatus, " ", CsMethod, " ", CsUriStem, " ", TimeTaken, "ms"))
| extend Site = extract(@"sites/([^/]+(?:/slots/[^/]+)?)$", 1, _ResourceId)
| project TimeGenerated, Site, Table, Text
| order by Site asc, TimeGenerated asc
```

`isfuzzy=true` drops a table the site's setting does not send, with a
`PartialError` whose `innererror.message` names it, `Failed to resolve
table or column expression named '<table>'` (observed 2026-12-03, the
demo workspace). Each leg projects its own columns, so none needs
`column_ifexists`. A leg with a column its table lacks is dropped with
no error (`queries.md` § "summary"): where a `Table` value is absent
and unnamed by any error, run that leg alone.

## start-durations

Every start's two timings, over days: run it first, to find the
restarts and see which took long. A plan's sites starting within a
minute of each other is the sign of a platform move.

```kusto
AppServicePlatformLogs
| where Message has "startup probe succeeded after" or Message has "Container start method finished after"
| extend Site = extract(@"sites/([^/]+(?:/slots/[^/]+)?)$", 1, _ResourceId)
| project TimeGenerated, Site, ContainerId, Message
| order by TimeGenerated asc
```

## status-per-minute

Status codes per minute, to see a gap or a burst: a minute with no row
for a site that had traffic, or a run of 499s.

```kusto
AppServiceHTTPLogs
| extend Site = extract(@"sites/([^/]+(?:/slots/[^/]+)?)$", 1, _ResourceId)
| summarize Requests = count() by bin(TimeGenerated, 1m), Site, ScStatus
| order by Site asc, TimeGenerated asc, ScStatus asc
```

## A Node site's module extraction is the deploy's, not a stale build

On a Linux Node site deployed by `az webapp deploy --type zip` with
`SCM_DO_BUILD_DURING_DEPLOYMENT=false`, the startup script finds
`oryx-manifest.toml`, unpacks `node_modules.tar.zst` and links it in
place of the deployed `node_modules`, which reads in the console as a
stale build restored over the deploy. **The deploy writes both**: on
two sites, each in its own deploy, Kudu's file times put
`package.json`, then the archive, then the manifest, then the
container start, in that order, and the manifest held only the
archive's name (observed 2026-12-03, azure-cli 2.90.0). So the app
runs the packages its own zip shipped, unpacked at each start, at the
cost of the extraction's seconds above. A Microsoft Q&A thread
describes the same startup script with a `node_modules.tar.gz` (reported: learn.microsoft.com/answers/a/12520582, 2026-12-03);
a Learn search found no page naming the archive or the manifest
(searched 2026-12-03).
