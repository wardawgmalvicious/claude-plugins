# KQL templates for a Function app's logs

Templates for the skill's step 2, each a file's whole content: Write one
to `<scratchpad>/query.kql` with its placeholders filled. `<app>` is the
app's `AppRoleName`, which `summary` lists; `<utc-timestamp>` is an ISO
8601 time ending `Z`. Each ran against Microsoft's demo workspace on
2026-11-17 with demo values in its placeholders (observed 2026-11-17,
azure-cli 2.90.0), whose tables are sparse: a template that returned rows
there proved its columns, not its usefulness.

Pages behind the tables and columns, read 2026-11-17:
[analyze-telemetry-data](https://learn.microsoft.com/azure/azure-functions/analyze-telemetry-data),
[monitor-functions](https://learn.microsoft.com/azure/azure-functions/monitor-functions),
[functions-hosted-skills-monitor-troubleshoot](https://learn.microsoft.com/azure/azure-functions/functions-hosted-skills-monitor-troubleshoot),
[data-model-complete](https://learn.microsoft.com/azure/azure-monitor/app/data-model-complete),
[opentelemetry-filter](https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-filter),
[AppExceptions](https://learn.microsoft.com/azure/azure-monitor/reference/tables/appexceptions),
[FunctionAppLogs](https://learn.microsoft.com/azure/azure-monitor/reference/tables/functionapplogs),
and the sample queries for
[AppRequests](https://learn.microsoft.com/azure/azure-monitor/reference/queries/apprequests)
and
[FunctionAppLogs](https://learn.microsoft.com/azure/azure-monitor/reference/queries/functionapplogs).

## Which tables

**A workspace-based Application Insights resource writes `AppRequests`,
`AppDependencies`, `AppTraces` and `AppExceptions` to its workspace**
(functions-hosted-skills-monitor-troubleshoot, read 2026-11-17). The names `requests`,
`dependencies`, `traces` and `exceptions`, with `timestamp`,
`operation_Id`, `customDimensions` and `cloud_RoleName`, are the same
data queried from the Application Insights resource, which this skill
does not do; in the workspace they are `TimeGenerated`, `OperationId`,
`Properties` and `AppRoleName`, and `DurationMs` is a number of
milliseconds where `duration` is a timespan
(functions-hosted-skills-monitor-troubleshoot, read 2026-11-17).

**Filter on `AppRoleName`, and on `_ResourceId` too where two resources
share a role name** (functions-hosted-skills-monitor-troubleshoot, read
2026-11-17). In the demo workspace a Function app's `AppRoleName` was
its app name (observed 2026-11-17, azure-cli 2.90.0).

**`FunctionAppLogs` exists only where a diagnostic setting sends the
app's logs to the workspace** (monitor-functions, read 2026-11-17),
whatever kind of Application Insights resource the app uses: the
skill's step 1 finds that workspace for a classic one.

**`SeverityLevel` 2, 3 and 4 are Warning, Error and Critical** in
`AppTraces` (opentelemetry-filter, read 2026-11-17).

## summary

Which apps and tables hold rows in the window; run it first to learn
`<app>`.

```kusto
union withsource=TableName AppRequests, AppDependencies, AppTraces, AppExceptions
| summarize Records = count() by TableName, AppRoleName
| order by Records desc
```

## failures

Failed requests by operation and result code.

```kusto
AppRequests
| where AppRoleName == "<app>"
| where Success == false
| summarize Failed = sum(ItemCount) by OperationName, ResultCode
| order by Failed desc
```

## exceptions

Exceptions grouped where they were thrown; `ProblemId` is the grouping
key Application Insights uses (data-model-complete, read 2026-11-17).

```kusto
AppExceptions
| where AppRoleName == "<app>"
| summarize Count = sum(ItemCount), Latest = max(TimeGenerated) by ProblemId, ExceptionType, OuterMessage
| order by Count desc
```

## warnings

Traces at Warning or above, newest first.

```kusto
AppTraces
| where AppRoleName == "<app>"
| where SeverityLevel >= 2
| project TimeGenerated, SeverityLevel, OperationId, Message
| order by TimeGenerated desc
| take 50
```

## around

The 200 rows of the four tables nearest a moment, within `<minutes>` of
it, in order: the first look at a failure reported for a time. Nearest,
not earliest, so a busy window cannot end before the moment.

```kusto
let t = datetime(<utc-timestamp>);
let m = <minutes>m;
union withsource=TableName AppRequests, AppDependencies, AppTraces, AppExceptions
| where AppRoleName == "<app>"
| where TimeGenerated between ((t - m) .. (t + m))
| extend GapMs = abs(datetime_diff('millisecond', TimeGenerated, t))
| top 200 by GapMs asc
| project TimeGenerated, TableName, Name, Message, OuterMessage, Success, DurationMs, OperationId
| order by TimeGenerated asc
```

Give the body's `timespan` a window that covers `t ± m`: a row outside
it never reaches the query.

## operation

Everything one operation logged, from an `OperationId` the others
printed (functions-hosted-skills-monitor-troubleshoot, read 2026-11-17).

```kusto
union withsource=TableName AppRequests, AppDependencies, AppTraces, AppExceptions
| where OperationId == "<operation-id>"
| project TimeGenerated, TableName, Name, Message, OuterMessage, Success, DurationMs, ParentId
| order by TimeGenerated asc
```

## executions

Function executions parsed from the host's `Executed '<name>'
(<result>, Id=…, Duration=…ms)` lines, the pattern Learn's
`FunctionAppLogs` samples parse; in the demo workspace the same lines
sat in `AppTraces` (observed 2026-11-17, azure-cli 2.90.0).

```kusto
AppTraces
| where AppRoleName == "<app>"
| where Message startswith "Executed '"
| parse Message with "Executed '" Name "' (" Result ", Id=" Id ", Duration=" Duration:long "ms)"
| summarize Runs = count(), AvgMs = avg(Duration), MaxMs = max(Duration) by Name, Result
| order by Runs desc
```

## function-app-logs

Warnings and errors from the platform's own log, where a diagnostic
setting sends it.

```kusto
FunctionAppLogs
| where AppName == "<app>"
| where Level in ("Warning", "Error", "Critical")
| project TimeGenerated, FunctionName, Level, Category, Message, ExceptionType, ExceptionMessage, FunctionInvocationId
| order by TimeGenerated desc
| take 100
```

## kql

Any other question: write the KQL whole, with a `TimeGenerated` filter
or the body's `timespan` bounding it. **`last` is reserved**: a column
alias of that name fails `SYN0002` (observed 2026-11-17, azure-cli
2.90.0).
