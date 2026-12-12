# KQL templates for a Function app's logs

Templates for the skill's step 2, each a file's whole content: Write one
to `<scratchpad>/query.kql` with its placeholders filled. `<app>` is the
app's `AppRoleName`, which `summary` lists; `<utc-timestamp>` is an ISO
8601 time ending `Z`. Each ran against Microsoft's demo workspace on
2026-11-17 with demo values in its placeholders (observed 2026-11-17,
azure-cli 2.90.0), whose tables are sparse: a template that returned rows
there proved its columns, not its usefulness. `summary`, `around` and
`operation` ran again in their current form on 2026-12-03.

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
`<app>`. **`isfuzzy=true`, here and in `around` and `operation`, drops
a table the workspace lacks**, where without it the whole union fails
`Failed to resolve table expression`. The rows then arrive with a
`PartialError` that **names each dropped table in an entry of its own,
at `details[].innererror.message`**: `'union' operator: Failed to
resolve table expression named '<table>'`, or, in a union of
parenthesized legs, `'<operator>' operator: Failed to resolve table or
column expression named '<table>'`, `<operator>` the leg's first. The
entry's `message` is only "Something went wrong processing your query
on the server.", and its `innererror.severityName` is `Warning`. A truncated
result added its own entry beside it, `E_QUERY_RESULT_SET_TOO_LARGE`
at `Error` (observed 2026-12-03, the demo workspace, truncation forced
by `set truncationmaxrecords=5`).

**A parenthesized leg can also vanish with no `error` at all**, though
the union operator page says "any resolution failure yields a warning
in the query status results". Against the demo workspace,
`union isfuzzy=true (AppTraces | take 3), (AppRequests | project
NoSuchColumnXyz)` returned `200`, the first leg's rows and no `error`,
and without `isfuzzy` failed `SEM0100`
(measured 2026-12-03, union operator). A leg naming a missing function,
or comparing a datetime with a string, went the same way, failing
`SEM0260` and `SEM0064` without it, and with every leg bad the query
failed (observed 2026-12-03, the demo workspace). A leg run alone shows
its error.

`isfuzzy` covers nothing after the union, so a column only a dropped
table holds still fails a later `project`
([union operator](https://learn.microsoft.com/kusto/query/union-operator),
read 2026-12-03): `around` and `operation` take each such column by
`column_ifexists` first, which returned the same columns and types
with all four tables, one missing and one alone (observed 2026-12-03,
the demo workspace).

```kusto
union isfuzzy=true withsource=TableName AppRequests, AppDependencies, AppTraces, AppExceptions
| summarize Records = count() by TableName, AppRoleName
| order by Records desc
```

## failures

Failed requests by operation and result code.

```kusto
AppRequests
| where AppRoleName == "<app>"
| where Success == false or toint(ResultCode) >= 400
| summarize Failed = sum(ItemCount) by OperationName, ResultCode
| order by Failed desc
```

**On a Function app `Success` reports the invocation, not the HTTP
answer**, so the status filters too. The host writes requests from its
`Host.Results` category, "the success or failure of a function
invocation" (Learn, configure-monitoring § Solutions with high volume
of telemetry, read 2026-12-11), and the mapping that fails a code of
`400` or more bar `401` is "for web applications" (Learn,
data-model-complete § Request telemetry, read 2026-12-11). On a client
Function app, 30 days of 400, 401, 500 and 502 rows all read `Success`
true: `Success == false` alone returned nothing, and this filter 211
(observed 2026-12-11). An app behind an OAuth challenge answers most
anonymous calls `401`; add `| where ResultCode != "401"` to see the rest.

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
union isfuzzy=true withsource=TableName AppRequests, AppDependencies, AppTraces, AppExceptions
| where AppRoleName == "<app>"
| where TimeGenerated between ((t - m) .. (t + m))
| extend Name = column_ifexists("Name", ""), Message = column_ifexists("Message", ""), OuterMessage = column_ifexists("OuterMessage", ""), Success = column_ifexists("Success", bool(null)), DurationMs = column_ifexists("DurationMs", real(null))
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
union isfuzzy=true withsource=TableName AppRequests, AppDependencies, AppTraces, AppExceptions
| where OperationId == "<operation-id>"
| extend Name = column_ifexists("Name", ""), Message = column_ifexists("Message", ""), OuterMessage = column_ifexists("OuterMessage", ""), Success = column_ifexists("Success", bool(null)), DurationMs = column_ifexists("DurationMs", real(null))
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
or the body's `timespan` bounding it. **Name a computed column with a
capital first letter**, as the tables' own are (`TimeGenerated`,
`FunctionName`). A name that is a language keyword must be quoted,
`['kind']`, and no keyword starts with a capital letter or starts or
ends with one underscore (Entity names, read 2026-12-03). Unquoted, an
alias `last` failed `SYN0002` (observed 2026-11-17, azure-cli 2.90.0),
and `kind` the same (observed 2026-12-03, azure-cli 2.90.0). The page:
https://learn.microsoft.com/kusto/query/schema-entities/entity-names
