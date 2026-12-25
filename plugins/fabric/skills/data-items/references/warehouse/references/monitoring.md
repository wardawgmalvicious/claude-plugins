# Monitoring & diagnostics

## Query Labels

```sql
SELECT ... FROM ...
OPTION (LABEL = 'PROJECT_Module_Description');
```

Labels appear in `queryinsights.exec_requests_history.label`. Use for tracking, filtering, and performance analysis.

## Query Insights (30-day retention)

| View | Purpose |
|---|---|
| `queryinsights.exec_requests_history` | Every completed query: status, duration, CPU, data scanned |
| `queryinsights.exec_sessions_history` | Session history: login info, times |
| `queryinsights.long_running_queries` | Aggregated: median vs last-run time |
| `queryinsights.frequently_run_queries` | Run counts, execution times for recurring patterns |

**Gotcha**: Data appears with up to 15 minutes delay. After creating a new warehouse, views may return "Invalid object name" — wait ~2 minutes.

## Top Expensive Queries

```sql
SELECT TOP 10
    distributed_statement_id, query_hash, label,
    total_elapsed_time_ms, allocated_cpu_time_ms,
    data_scanned_remote_storage_mb, result_cache_hit
FROM queryinsights.exec_requests_history
ORDER BY allocated_cpu_time_ms DESC;
```

Aggregate by `query_hash` over the last 7 days to find recurring expensive patterns.

To find the queries behind a Capacity Metrics billing interval, start
with the app's **Monitor in warehouse** button on its Timepoint page
(Learn, read 2026-11-14): select a warehouse query operation in the
Background operations table and the button, gray until then, opens
Monitor for that item with the time range set from the operation. It
needs the workspace **Admin** role, appears only when the timepoint's
background operations include warehouse items, and covers Warehouse
Query, SQL Endpoint Query (both with an Accelerated variant) and
Warehouse Snapshot Query.

Without that role, or for an operation the button does not cover,
correlate by time, not by ID: the Metrics app's **Operation Id** no longer maps to `distributed_statement_id` (Learn, confirmed 2026-09-11). Take the interval's **Start** and **End** from the app's Background operations table, then select the requests that overlapped it:

```sql
DECLARE @Start_Time DATETIME2(0) = '2026-08-04 8:00:00'
        ,@End_Time DATETIME2(0) = '2026-08-04 9:00:00'

SELECT [database_name],
       sql_pool_name,
       distributed_statement_id,
       login_name,
       allocated_cpu_time_ms / 1000.0 AS vcore_seconds
FROM queryinsights.exec_requests_history
WHERE start_time < @End_Time
AND end_time > @Start_Time;
```

**Convert the app's Start and End to UTC first.** The Capacity Metrics
app shows times at the `UTC_offset` entered when it was installed, "your
organization's standard time" (Learn's install page, read 2026-10-24), so
subtract that offset before filtering. It is a fixed number, so check it
against an event whose time you know: one install read an hour ahead of
Eastern in December (observed 2026-12-22, one client estate). Where they
differ, subtract the offset that event shows. The app
also trails by 10 to 15 minutes, and its workspace and item names refresh
at midnight
([metrics app](https://learn.microsoft.com/fabric/enterprise/metrics-app),
read 2026-12-22). Learn's `exec_requests_history`
page names no zone for its columns: check the window against a query you
ran at a known time before trusting it.

**`vcore_seconds` ranks queries; it is not CU.** Capacity Metrics CU
seconds and Query Insights CPU time are different measurements, so never
convert one into the other (Learn's correlation page, read 2026-10-24).
Correlate only the period both sources still hold: Query Insights keeps
30 days.

Microsoft's
[Query Capacity Correlation report](https://learn.microsoft.com/fabric/data-warehouse/correlate-capacity-metrics-query-insights)
puts both sources on one time axis. It is a PBIP template from the
`fabric-toolbox` repo: `Configure-CustomerTemplate.ps1` builds it over an
`az login`, then it is opened, refreshed and published from Power BI
Desktop. Its Capacity Metrics source holds the latest seven days, and its
imported model caches every configured warehouse's SQL text and user
identities, so limit who can open it (read 2026-10-24).

## Workspace Monitoring: WarehouseExecutions (Preview)

**Workspace monitoring's `WarehouseExecutions.OperationId` does match
`queryinsights.exec_requests_history.distributed_statement_id`**, unlike
the Capacity Metrics app's **Operation Id** above. The two IDs are
different things: join this one, correlate that one by time (Learn,
read 2026-10-30).

Enabling workspace monitoring fills `WarehouseExecutions` in the
workspace's monitoring KQL database, one event per completed query, for
Warehouses, SQL analytics endpoints and warehouse snapshots. It suits a
workspace-wide view (duration percentiles, failure rate by `ResultCode`,
CPU by user), then drills into one query in Query Insights:

1. Take `ItemId`, `ItemKind` and `OperationId` from the event.
2. Open that warehouse or endpoint.
3. Select from `queryinsights.exec_requests_history` where
   `distributed_statement_id` equals the `OperationId`.

Query Insights can take up to 15 minutes to show a completed execution.

**The table can start hours late, and nothing is backfilled.** On one
workspace it stayed empty for about three hours after collection was
turned on, while the pipeline and job tables filled within minutes, and
480 statements Query Insights held from before its first row never
arrived. Once it ran, a statement took 323 s from start to ingestion at
the median and 438 s at most, in batches about five minutes apart
(observed 2026-12-22, one client workspace). So give it a few hours
before calling telemetry missing, then report it to the user with Learn's
fix, disabling and re-enabling monitoring, and change nothing yourself:
what is off meanwhile is never backfilled, and Learn does not say
whether stopping and resuming a monitoring item's collection is that fix
(`rti-items`' `references/eventhouse/references/workspace-monitoring.md`
§ *Collection*).

What the table holds and omits:

- **Only completed, user-initiated queries that run a distributed
  workload.** System-generated queries and SQL-front-end-only ones, such
  as many metadata lookups, never appear, nor do running queries. An
  absent row is not a missing query.
- **A cross-database query** is attributed to the item the user
  connected to.
- **`ItemName`, `WorkspaceName` and `CapacityName` are "Not supported
  for Data Warehouse events"**: they stay empty, so group by `ItemId` and
  `ItemKind`.
- **`CpuTimeMs` ranks workloads; it is not a charge.** Learn calls it
  "relative workload attribution", not a monetary or invoiced cost. For
  billing and utilization use the Capacity Metrics app.
- **No separate metrics table** in this release: count, failure rate and
  percentiles come from `WarehouseExecutions` itself.
- **Retention is 30 days** by default. Enabling takes the workspace
  **Admin** role; querying the monitoring database takes at least
  **Contributor**.

Setup, access and the other tables are `rti-items`'
`references/eventhouse/references/workspace-monitoring.md`; the Learn
page is linked in
[monitoring-links.md](monitoring-links.md).

## DMVs (Live State)

| DMV | Shows | Min Role |
|---|---|---|
| `sys.dm_exec_connections` | Active connections (session_id, client_address) | Admin only |
| `sys.dm_exec_sessions` | Authenticated sessions (login_name, login_time, status) | All roles (own sessions) |
| `sys.dm_exec_requests` | Active requests (command, start_time, total_elapsed_time) | All roles (own requests) |

```sql
-- Find long-running queries
SELECT request_id, session_id, command, start_time, total_elapsed_time, status
FROM sys.dm_exec_requests
WHERE status = 'running'
ORDER BY total_elapsed_time DESC;

-- Identify the user
SELECT login_name FROM sys.dm_exec_sessions WHERE session_id = <id>;

-- Kill a runaway query (Admin only)
KILL '<session_id>';
```

## SQL Pool Pressure

Every distributed request runs in a SQL pool: `SELECT` or `NON SELECT`
by default, or one of the workspace's custom pools.
`exec_requests_history` records each request's `program_name` and
`sql_pool_name`, and `queryinsights.sql_pool_insights` logs each pool's
configuration, capacity and pressure changes, and the vnodes (virtual
nodes) it used against its limit:

```sql
-- Which application ran in which pool, at what cost
SELECT program_name, sql_pool_name,
       SUM(allocated_cpu_time_ms) AS cpu_ms,
       SUM(data_scanned_remote_storage_mb) AS remote_mb
FROM queryinsights.exec_requests_history
GROUP BY program_name, sql_pool_name
ORDER BY cpu_ms DESC;

-- When a pool was under pressure in the past week
SELECT [timestamp], sql_pool_name, max_resource_percentage, is_pool_under_pressure
FROM queryinsights.sql_pool_insights
WHERE is_pool_under_pressure = 1
  AND [timestamp] > DATEADD(WEEK, -1, GETDATE())
ORDER BY [timestamp] DESC, sql_pool_name;

-- How close each pool came to its vnode limit in the last 24 hours
SELECT sql_pool_name, [timestamp], vnodes_used, max_vnodes_available,
       CAST(100.0 * vnodes_used / NULLIF(max_vnodes_available, 0)
            AS decimal(5,1)) AS utilization_pct,
       includes_cache_vnodes, is_pool_under_pressure
FROM queryinsights.sql_pool_insights
WHERE vnodes_used IS NOT NULL
  AND [timestamp] >= DATEADD(DAY, -1, SYSUTCDATETIME())
ORDER BY sql_pool_name, [timestamp];
```

The three vnode columns, as Learn words them (read 2026-12-09):

- `vnodes_used` (`int`): "Highest number of vnodes the pool used during
  the reporting interval, across all warehouses and SQL analytics
  endpoints in the workspace that use the pool. `NULL` when vnode data
  isn't available for the interval."
- `max_vnodes_available` (`int`): "Maximum number of vnodes the pool can
  use, based on the workspace capacity and `max_resource_percentage`.
  `NULL` when vnode data isn't available."
- `includes_cache_vnodes` (`bit`): "`1` when `vnodes_used` includes
  vnodes kept warm for caching."

Joining busy rows to `exec_requests_history` on `sql_pool_name`, with
the row's `timestamp` between a request's `start_time` and `end_time`,
names the queries that ran while the pool was busy, **not the vnodes
each used** (Learn's example D, read 2026-12-09).

**The view is an event log, not a sample.** It records a pressure change
only once the pressure has held for a minute, and records nothing while
the warehouse is idle, so a gap is not evidence of calm. Reading it takes
Contributor, or Viewer with Monitor. A request overlapping a pressure
interval supports a correlation, not a cause (Learn, read 2026-10-24).

**Known issue: a warehouse with warehouse snapshots can get duplicate
rows** for the same `sql_pool_name` and `timestamp`, with identical
values. Until it is fixed, remove them with `SELECT DISTINCT` before
aggregating (Learn, read 2026-12-09).

**Custom SQL pools** replace the two defaults with up to eight pools a
workspace, each capped at a percentage of the backend nodes. Only a
workspace Administrator configures them, in the portal or by the REST
call in [warehouse-api.md](warehouse-api.md), and they cover every
warehouse and SQL analytics endpoint in the workspace. The workspace
uses one classifier type: statement type, application name, or an
application-name regex. Take application names from the `program_name`
values above. Three behaviours to plan for (Learn, read 2026-10-24):

- A request matching two regex classifiers goes to one of them at random.
- Removing a pool fails its running queries with `Query canceled by
  user.`; resizing one fails nothing.
- A capacity downscale that leaves a pool no nodes fails its queries with
  "The assigned SQL pool for this query has no resources and must be
  reconfigured." until an admin reconfigures the pools.

**On-demand billing (preview, Learn read 2026-11-30)** is a capacity
admin setting that bills warehouse compute apart from the Fabric
capacity, under a per-workspace compute ceiling, and it changes how the
pools above behave:

- With custom SQL pools on, the workspace compute ceiling becomes the
  total poolable compute. The system pool always takes about a third of
  it, and the percentages given to user-controlled pools apply to the
  remaining two-thirds, not to the full ceiling.
- A workspace at its ceiling queues queries until resources free up;
  nothing is throttled or cancelled, and running queries finish. A query
  whose plan cannot fit within the ceiling is rejected: "This query was
  rejected due to current capacity constraints".
- Once the capacity's rolling 24-hour consumption limit is reached, new
  queries are rejected until consumption is available again.
- `sql_pool_insights.current_workspace_capacity` says which billing a
  pool runs on: an F SKU name such as `F64` for shared capacity, or
  `On-demand <n> CUs` with the pool's currently allocated ceiling.
- Alerting on approaching the spend or ceiling limits is not available
  in preview.

Pool pressure under a ceiling therefore means the ceiling may be too
low. Capacity admins set it
([on-demand billing](https://learn.microsoft.com/fabric/data-warehouse/on-demand-billing),
[configure it](https://learn.microsoft.com/fabric/data-warehouse/configure-on-demand-billing)).

## SQL Endpoint Metadata Sync (new sync — GA, November 2026)

Diagnose slow/stale Lakehouse SQLEP reads when queries return data older
than what has landed. On endpoints on the **new metadata sync** (V2:
one created with the workspace setting on, as a new endpoint now is by
default, or a legacy one upgraded):

```sql
-- Inspect per-table sync freshness and blocked state
SELECT last_update_time_utc, latest_log_version, latest_checkpoint_version, is_blocked
FROM sys.dm_db_external_tables_log_status;   -- is_blocked: 1 = last update blocked, 0 = succeeded

-- Force a targeted refresh of one table's data (data-only changes)
EXEC sys.sp_dw_refresh_ext_table 'dbo.<table>';
```

To force a schema change through (add/drop tables or columns, type
changes), call the Refresh SQL endpoint metadata REST API instead. The
sync also finds one unasked: three tables an endpoint did not list, two
of them day-old shortcuts, appeared after a first query with no refresh
call (observed 2026-12-24; the query as the trigger is inferred, and the
endpoint's sync version was not recorded). The full note —
enablement, upgrade, architecture, limitations — lives in
**[spark.md](../../spark/spark.md)**; the slow-SQLEP gotcha
cross-references it in the **rest-api skill**'s `references/gotchas.md`.

## Result Set Caching

**On by default for every Warehouse and Lakehouse SQL analytics endpoint** (GA; Learn and What's New, checked 2026-10-06). A [known issue](https://aka.ms/fabricdwrscki) reported it disabled as of 2026-09-11; whether that issue is closed was not confirmed on 2026-10-06, so check the setting before relying on the default:

```sql
-- Is it on for the connected item?
SELECT name, is_result_set_caching_on
FROM sys.databases
WHERE database_id = db_id();

-- Turn it off for the item
ALTER DATABASE <Fabric_item_name>
SET RESULT_SET_CACHING OFF;

-- Or for one query, e.g. to debug or A/B test it
SELECT ... FROM ...
OPTION ( USE HINT ('DISABLE_RESULT_SET_CACHE') );
```

`result_cache_hit` field in `exec_requests_history`: `2` = cache hit, `1` = the query created the cache, `0` = not applicable for cache creation or use. Learn documents only these three values.

Only a pure `SELECT` qualifies, and Learn lists 15 [disqualifiers](https://learn.microsoft.com/fabric/data-warehouse/result-set-caching#qualify-for-result-set-caching). The ones that bite most often: a result estimated above 10,000 rows; no referenced table of at least 100,000 rows; a cross-database reference; runtime constants (`GETDATE()`, `CURRENT_USER`), non-deterministic functions, window aggregates or `PARTITION BY … ORDER BY`; row-level security, dynamic data masking or another security feature; time travel; an explicit transaction or `WHILE` loop; a session with non-default `SET` options. Any change to a referenced table invalidates the cache, and a cache goes unused after 24 hours idle, or from a different connection, column list or alias set.

## Statistics

Auto-maintained for single-column histograms, average column length, and table cardinality. Manual `CREATE STATISTICS` / `UPDATE STATISTICS` available.

**Gotcha**: After a rolled-back transaction containing a large INSERT, auto-generated statistics can be inaccurate. Run `UPDATE STATISTICS` manually on affected columns to recover.

## Reference

- Microsoft Learn: [Monitor Fabric Data Warehouse (overview)](https://learn.microsoft.com/fabric/data-warehouse/monitoring-overview)
- Microsoft Learn: [Query insights in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/query-insights)
- Microsoft Learn: [Use query labels in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/query-label)
- Comprehensive MS Learn link bundle (per-view T-SQL refs / DMVs / capacity throttling / workspace monitoring): [monitoring-links.md](monitoring-links.md)

## See also

- rest-api skill — the cross-cutting error index, in its `references/gotchas.md`
