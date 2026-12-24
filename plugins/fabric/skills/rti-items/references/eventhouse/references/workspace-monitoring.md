# Workspace monitoring

Fabric's cross-item log store, in preview: one KQL database that
supported items write logs and metrics to, read with KQL. This file
holds what applies to every workload: the two setups, collection,
access, retention and the ready-made assets. A workload's own tables and
queries stay with its own reference, as the last section lists. Learn's
[overview](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview)
and
[configuration page](https://learn.microsoft.com/fabric/fundamentals/enable-workspace-monitoring)
were read for all of it on 2026-10-24 and again on 2026-12-11. What is
measured comes from client workspaces, read-only each time: a legacy
setup on 2026-10-24, a monitoring item on 2026-12-11, and one with rows
in it on 2026-12-22.

## Two setups

**The monitoring item** is the current form: Workspace settings →
**Monitoring** creates an item of type `Monitoring`. In its own
workspace it provisions an Eventhouse, its KQL database, an Eventstream
and an Activator. The alternative is to send to the Eventhouse of
another monitoring item in the same Azure region, to centralize several
workspaces. One monitoring item that kept its own Eventhouse made five
children, each with `logicalId` null (2026-12-11):

| Type | Display name |
| --- | --- |
| `Eventhouse` | `<item>_Eventhouse` |
| `KQLDatabase` | `<workspace>_<item>_Database` |
| `Eventstream` | `<item>_EventStream`, capital S |
| `Reflex` | `<item>_Activator`, made with no alert set up |
| `OperationsAgent` | `<item>_OperationsAgent`, where that option was taken |

**The destination cannot be changed later**, and only one monitoring
item collects for a workspace. Creation offers two more options: a
custom endpoint on the Eventstream, which can be turned on only then
during the preview, and an Operations Agent, which can never be turned
off, though one read `properties.state` `Inactive` with the settings page
listing it as enabled (2026-12-22). The database name matched `<workspace>_<item>_Database` exactly
where both names held only letters, digits and `_` (2026-12-11). Per
Learn, any character a KQL database name refuses becomes `_`, and a
name past 256 characters is truncated and given a hash.

**The legacy setup** is the old **Log workspace activity** toggle, which
creates a monitoring Eventhouse in the workspace itself. Moving off it is
manual: turn the toggle off, take the migration banner, configure the
monitoring item and turn collection on. Old data stays in the legacy
Eventhouse, and new telemetry can take an hour to arrive. Going back
means deleting the monitoring item.

**Tell them apart over REST** with
`GET /v1/workspaces/{wsId}/items?type=Monitoring`. One client workspace
returned none on 2026-10-24, and no monitoring Activator, yet listed an
Eventhouse `Monitoring Eventhouse`, a KQL database
`Monitoring KQL database` and an Eventstream `Monitoring_Eventstream`:
the legacy setup, by inference, though Learn's legacy section names only
the Eventhouse. A monitoring item's workspace returned that item to the
same call, with the children above in its item list (2026-12-11).

## Before it can be turned on

For the monitoring item, per Learn:

- A Premium or Fabric capacity on the workspace, and the caller a
  workspace admin.
- The tenant setting **Workspace admins can turn on monitoring for their
  workspaces**, which a Fabric administrator manages.
- **Users can create Fabric items** on for the caller. Without it the
  **Monitoring** option is unavailable, with no error.
- The tenant setting **Allow monitoring data collection**. Without it,
  no data flows into the monitoring Eventhouse (Learn, read
  2026-12-11; not on the page's 2026-10-24 list).

A workload may need an opt-in of its own on top: an eventstream emits
only with **Log Eventstream activity** on
([eventstream.md](../../eventstream/eventstream.md)).

**There is a REST route now** (Learn, read 2026-12-11), in preview:
Create, Get, List, Update and Delete Monitoring, and Get and Update its
definition, under `/v1/workspaces/{wsId}/monitoringItems`. A Learn
search on 2026-10-14 had found none. The
[definition](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/monitoring-definition)
is one part, `MonitoringProperties.json` (format `MonitoringV1`), plus
`.platform`. It holds the routing (`dataCollectionSettings`, an `Auto`
or `Linked` Eventhouse, an optional custom endpoint) and
`operationsAgent`. Of these routes only Get Monitoring was called here:
it answered a user, `properties.dataCollectionState` `Enabled` with
collection on (2026-12-22). A monitoring item's definition, read by the generic `getDefinition`, matched that
shape (2026-12-11):

```json
{
  "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/monitoring/definition/monitoringProperties/1.0.0/schema.json",
  "dataCollectionSettings": [
    { "sources": { "workspaceDiagnostics": { "mode": "All" } },
      "destinations": { "eventhouse": { "mode": "Auto" } } }
  ],
  "operationsAgent": { "enabled": true }
}
```

**Set it up in each workspace; a deploy leaves collection off.** Learn
lists workspace monitoring, in preview, for
[Git integration](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration#supported-items)
and
[deployment pipelines](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines#supported-items)
(read 2026-12-22), but the definition does not hold the collection state
(*Collection*), and fabric-cicd has no type for the item
(`deploy`'s `references/fabric-cicd.md`). Keep in Git what is built on the
logs, the querysets and dashboards. How the item and its children behave
in a Git-connected workspace is unmeasured.

## Collection

Collection is **off** when a monitoring item is created. Turn it on in
the item, which can also stop and resume it, keeping what it collected.
**The definition does not say whether collection is on**: with
collection on, it held only the routing and `operationsAgent`
(2026-12-11), as Learn's definition page says it would. Get Monitoring's
read-only `properties.dataCollectionState`, `Enabled` or `Disabled`,
gives the state per Learn. Learn says enable and disable operations
change it, but the API's operation list held neither on 2026-12-11.
Nothing is backfilled. Learn says a table "might not appear" until its
item emits, yet both setups held every table while it was empty: the
legacy database its 27 (2026-10-24), and a monitoring item's database
its 32 (2026-12-11). So a `getschema` needs no data. The monitoring
item's 32 still held no rows when read twice, the last ending at
19:55Z, on the day collection was turned on; the time it was turned on
went unrecorded. For a new item Learn gives no bound: the first records
come after a time that "depends on item activity and ingestion
latency". So that reading proves nothing about delay.

**With collection on and items running, rows came within minutes**, all
but `WarehouseExecutions`, about three hours late (`data-items`'
`references/warehouse/references/monitoring.md`). `EventhouseMetrics`
filled first, and about 40 minutes in, 8 of the 32 tables held rows.
Event time to `ingestion_time()`, in seconds (observed 2026-12-22, one client workspace):

| Table | Rows | Median | Max |
| --- | --- | --- | --- |
| `FabricDataPipelinesActivityRunsLogs` | 75 | 75 | 128 |
| `EventhouseQueryLogs` | 27 | 76 | 109 |
| `ItemJobEventLogs` | 29 | 91 | 144 |
| `SemanticModelLogs` | 1,219 | 96 | 146 |

**How a monitoring item's database fills**, from its `DatabaseSchema.kql`
and its Eventstream's topology (2026-12-11):

- The Eventstream's one destination, `FabricMonitoringDestination`,
  ingests straight into `RawLogs` through the mapping `RawLogsMapping`.
  `RawLogs` has a single `records:dynamic` column, and the topology
  shows no source node.
- 31 update policies, one per typed table, each call
  `<Table>RecordsExpand()`. That function `mv-expand`s `records` and
  keeps the rows whose `PlatformMonitoringTableName` names the table;
  `SemanticModelLogs`' filters on `ArtifactKind == 'Dataset'` instead.
- `RawLogs` keeps nothing: its retention is `SoftDeletePeriod`
  `00:00:00`. It reads empty whether or not data flows, so query the
  typed tables.

Either setup can miss telemetry a workload starts writing after
monitoring was turned on: Learn's fix is to disable and re-enable
workspace monitoring
([configuration page](https://learn.microsoft.com/fabric/fundamentals/enable-workspace-monitoring)
§ Troubleshooting, read 2026-12-11), on the legacy setup by turning
**Log workspace activity** off and on. The monitoring item has a data
collection control that stops and resumes collection (same page § "Stop
or resume collection", read 2026-12-23), but Learn does not say that is
what its fix means, and it was not tried here: report the missing
telemetry to the user with both, and change nothing on the item. The
legacy setup cannot filter what it ingests, and its user data operation
logs never arrive, though the table exists.

## Reading it

- **Query it with KQL** as [eventhouse.md](../eventhouse.md)
  § *Connection* says, `db` set to the database's item ID, which works
  on either setup. A monitoring item's database also takes its display
  name as `db`, because its `PrettyName` is that name (2026-12-11). On
  the legacy database, `PrettyName` was the Eventhouse's name, and `db`
  set to the item's own name failed (2026-10-24, § *Monitoring*).
- **Definitions depend on the setup.** On the legacy setup,
  `getDefinition` answered 401 on the Eventhouse, its database and its
  eventstream (2026-10-24). On a monitoring item, the same user's calls
  answered (2026-12-11):

  | Item | `getDefinition` |
  | --- | --- |
  | `Monitoring` | `200`, `MonitoringProperties.json` and `.platform` |
  | `Eventhouse` | `202`, then `Succeeded`: `EventhouseProperties.json` (`{}`) and `.platform` |
  | `KQLDatabase` | `202`, then `Succeeded`: `DatabaseProperties.json` and `DatabaseSchema.kql`, every table, function and policy |
  | `Reflex` | `200`, `ReflexEntities.json` (`[]`) and `.platform` |
  | `Eventstream`, `OperationsAgent` | `401` `Unauthorized`, `User is not authorized` |

  The Eventstream's shape is readable without its definition: `GET
  .../eventstreams/{id}/topology` answered 200. `rest-api`'s
  `references/gotchas.md` indexes the 401.
- **Read-only, per Learn**, yet a monitoring item's database reported
  `databaseType` `ReadWrite` over REST and `DatabaseAccessMode`
  `ReadWrite` in `.show databases` (2026-12-11). Its definition said
  `ReadWrite` too. No write was tried, so whether one is refused is
  unknown.
- **Who can read.** Contributors and above query it, in either setup.
  The monitoring item's database can also be shared outside the
  workspace with **Share**; the legacy one only by a Member or Admin
  role. `EventhouseQueryLogs.QueryText` keeps each query whole, so a name
  typed as a literal is readable by all of them (2026-12-22).

## Retention, capacity and limits

- Retention is 30 days by default. A monitoring item's database had
  these defaults (2026-12-11):
  - The database and its 31 typed tables: `SoftDeletePeriod` 30 days,
    hot cache 30 days.
  - `RawLogs`: `SoftDeletePeriod` `00:00:00`, so it keeps nothing
    (*Collection*).
  - The definition: `oneLakeCachingPeriod` and
    `oneLakeStandardStoragePeriod` `P30D`.

  To read them, bracket the ID:
  `.show database ['<id>'] policy retention`. Bare, it answered 400
  (eventhouse.md § *Monitoring*). Change the retention, and the caching
  period, which must not exceed it, under the database's **Manage** →
  **Data policies**.
- It runs on Fabric capacity. Its ingestion, Eventhouse operations,
  queries and Real-Time Dashboards keep running while the capacity is
  throttled; Power BI reports and Activator alerts over it are
  throttled. Learn recommends one central monitoring Eventhouse on a
  capacity of its own.
- Each workspace that sends to another monitoring item gets its own KQL
  database there, counting toward that workspace's 1,000-item limit.
- Private links: the monitoring item supports them (if setup fails,
  turn them off, enable monitoring, turn them back on); the legacy setup
  does not.

## Ready-made queries and dashboards

None covers every workload, and none covers Eventstream (all read
2026-10-24):

- **Built-in templates**: the monitoring Eventhouse's **Fabric
  Monitoring** ribbon button makes an Eventhouse or a Semantic Model
  Real-Time Dashboard.
- **[`fabric-toolbox` dashboards](https://github.com/microsoft/fabric-toolbox/tree/main/monitoring/workspace-monitoring-dashboards)**:
  a Real-Time Dashboard JSON and a `.pbit`. The dashboard queries the
  Eventhouse and `SemanticModelLogs` tables only.
- **[`fabric-samples` queries](https://github.com/microsoft/fabric-samples/tree/main/workspace-monitoring)**:
  folders for five Eventhouse log types, GraphQL, mirrored databases and
  semantic models.

## The tables, and who covers them

A monitoring item's database held 32 tables on 2026-12-11. They were
the 27 of a legacy database on 2026-10-24, plus `DeploymentPlanChanges`,
`GraphModelNLToQueryLogs`, `GraphModelQueryLogs`, `MapLogs` and
`VariableLibraryChanges`. The four Eventstream tables had the same
columns in both setups. The legacy database's other columns were not
recorded. Learn's
[supported-telemetry list](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview#supported-telemetry)
(read 2026-12-11) names a workload for every table but the last row's.
It also lists SQL database metrics, which no table here held.

| Tables | Learn | Covered here by |
| --- | --- | --- |
| `EventStreamDiagnosticLogs`, `EventStreamErrorMetrics`, `EventStreamMetrics`, `EventStreamNodeStatus` | [Eventstream](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/fabric-workspace-monitoring) | [eventstream's monitoring.md](../../eventstream/references/monitoring.md): measured columns, KQL |
| `EventhouseCapacityThrottlingStateLogs`, `EventhouseCommandLogs`, `EventhouseDataOperationLogs`, `EventhouseIngestionResultsLogs`, `EventhouseMetrics`, `EventhouseQueryLogs`, `EventhouseScaleoutEventsLogs`, `EventhouseSizeSuboptimalLogs` | [Eventhouse](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-eventhouse) | Learn links in [REFERENCE.md](REFERENCE.md) § *Monitoring* |
| `ItemJobEventLogs` | [Item job events](https://learn.microsoft.com/fabric/fundamentals/item-job-event-logs) | `data-items`' `references/dataflow/references/REFERENCE.md` § *Workspace monitoring*, for dataflows |
| `WarehouseExecutions`, `SemanticModelLogs` | [Warehouse](https://learn.microsoft.com/fabric/data-warehouse/warehouse-workspace-monitoring), [semantic models](https://learn.microsoft.com/fabric/enterprise/powerbi/semantic-model-operations) | Learn links in `data-items`' `references/warehouse/references/monitoring-links.md` |
| `FabricDataPipelinesActivityRunsLogs` | [Pipelines](https://learn.microsoft.com/fabric/data-factory/workspace-monitoring) | *A pipeline's steps*, below |
| `CopyJobActivityRunDetailsLogs` | [Copy job](https://learn.microsoft.com/fabric/data-factory/copy-job-workspace-monitoring) | none |
| `ActivatorRuleNotifications` | [Activator](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-workspace-monitoring) | none |
| `EventSchemaSetOperations` | [Event schema set](https://learn.microsoft.com/fabric/real-time-intelligence/schema-sets/event-schema-set-operation-logs) | none |
| `GraphQLLogs`, `GraphQLMetrics` | [GraphQL](https://learn.microsoft.com/fabric/data-engineering/graphql-operations) | none |
| `MirroredDatabaseTableExecutionLogs` | [Mirroring](https://learn.microsoft.com/fabric/mirroring/monitor-logs) | none; it also logged a KQL database's OneLake availability copy, `ItemKind` `MirroredDatabase`, `ItemName` the database (2026-12-22) |
| `DataflowGen2Logs` | [Dataflow Gen2](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-workspace-monitoring) | `data-items`' `references/dataflow/references/REFERENCE.md` § *Workspace monitoring* |
| `QuerysetOperationLogs` | [KQL queryset](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-kql-querysets-with-workspace-monitoring) | none |
| `RealTimeDashboardOperationLogs` | [Real-Time Dashboard](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-real-time-dashboards-with-workspace-monitoring) | none |
| `DeploymentPlanChanges` | [Deployment plan](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-workspace-monitoring) | none |
| `GraphModelQueryLogs`, `GraphModelNLToQueryLogs` | [Graph](https://learn.microsoft.com/fabric/graph/workspace-monitoring) | none |
| `MapLogs` | [Map](https://learn.microsoft.com/fabric/real-time-intelligence/map/workspace-monitoring) | none |
| `FunctionSetMetrics`, `VariableLibraryChanges`, `RawLogs` | not listed; `RawLogs` is the landing table (*Collection*) | none |

### A pipeline's steps

**Join `FabricDataPipelinesActivityRunsLogs` to `ItemJobEventLogs` by run
ID, as a string.** In the step table `ItemName` holds the pipeline's item
ID and `ItemId` repeats `OperationId`, against
[Learn's schema](https://learn.microsoft.com/fabric/data-factory/workspace-monitoring),
which gives them as the pipeline's name and ID, so a join on `ItemId` or
a filter by name finds nothing. `PipelineRunId` is a guid and
`JobInstanceId` a string, so a bare join fails `Inconsistent data types
for the join keys`. This matched 6 of 6 runs:

```kql
FabricDataPipelinesActivityRunsLogs
| extend Run = tostring(PipelineRunId)
| join kind=leftouter (
    ItemJobEventLogs
    | where ItemKind == "Pipeline"
    | summarize JobRows = count() by JobInstanceId, PipelineName = ItemName
  ) on $left.Run == $right.JobInstanceId
```

Do not join on `CorrelationId`, which differed on 11 of 75 rows. The
table also holds `ErrorCode`, `ErrorMessage`, `ActivityInput`,
`ActivityOutput` and `RetryCount`, which Learn omits, and lacks the
`IngestionTime` Learn lists: use `ingestion_time()`. `ActivityInput` and
`ActivityOutput` were blank on all 75, none of them a failed step or a
copy. A notebook the pipeline runs has job rows of its own, `ItemKind`
`SynapseNotebook` (observed 2026-12-22, one client workspace).
