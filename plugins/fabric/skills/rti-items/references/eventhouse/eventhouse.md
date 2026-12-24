# Fabric Eventhouse / KQL Database

KQL management and query patterns specific to Fabric Eventhouse. Assumes familiarity with KQL — focus is on Fabric-specific behavior and az-rest-driven workflows.

An item's definition, REST calls and MCP server have files of their own,
as does workspace monitoring. Read one first for its job; past it, the
REST spec's folder, then Learn, by `microsoft-learn-mcp`, or with no server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read 2026-11-07):

| The job | Read first |
| --- | --- |
| A KQL database's definition parts, its `creationPayload`, or its table shortcut calls | [references/kql-database-api.md](references/kql-database-api.md) |
| An eventhouse's definition or create payload | Learn's [Eventhouse definition](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/eventhouse-definition): one part, `EventhouseProperties.json`, holding `{}`; a create may send `creationPayload.minimumConsumptionUnits`; nothing past the generic seven operations (spec [`eventhouse/`](https://github.com/microsoft/fabric-rest-api-specs/tree/main/eventhouse) at `a96c37a`, 2026-10-20) |
| The remote MCP server: endpoint, audience, wiring | [references/remote-mcp.md](references/remote-mcp.md) |
| Workspace monitoring: the monitoring item or legacy setup, access, retention, its tables and who covers each | [references/workspace-monitoring.md](references/workspace-monitoring.md) |

A live page that contradicts a line here wins: say so, act on the page,
and route the fix by `capture-learning`, bar a dated measured line that
names the page it overrules and the call that measured it, which a page
changed since its date sends back to re-measure. An observed claim is cited
or marked pending a doc check, and stands, marked observed, only where no
page covers it.

## Connection

- **Cluster URI**: each KQL Database has its own `queryServiceUri`,
  `https://<cluster>.kusto.fabric.microsoft.com`. Discover with
  `GET /v1/workspaces/{wsId}/kqlDatabases`, which returns no database
  name: pass the item's `id` as `db`, the engine's own name for it
  (*Monitoring*). Learn's `KQLDatabaseProperties` lists none, and four
  live databases carried none (2026-10-24).
- **Token audience**: `https://kusto.kusto.windows.net/.default` for all direct
  access. A wrong audience surfaces as a 401 *"Request is invalid and cannot be
  processed"*, not an auth error.
- **Query endpoint**: `POST {clusterUri}/v1/rest/query`, body
  `{"db":"<dbName>", "csl":"<KQL>"}`.
- **KQL `|` breaks shell escaping** — write the JSON body to a temp file and pass
  `--body @<file>`, never inline.
- **If a `scripts/data/kql.sh` wrapper is deployed in the repo** (an
  internal local-cli template), prefer it over the `az rest` recipe for
  queries and management commands: it takes KQL on `-q`, from a file
  with `-i` or on stdin with no temp file, and routes a leading-dot
  command to `/v1/rest/mgmt`. It fails on an HTTP error status, and it
  reads a 200's body for the partial failures and warnings Kusto reports
  there, printing each on stderr with a non-zero exit, so a flagged
  result never passes for a clean one. `-l` lists the databases the repo
  has configured and `-h` prints the rest. It is an accelerator that
  happens to be present, never a dependency; item definitions still take
  the REST envelope.

Worked `az rest` invocation:
[references/programmatic-access.md](references/programmatic-access.md).
Item definitions: the table above.

## Schema Discovery

```kql
.show tables
.show table T schema as json        // column names + types, for diffing in code
.show table T cslschema             // the same as name:type, to paste into .alter / .create
.show table T details               // row count, extent count, size
.show functions
.show materialized-views
.show database principals           // cluster + database roles; not table roles (Permission Model)
```

## Schema Evolution

- **`.create-merge table`** is the safe / idempotent form — adds missing columns, never drops existing. Prefer over `.create table` for repeatable deployments.
  A deployment pipeline appears to apply a KQL database's schema the
  same way: two stages reached only by pipelines held every column added
  in the repo and every one since dropped from it, the same set in both
  (inferred from their end state, 2026-10-07; Learn's deployment pages
  don't say). Run drops live in each stage.
- `.alter-merge table T (NewCol: string)` — add column.
- **A column added or dropped disables each materialized view over the
  table built on `arg_max(Timestamp, *)`, `arg_min(Timestamp, *)` or
  `take_any(*)`** without `autoUpdateSchema = true`. Re-run
  `.alter materialized-view` with its exact query, then
  `.enable materialized-view` (Learn, 2026-10-13). `autoUpdateSchema`
  skips both, but Learn warns that a dropped source column can then lose
  view data irreversibly.
- **`.alter table T (Col1:type, Col2:type, …)`** restates the whole column
  list and is the only command that **reorders**: the table keeps exactly
  the columns listed, in that order, and **drops any left out, with their
  data.** Start from `.show table T cslschema`. Learn also warns that
  parallel ingestion "that disregards the order of columns" can land
  values in the wrong columns, and prescribes a mapping or a pause. A CSV
  sender is inside that; name-keyed MultiJSON is **likely** outside it,
  since it maps by name
  ([references/ingestion.md](references/ingestion.md)), and alters under
  live unmapped MultiJSON streaming did no harm (2026-09-22), but no
  deliberately concurrent test has been run.
- `.rename column T.OldName to NewName` — rename.
- `.drop column T.OldCol` — irreversible; fails if column is used in materialized view or function (drop dependents first).
- `.drop table T ifexists` — guarded drop.
- **Atomic blue-green swap** via `.rename tables A=B, B=C, C=A` (single command, atomic).

**Docstring and folder: measure, don't read.** Learn overstates what
`.alter table` does to them and says nothing of what `.create-merge`
does. A bare `.alter table`, with no `with (...)` clause, leaves the
table's `docstring` and `folder` as they were, though Learn says it
overwrites both; column docstrings survive too, since the command has no
syntax for them. `.create-merge table … with (docstring = "…")` does set
an existing table's docstring, where Learn's page covers only columns.
Measured on Fabric Eventhouse, not ADX: the alter on 2026-09-22 against
before/after schema dumps (docstring on real tables in two environments,
folder on a scratch table), the create-merge on 2026-09-17. Restating
`with (docstring = "…", folder = "…")` on an alter still costs nothing
and guards the documented reading: belt-and-braces, not a required
workaround.

**With OneLake availability ON the surface narrows**: adding and deleting
columns work (April 2026+), a delete turning the OneLake copy to Delta
column mapping, but altering a column type, renaming a table,
applying RLS, and deleting/truncating/purging data do **not** — toggle
availability off, change, toggle back on. Full matrix:
[references/onelake-availability.md](references/onelake-availability.md).

## Ingestion

| Command | Use for |
|---|---|
| `.ingest inline into table T <\|` | Small data / testing |
| `.set-or-append T <\|` | Append KQL query results |
| `.set-or-replace T <\|` | Replace table contents from a query |
| `.ingest into table T (h'abfss://...;impersonate')` | Blob / ADLS / OneLake files — **the `;impersonate` suffix is required** |

**Streaming ingestion needs a policy on the table or its database: read
it before enabling one.** A database policy covers every table, and a
table's own overrides it (Learn). Fabric set one, `IsEnabled: true`, in
the second after it created a database by REST, and a sibling read the
same, as did one Git sync created and one a deployment pipeline created,
whose tables had none of their own (journal and policy reads,
2026-10-12, and policy reads, 2026-10-13; portal creation unchecked). So
`.show database D policy streamingingestion`, then the table's for one
that refuses, and
`.alter table Events policy streamingingestion enable` only where neither
is on.

**Pair every DDL change on a streaming-ingested table with a cache
clear.** Nodes cache each table's streaming-ingestion schema. The
refresh after a `.create-merge` is automatic but asynchronous and takes
minutes, and until it lands every ingest keeps writing the old shape —
a new column arrives **empty on every row, with a success response and
a matching record count.** Nothing errors anywhere.

```kql
.clear table T cache streamingingestion schema      // one table
.clear database cache streamingingestion schema     // every table, one call
```

Reach for the database-scoped form after a bulk operation — one call
across 19 renamed tables against 19 round trips. It also collapses the
cold-table window in which a freshly created table answers `520` to
every ingest (measured 76 s, 2026-09-14). Both return one row per node;
a `Status=Failed` row is safely retryable.

> **Schema-associated Eventstream destinations** auto-create one table per schema
> named `{CloudEventType}_{CloudEventSchemaVersion}` (e.g. `Orders_v1`) — don't
> create these by hand. See [eventstream.md](../eventstream/eventstream.md).

Full command syntax and CSV/JSON mapping definitions:
[references/ingestion.md](references/ingestion.md).

## Policies

| Policy | Purpose | Notes |
|---|---|---|
| **Retention** | Soft-delete period + recoverability | JSON body with `SoftDeletePeriod` and `Recoverability` |
| **Caching** | Hot (SSD) vs cold tier window | `.alter table T policy caching hot = 30d` |
| **Partitioning** | Hash key for extent pruning | Hash on column with `XxHash64`, `MaxPartitionCount` |
| **Merge** | Background extent merge thresholds | `RowCountUpperBoundForMerge`, `MaxExtentsToMerge` |
| **Streaming ingestion** | Enable streaming endpoint | Table or database; Fabric sets it on a database made by REST, Git sync or a deployment pipeline. `.show database D policy streamingingestion` first |

Database-level policies (`.alter database MyDB policy ...`) act as defaults; table-level overrides them. Check effective policy with `.show table T policy retention`.

## Materialized Views

```kql
.create async materialized-view with (backfill=true) EventCounts on table Events {
    Events | summarize Count = count(), LastSeen = max(Timestamp) by EventType
}

// Lifecycle
.show materialized-view EventCounts statistics
.alter materialized-view EventCounts folder "Name"
.disable materialized-view EventCounts
.enable materialized-view EventCounts
.drop materialized-view EventCounts

// Query a materialized view
materialized_view("EventCounts") | where EventType == "Login"
```

**A backfill runs `async`, and its view stays unlisted until it ends**
(Learn, `.create materialized-view`, read 2026-11-18). Meanwhile
`.show materialized-views` omits it, a query of it fails `Failed to
resolve table or column expression`, and a second create fails `Only a
single instance can run concurrently` while the first runs on. Poll
`.show operations <OperationId>`, by the ID the create returned: its
`Operation` reads `MaterializedViewCreate`, not the
`MaterializedViewCreateOrAlter` of Learn's cancel example, so a filter
on that name finds nothing (observed 2026-11-18, a sandbox Eventhouse,
10,747,760 source rows).

**Listed is not full.** A view created without `backfill=true`, the
default `false`, is listed at once and empty: one held 0 of the 233
keys its query yields (observed 2026-11-18). A schema script's
`.create-or-alter` makes one so. Prove a view complete against its own
query, and accept only `Held >= Expected`:

```kql
print Held = toscalar(EventCounts | count), Expected = toscalar(<the view's query> | count)
```

**A view's folder belongs to the object, and leaving it out resets
nothing** (observed on a Fabric Eventhouse, 2026-12-05):

- `.alter … folder` moves a view with no rebuild. Learn says the folder
  "doesn't change the way in which the view works or is referred to in
  queries", and takes a nested one as a backslash path, `@"Top\Sub"`
  (read 2026-12-05); one run in a client estate moved 34 live views so,
  each call synchronous, with no backfill and their rows untouched.
- A `.create-or-alter materialized-view` naming no folder leaves an
  existing view's as it was, where Learn lists `folder` for an existing
  view and says nothing of one left out (one scratch view, its query
  unchanged; an alter that changes the query is unmeasured). So a
  `DatabaseSchema.kql` naming none replays harmlessly, and a check
  before a publish need fail only on a file naming a different folder.
- A drop-then-rename swap keeps the folder of the view renamed in: with
  `EventCounts_rebuild` renamed over a dropped `EventCounts`, the view
  read the rebuild's folder (one scratch pair). Give a replacement its
  folder in its `.create`.
- `.show database schema as csl script` writes a view's properties as
  `with (DocString = "…", Folder = "…")` and a function's as
  `folder = "…", docstring = "…"`, and `DatabaseSchema.kql` matches it
  less the script's `.add materialized-view <view> admins (…)` line per
  view. Read property names case-blind.


## Stored Functions and Update Policies

`.create-or-alter function` takes `docstring`, `folder`, and default parameter
values — see [references/REFERENCE.md](references/REFERENCE.md). The Fabric-specific
piece is wiring one as an **update policy**, an automatic transform applied on
ingestion into the source table:

```kql
.create-or-alter function ParseRawEvents() {
    RawEvents
    | extend Parsed = parse_json(RawData)
    | project
        Timestamp = todatetime(Parsed.timestamp),
        UserId    = tostring(Parsed.userId)
}

.alter table ParsedEvents policy update
@'[{"IsEnabled":true,"Source":"RawEvents","Query":"ParseRawEvents()","IsTransactional":true}]'
```

`IsTransactional: true` makes the source-row insert and the transform atomic — failed transform aborts both.

## External Tables (OneLake / ADLS)

```kql
.create external table ExternalSales
kind=delta
( h'abfss://workspace@onelake.dfs.fabric.microsoft.com/lakehouse.Lakehouse/Tables/sales;impersonate' )

external_table("ExternalSales") | where OrderDate > ago(30d) | summarize sum(Amount) by ProductId
```

**A lakehouse `Tables/` folder holds a Delta table, so declare it
`kind=delta`** at the table's root folder. With no column list, the schema
is inferred from the delta log. A schema given there overrides the table's
own, and a column it names that the table lacks, or types incompatibly, is
filled with nulls
([delta external tables](https://learn.microsoft.com/kusto/management/external-tables-delta-lake?view=microsoft-fabric),
read 2026-12-22).

**`kind=storage` with `dataformat=parquet` is for loose files**, such as a
lakehouse `Files/` folder, and takes the column list
([Azure Storage external tables](https://learn.microsoft.com/kusto/management/external-tables-azure-storage?view=microsoft-fabric),
read 2026-12-22). Over a Delta folder it would also read the files an
update, delete or compaction replaced and `VACUUM` has not yet removed,
returning deleted or duplicate rows with no error (reasoned from the two
formats, not observed in Fabric).

**An external table over OneLake-secured data enforces OneLake security
for the querying user**: Eventhouse applies the OneLake roles' RLS and
CLS at GA
([Read data secured with OneLake security](https://learn.microsoft.com/fabric/onelake/security/read-secured-data),
read 2026-11-14), and the GA post says object-level security too
(reported: Fabric blog `ba-p/5377875`, 2026-11-04). The roles and
engines are the `security` skill's.

**A query acceleration policy caches an external delta table**, such as a
OneLake shortcut, for high-performance queries, and its `Hot` is the
rolling period of data cached
([overview](https://learn.microsoft.com/fabric/real-time-intelligence/query-acceleration-overview),
read 2026-12-22).

**Smart hot cache (preview) adjusts `Hot` itself**, between a `MinHot` and
a `MaxHot` you set
([smart hot cache](https://learn.microsoft.com/kusto/management/smart-hot-cache?view=microsoft-fabric),
read 2026-12-22; Learn warns that functionality and syntax can change
before GA):

```kusto
.alter external table MyExternalTable policy query_acceleration '{"IsEnabled": true, "MinHot": "1.00:00:00", "MaxHot": "30.00:00:00", "Profile": "Performance"}'
```

**`.alter` replaces the whole policy**, so that command is for a table
with none, or one whose policy you mean to rewrite. On a table that has
one, read it first and change it with `.alter-merge`, which updates
properties without replacing the rest, and adds to `HotWindows`
([.alter-merge](https://learn.microsoft.com/kusto/management/alter-merge-query-acceleration-policy-command?view=microsoft-fabric),
read 2026-12-22):

```kusto
.show external table MyExternalTable policy query_acceleration
```

```kusto
.alter-merge external table MyExternalTable policy query_acceleration '{"IsEnabled": true, "MinHot": "1.00:00:00", "MaxHot": "30.00:00:00"}'
```

On the Kusto emulator (2026-12-22; not yet run in Fabric):

- An `.alter` naming no `HotWindows` or `MaxAge` emptied the one and put
  the other back to 5 minutes. One leaving out a `HotDateTimeColumn` the
  policy held was refused instead, a 400 `BadRequest`.
- `.alter-merge` of the bounds onto a static policy left its `Hot` where
  that lay inside them, and raised it to `MinHot` where it lay below.

How smart hot cache then behaves:

- Once a day it sets `Hot` from the 95th percentile (P95) query lookback
  over the previous seven days, held within the range. That adjustment
  moves only the rolling period, never `HotWindows`.
- `Profile` decides what happens with no query signal: `Performance`, the
  default, keeps the current `Hot`; `Cost` sets it to `MinHot`.
- Set `MinHot` and `MaxHot` together, `MinHot` no greater than `MaxHot`
  and at least one day. Breaking any of the three answered a 400
  `BadRequest` naming no property (Kusto emulator, 2026-12-22; not yet run
  in Fabric).
- Leave `Hot` out: the system manages it, starting at `MinHot` on a new or
  replaced policy; a merged one is the `.alter-merge` result above. The
  same emulator accepted a `Hot` sent with both bounds, so no error says
  it was left in.
- Equal `MinHot` and `MaxHot` give a static `Hot` period.

## Permission Model

| Role | Query | Ingest | Admin |
|---|---|---|---|
| `viewer` | ✅ | ❌ | ❌ |
| `user` | ✅ | ❌ | ❌ |
| `ingestor` | ❌ | ✅ | ❌ |
| `admin` | ✅ | ✅ | ✅ |

```kql
.add database MyDB viewers ('aaduser=user@contoso.com')
.add database MyDB admins  ('aaduser=admin@contoso.com')
.add table T admins        ('aaduser=tableadmin@contoso.com')
```

Layered with **Fabric workspace roles** (Admin/Member/Contributor/Viewer). `restrict access` and security functions provide RLS.

**`.show database <db> principals` lists cluster and database scope,
never table scope, and each row is a Fabric-made `Trident Group` or an
app** (observed in four workspaces of one client estate, 2026-12-12):

- `Cluster …` roles: two groups whose `PrincipalFQN` holds the
  **eventhouse item's** ID, not the workspace's, one `AllDatabasesAdmin`
  and one `AllDatabasesViewer` with `AllDatabasesMonitor`, and an app
  with `AllDatabasesMonitor`. Every database in the eventhouse lists the
  same `Cluster …` rows: workspace roles and an eventhouse share reach
  all its databases alike, as Learn's RBAC and Eventhouse overview pages
  say (read 2026-12-12). So a second database bounds reads only for a
  principal granted at database scope, by a share of that database or
  an `.add database` command, never for a workspace role or an
  eventhouse share.
- `Database <id> …` roles: two groups holding **that database's** ID,
  one `Admin` and one `Viewer` with `Monitor`, its share's edit and
  view. Learn grants database `Monitor` by command only, so the pairing
  is undocumented.
- Table admins show only in `.show table T principals`: each table
  listed its creator, the principal `.show journal` names, as
  `Table Admin`.

Masking each GUID to keep identities out of the output makes every
group read alike, hiding whose it is and how many there are. Group by
role set instead, then test each FQN `has` the eventhouse's and the
workspace's IDs:

```kql
.show database MyDB principals
| extend Role = replace_regex(Role, '[0-9a-fA-F-]{36} ', '')
| summarize Roles = array_sort_asc(make_set(Role)) by PrincipalFQN, PrincipalType
| summarize Principals = count() by RoleSet = strcat_array(Roles, '+'), PrincipalType
```

A **database shortcut** in an eventhouse can share selected subitems (tables, shortcut tables, materialized views, functions) instead of the whole source database, GA since September 2026 (Learn, 2026-10-06).

## Query Patterns

| Pattern | Why |
|---|---|
| **Always filter by time first** — `where Timestamp > ago(...)` | Enables extent pruning |
| Use `has` over `contains` | `has` uses term index (fast); `contains` is substring scan (slow) |
| `project` early to drop unused columns | Reduces memory |
| `summarize` with `bin(Timestamp, 1h)` | Efficient time bucketing |
| `take 100` for exploration | Avoids full scans |
| `materialize()` reused subexpressions | Caches intermediate result |
| Avoid `*` in `project` | Explicit column list survives schema changes |

### String matching speed

| Operator | Indexed | Case-Sensitive | Speed |
|---|---|---|---|
| `==` | ✅ | Yes | Fastest |
| `=~` | ❌ partial | No | Medium |
| `has` | ✅ | No | Fast |
| `has_cs` | ✅ | Yes | Fast |
| `startswith` | partial | No | Medium |
| `contains` | ❌ | No | Slow |
| `matches regex` | ❌ | Yes | Slowest |

## Monitoring

```kql
.show queries                           // finished queries; live ones: .show running queries
.show commands | where StartedOn > ago(1h)
.show journal                           // management ops history
.show ingestion failures | where FailedOn > ago(24h)
.show table T extents                   // per-table extent count + size
.show database datastats                // DB size, extent count, row count
```

A Fabric KQL database's engine name is its item ID: `.show databases`
gives the GUID as `DatabaseName` and the display name as `PrettyName`,
and output columns that name a database carry the GUID, as
`.show queries`' `Database` and a policy's `EntityName` did. So
`.show queries | where Database == '<display name>'` returns no rows
and no error: map the two first with
`.show databases | project DatabaseName, PrettyName`. A display name
still works wherever a database is named as input (one client estate,
2026-10-13, in two environments; Learn says only that `Database` is the
database's name). The exception is a legacy workspace monitoring
database, whose `PrettyName` is its eventhouse's name: `db` set to its
own item name failed `BadRequest_EntityNotFound` (2026-10-24). A
monitoring item's database has its own display name as `PrettyName`,
and `db` took that name (2026-12-11). **Bracket the GUID where a
command names the database**: `.show database ['<id>'] policy
retention`. Bare, the ID answered 400 `General_BadRequest`, naming
nothing (a monitoring item's database, 2026-12-11). Learn's
[entity-name rules](https://learn.microsoft.com/kusto/query/schema-entities/entity-names#identifier-naming-rules)
require brackets around a name that holds `-`. A finished query's
`tolong(ResultSetStatistics.TablesStatistics[0].RowCount)` is the rows
it returned, `0` for a poll with nothing to send (observed once that
day; Learn's `.show queries` page gives `ResultSetStatistics` no shape,
read 2026-11-07; a `RowsCount` path reads null, silently).

**An idle eventhouse pays for whoever polls it.** Eventhouse UpTime bills
the seconds it is active, shown on the eventhouse and not on the item
that woke it
([consumption](https://learn.microsoft.com/fabric/real-time-intelligence/real-time-intelligence-consumption),
read 2026-12-22), so a poll costs its wake, not its query. One alert
query every 15 minutes kept an idle one up about 5 minutes a time, 8
hours a day (observed 2026-12-22, one client estate, from metered UpTime).
Where an idle one shows UpTime, read `.show queries` for `Application`
and `ClientActivityId` first, then count the minutes of the day in which
rows arrive.

## Cross-Database Queries

```kql
database("OtherDB").OtherTable | take 10
```

**A stored function that reads another database is checked at create**,
so deploy that database's objects first. Without them
`.create-or-alter function` fails `Semantic error: … Failed to resolve
table or column expression named '<view>' in Database='<db>'` (observed 2026-12-21, one client estate).
`skipvalidation` defaults to `false`
([.create-or-alter function](https://learn.microsoft.com/kusto/management/create-alter-function?view=microsoft-fabric),
read 2026-12-21): pass `skipvalidation = "true"` only where the order
cannot be kept, then run the function once. Git writes functions into
`DatabaseSchema.kql` with it `"true"`, so one that arrives by Git sync
probably lands unchecked and fails at its first query (inferred).

**Its callers need both databases**: "you must have viewer permission to
the default database and to every other database referenced in the query"
([Cross-cluster and cross-database queries](https://learn.microsoft.com/kusto/query/cross-cluster-or-database-queries?view=microsoft-fabric),
read 2026-12-21). So a function placed in a second database neither
narrows nor widens who can read.

## Graph semantics

KQL can do graph analysis **inside the KQL engine** — `make-graph` for a
transient graph, `graph()` over a persistent snapshot, then `graph-match` /
`graph-shortest-paths`. This is **not** the standalone Fabric **GraphModel**
item, which is a separate workload using GQL / ISO-39075 (see `iq-items`).
Same word, different engine.

Operators, snapshot management and limits, and the openCypher/GQL-over-KQL
preview: [references/graph-operators.md](references/graph-operators.md).

## Gotchas

| Issue | Cause | Fix |
|---|---|---|
| `Request is invalid and cannot be processed` (401) | Wrong token audience | Use `https://kusto.kusto.windows.net/.default` |
| `Request is invalid and cannot be executed` (400), after `General_BadRequest:` or `BadRequest_EntityNotFound:` | Not the audience, whose 401 says *processed*. `General_BadRequest` answered a query naming a column the table lacks, without naming it, on `/v1/` and `/v2/rest/query` alike; `BadRequest_EntityNotFound` a `db` the engine does not know (2026-10-24) | `T \| getschema` for the columns; the database's item ID for `db` (*Connection*) |
| `dynamic` column shows as string | Stored as string: a `string`-typed column, or a value that never parsed. JSON text streamed into a `dynamic` column was parsed on ingestion (once, 2026-10-12); invalid JSON is untested | Check the column's type (`getschema`); wrap with `parse_json(col)` or `todynamic()` |
| `Forbidden (403)` on management commands | Insufficient role | Need `admin` or `ingestor` database role |
| `429`, `Request is denied due to throttling`, on every query, while background work on the capacity still runs | The capacity is in its interactive rejection stage, 60 minutes of future use, which refuses other interactive requests too. Real-Time Intelligence skips the 20-second delay of the stage before it ([throttling](https://learn.microsoft.com/fabric/enterprise/throttling#throttling-behavior-is-specific-to-fabric-workloads), read 2026-12-22), where an eventhouse only loses autoscale and may answer slower ([throttling logs](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-logs-capacity-throttling), read 2026-12-22) | Its end shows in the capacity's *Interactive rejection %*, not its delay %: a 15-minute pipeline failed while the first was over 100 and completed once it fell, the second still near 120 (observed 2026-12-22, one client estate). Wait for that, or take [Learn's ways to stop it sooner](https://learn.microsoft.com/fabric/enterprise/throttling#how-to-stop-throttling-when-it-occurs) to the capacity admin. With workspace monitoring on, a table logs the eventhouse's throttling state ([workspace-monitoring.md](references/workspace-monitoring.md)) |
| OneLake / ADLS ingest auth fails | Missing `;impersonate` on URI | Append `;impersonate` to the storage URI |
| Materialized view stuck at 0% | No new source data or backfill pending | `.show materialized-view MV statistics` |
| Materialized view disabled after a column add or drop | `arg_max(Timestamp, *)`-style view without `autoUpdateSchema` | `.alter materialized-view` with the same query, then `.enable materialized-view` |
| `.drop column` fails | Column referenced by materialized view or function | Drop dependents first |
| Streaming ingestion errors | No streaming policy on the table or its database, or a table-level `false` over the database's | Read both policies, then `.alter table T policy streamingingestion enable` |
| External table returns no data | Path / format / schema mismatch | Verify `abfss://` path, `dataformat=`, and column types match source |
| Retention deleting data too soon | Table-level policy overrides DB default | `.show table T policy retention` |
| `dcount()` returns approximate value | HyperLogLog by design | `dcount(col, 4)` for higher accuracy (costly), or `T \| distinct col \| count` for exact |
| `.show tables details` reports `TotalRowCount 0` for every table after a rename or other structural change | Cached, asynchronously-recomputed statistic — the data is untouched | Verify before concluding anything: `union withsource=SourceTable T1, T2, … \| summarize count() by SourceTable`. Reproduced 2026-09-15 across 19 tables |
| `.show tables details` reports 0 rows, or far fewer than a query, on a table fed by streaming | It counts sealed extents alone, and streamed rows sit in the row store until sealed: it read 8 where a query counted 794, the 8 with a non-empty `extent_id()` (observed 2026-12-22, one client workspace) | Count with a query, as in the row above; a row whose `extent_id()` is empty is not sealed yet |
| `.show database policy mirroring` / `policy update` → *"Syntax error: A recognition error occurred"* | Those policy `.show` commands are **table-scoped only** — unlike the streaming-ingestion cache clear, which is database-scoped | `.show table T policy mirroring`. There is no multi-table form either — `.show tables (A, B) policy mirroring` fails the same way |

## Remote MCP server (preview)

A hosted HTTP MCP server per KQL database gives schema discovery, NL→KQL, and
query execution. **It connects from Claude Code** — through a `headersHelper`
command supplying an `az` bearer at the `https://api.fabric.microsoft.com`
audience, measured 2026-09-14 on CLI 2.1.268 against this exact
workspace/item-bound shape over two rounds. What fails is Claude Code's
**automatic** OAuth flow, which registers via Dynamic Client Registration that
Microsoft's auth server doesn't support — a fact about the flow, not about the
endpoint. Watch the failure text on this URL shape: a helper that yields no
credential prints `Error dialing <url>`, which reads like a network fault and
is an auth one. The local `fabric-rti-mcp` (`uvx microsoft-fabric-rti-mcp`)
stays worth preferring for breadth rather than reachability — it also reaches
ADX and Eventstream. URL pattern, auth requirements, and the config block:
[references/remote-mcp.md](references/remote-mcp.md).

## Reference

- Microsoft Learn: [Eventhouse overview](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse)
- Full MS Learn link bundle (KQL management commands / ingestion / mappings / materialized views / update policies / monitoring / REST query API): [references/REFERENCE.md](references/REFERENCE.md)

## See also

- rest-api skill — `kqlDatabases` listing endpoint and pagination; `kusto.kusto.windows.net/.default` audience details in its `references/auth.md`; the `fab` CLI for Eventhouse item creation, principals and exports in its `references/cli.md`
- iq-items skill — the *other* graph workload: the standalone Fabric **GraphModel** item (GQL / ISO-39075 over OneLake). Different engine; the KQL graph operators above do NOT apply there.
