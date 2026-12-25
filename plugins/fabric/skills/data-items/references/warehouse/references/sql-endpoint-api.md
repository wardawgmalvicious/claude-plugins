# SQL analytics endpoint: definition and REST

A SQL analytics endpoint's REST operations beyond the generic item set,
chiefly the metadata refresh and the metadata sync upgrade. Generic
CRUD, long-running operations and pagination are `rest-api`'s,
§ Long-Running Operations. The warehouse item is
[warehouse-api.md](warehouse-api.md)'s.

| | |
| --- | --- |
| REST `type` | `SQLEndpoint`, under `/workspaces/{ws}/sqlEndpoints/{id}` |
| Git folder | none of its own: an endpoint is a child of a lakehouse, warehouse or mirrored database, and the preview that versions its definition as a DacFx project has no dedicated Learn page ([platform-features.md](platform-features.md) § "Source Control and CI/CD") |
| Learn definition | none found (searched 2026-10-20) |
| Spec folder | [`sqlEndpoint/`](https://github.com/microsoft/fabric-rest-api-specs/tree/main/sqlEndpoint): `swagger.json`, `definitions.json`, `examples/` |
| Spec read | `ec85f05`, 2026-11-21 (folder last changed `ec85f05`, 2026-11-17): 9 operations, 8 beyond the generic list |

## Definition

None in the spec: the folder has no definition type and no
`getDefinition` or `updateDefinition`, and Learn's *SQL Endpoint Items*
group lists the connection string, the list, the refresh (read
2026-10-20) and the three metadata sync calls (read 2026-11-21). What
the endpoint's CI/CD preview serializes is unmeasured beyond
[platform-features.md](platform-features.md)'s "What's New row only"
caveat. An endpoint is made by its parent item, not by a create
call.

## REST beyond the generic set

Under `https://api.fabric.microsoft.com/v1/workspaces/{ws}/sqlEndpoints/{id}/`
unless the path tail is absolute. The table is the spec's,
at the SHA above, with *On Learn* filled from Learn's
*Items* and *SQL Audit Settings* groups (read 2026-10-20, the metadata
sync rows 2026-11-21) and *Measured*
from this skill's files, which record `refreshMetadata` alone.

| Method | Path tail | Does | Body | Flags | On Learn | Measured |
| --- | --- | --- | --- | --- | --- | --- |
| `POST` | `/workspaces/{workspaceId}/sqlEndpoints/{sqlEndpointId}/refreshMetadata` | Refreshes tables within a SQL analytics endpoint | `timeout`, `recreateTables`, `tables` | LRO | yes | 2026-12-24 |
| `GET` | `metadataSyncMigrationStatus` | Gets the metadata sync migration status of the specified SQL analytics endpoint | | preview | yes | no |
| `POST` | `preflightMetadataSyncUpgrade` | Assesses the specified SQL analytics endpoint for a metadata sync upgrade | | LRO, preview | yes | no |
| `POST` | `upgradeMetadataSync` | Upgrades metadata sync for the specified SQL analytics endpoint | | LRO, preview | yes | no |
| `GET` | `/workspaces/{workspaceId}/sqlEndpoints/{sqlEndpointId}/connectionString` | Returns the SQL connection string of the specified warehouse | | | yes | no |
| `GET` | `settings/sqlAudit` | Returns the settings associated with the SQL endpoint | | | yes | no |
| `PATCH` | `settings/sqlAudit` | Update settings associated with the SQL endpoint | `state`, `retentionDays`, `predicateExpression` | | yes | no |
| `POST` | `settings/sqlAudit/setAuditActionsAndGroups` | Update the audit actions and groups for this SQL endpoint | | | yes | no |

**`refreshMetadata` is the one worth knowing.** It refreshes the
endpoint's tables on demand (Learn: "Refreshes tables within a SQL
analytics endpoint"). The body, all optional (spec, read 2026-10-20):

| Field | Does |
| --- | --- |
| `timeout` | how long the request may run before timing out; 15 minutes by default, 24 hours at most |
| `recreateTables` | `true` drops and recreates the tables from their source definitions, to clear an inconsistency; with `tables`, the reset covers only those tables; `false` by default |
| `tables` | a list of `{ schema, tableNames }` to refresh only those; the schema must not be a reserved system schema |

With no body it refreshes every table. A `200` carries a `value` list, one
entry per table: `tableName` (as `schema.table`), `startDateTime`,
`endDateTime`, `status` (`Success`, `Failure` or `NotRun`),
`syncArchitectureVersion` (`V1` or `V2`, a preview field),
`lastSuccessfulSyncDateTime` and, on a failure, `error`
([Learn](https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/refresh-sql-endpoint-metadata), read 2026-12-24).
The spec's examples are four: all tables, selected tables,
`recreateTables` with selected tables, and user-defined schemas. The
operation is flagged long-running, so a `202` is polled as `rest-api`
§ Long-Running Operations says; one call on seven V2 tables answered
`200` with nothing to poll, each `Success` in about 2.3 seconds
(observed 2026-12-24, 2.1.358).

**It does not clear every lag.** It brought tables rebuilt from an
Eventhouse's OneLake copy level in seconds, yet left `Msg 24549`
(`tablelog`) on others, which cleared on their own within hours
(observed 2026-12-07 and 2026-12-08, 2.1.335): `rti-items`'
`references/eventhouse/references/onelake-availability.md`.

**`recreateTables` drops and recreates the endpoint's tables**, by the
spec's own wording. What that does to objects defined on them in the
endpoint (permissions, statistics) is not documented and unmeasured:
check on a non-production endpoint first.

**The three metadata sync calls upgrade a legacy endpoint**, in order
(Learn and spec, read 2026-11-21):

- `metadataSyncMigrationStatus` returns `syncArchitectureVersion`, `V1`
  (legacy) or `V2` (new), which stays at the source version until a
  migration ends; `itemMigrationDirection` while one runs; and
  `lastMigrationAttempt` and `tableFailures` for the last one.
- `preflightMetadataSyncUpgrade` converts no table and returns
  `evaluatedTableCount`, `eligibleTableCount` and `blockers`, each a
  table with its `correctiveAction`.
- `upgradeMetadataSync` converts the tables and returns
  `syncArchitectureVersion`, `itemMigrationStatus` (`Succeeded`,
  `PartiallySucceeded` or `Failed`) and `tableStatuses`, one per table.
  A resend retries only the tables not yet on V2.

The two `POST`s are long-running, need write permission on the endpoint
and `Item.ReadWrite.All` or `SQLEndpoint.ReadWrite.All`, and fail
`LockConflict` while another lock-holding operation runs on it. All
three are preview, by Learn's note and the spec's flag, though the sync
itself is GA. When to upgrade and what blocks a table:
[spark.md](../../spark/spark.md) § New SQL analytics endpoint metadata
sync. Unmeasured here.

Time travel on the endpoint is gated on the *New metadata sync* setting
([time-travel-and-recovery.md](time-travel-and-recovery.md)); no source
here says whether the REST refresh interacts with it.

## Measured deltas, and where to look next

None recorded. When this file runs out, read the spec's `swagger.json`
and the operation's `examples/` file, then Learn's REST group pages.
Re-read the spec from the SHA above: its commits are weekly, "Updating
swagger files".
