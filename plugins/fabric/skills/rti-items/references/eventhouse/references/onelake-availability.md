# Schema evolution with OneLake availability ON

Enabling OneLake availability narrows the schema-evolution surface. `eventhouse.md`
carries the headline restriction; the full matrix and the off/on workaround
are here.

## With OneLake availability ON

When OneLake availability is enabled on the database or table, the supported schema-evolution surface narrows:

| Operation | Allowed with availability ON |
|---|---|
| Add column | ✅ (April 2026+), though Spark may then refuse an older copy (below) |
| Delete column | ✅ (April 2026+), turning the copy to column mapping (below) |
| Alter column type | ❌ |
| Rename table | ❌ |
| Apply Row-Level Security | ❌ |
| Delete / truncate / purge data | ❌ |

Pre-April 2026 behavior required disabling availability for *any* schema change. For unsupported ops (type change, rename, RLS, data deletes) the workaround is still: turn OneLake availability **off**, perform the change, turn it back on. Toggling off soft-deletes the OneLake mirror; toggling back on backfills.

**A column add with availability on can break every Spark read of an
older copy.** Kusto takes `.alter-merge table T (NewCol:string)`, but
where the copy's Delta schema declares its columns `"nullable":false`,
the add writes a metadata-only commit, and Spark's vectorized Parquet
reader then refuses each older file lacking the column:
`[FAILED_READ_FILE.NO_HINT]`, caused by `Required column is missing`,
through a lakehouse shortcut too, so a notebook reading many tables
stops at the first (observed 2026-12-07, 2.1.335; Learn's *Turn on
OneLake availability* says only that adding a column is supported, read
2026-12-07). Copies made more recently declare `"nullable":true`. Before
the add, decode the copy's newest `metaData.schemaString` rather than
grep the log: it is JSON inside a JSON string, so the file spells it
`\"nullable\":false`; a later `metaData` overwrites an earlier one; and
once log cleanup has run, the newest may sit only in a checkpoint
file (Delta `PROTOCOL.md`, *Change Metadata* and *Checkpoints*,
read 2026-12-08). Where a field has `"nullable":false`, rebuild the copy
right after the add:
`.alter-merge table T policy mirroring dataformat=parquet with (IsEnabled=false)`,
then the same with `(IsEnabled=true)`, which rewrote it from version 0
with every column nullable (observed 2026-12-07, 2.1.335), so a
streaming or change-feed reader's checkpoint and time travel to the old
versions no longer apply (inferred). `Backfill=true` is untested here:
the command's page gives `Backfill` a default of `false` (Learn,
*.alter-merge table policy mirroring command*, read 2026-12-08), while
*Turn on OneLake availability* says turning availability back on
backfills the history (read 2026-12-08), and every rebuild here, run
without it, came back whole. Tables up to 10.9M rows came back in about
1 to 2 minutes (observed 2026-12-07, 2.1.335); follow
`.show table T operations mirroring-statistics`
(`CompletionPercentage`, `IsExportRunning`). **No reader runs on the
table until the copy is whole**: it reads a partial table without
error, and the SQL analytics endpoint over a shortcut lagged that
statistic: by 90 seconds in a sandbox, while in a second environment,
of 32 copies rebuilt together, 14 still read 0 rows and the old schema
9 to 11 minutes after their rewrite (observed 2026-12-07, 2.1.335).
Rather than wait, call `refreshMetadata` for the rebuilt tables
(`data-items`' `sql-endpoint-api.md`), which brought all 14 level with
Kusto in about 10 seconds, and count with
`OPTION (USE HINT ('DISABLE_RESULT_SET_CACHE'))`, since a repeat count
came from the result set cache. A rebuild also writes every column
Kusto holds, so a column the old copy never carried reaches every
reader with a fixed column list at once: one added days before showed
on 3 of 36 tables before the rebuild and 35 after (observed 2026-12-07,
2.1.335; why the old copies lacked it is inferred). Whether a later add
on a rebuilt copy reads cleanly is untested.

**To know that given rows reached the copy, compare
`LastExportedDataTime` with their `ingestion_time()`**, from
`.show table T operations mirroring-status`
([Learn](https://learn.microsoft.com/kusto/management/show-table-operations-mirroring-status-command?view=microsoft-fabric),
read 2026-12-21). Equal or later, with `LastExportResult` `Completed`,
means they are in it; `CompletionPercentage` 100 and `Latency`
`00:00:00` say nothing of rows ingested since. It matched the newest
exported row's to the tick while the SQL analytics endpoint still counted
neither of two exported rows (observed 2026-12-21, one client estate).
`TargetLatencyInMinutes` is a ceiling: those two exported in 100 s under
180.

**A row's file time in the copy is not when the row arrived.** The service
"continuously optimizes the Delta table by compacting small Parquet files
into larger ones"
([Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-house-onelake-availability#near-real-time-latency),
read 2026-12-24), and `_metadata.file_modification_time` moves with it.
Over 13 tables and eight days, 2,274 single files were rewritten a median
3.5 and at most 11 minutes after landing, and 38 merges each took in many
files; the four read file by file each held a whole UTC day
(observed 2026-12-24, one client estate). So order no rows by it, recent
ones included: a rewrite minutes after landing can put the older of two
rows last. End the sort in a key that cannot tie, and where arrival order
matters, store it as a column when the row is sent.

**A rewritten copy can also fail on the endpoint for hours, and
`refreshMetadata` does not cure it.** Of 23 copies rewritten together
in a second environment, most failed a count through the endpoint with
`Msg 24549, Level 18, State 40` … `Encountered internal error 71 (of
category 'tablelog') while attempting to process physical metadata.`,
while a DuckDB `delta_scan` of the same paths read each copy whole,
matching Kusto. They read again within hours with nothing done; one
table rewritten again later failed again and cleared later that day
(observed 2026-12-08, 2.1.335). An ordinary append can bring it on too:
one table read through the endpoint, a two-row `.append` exported, and
the next read, about two minutes later, failed 24549, availability never
toggled, while Spark read the copy whole (observed 2026-12-21, one client estate;
that the append caused it is inferred). Learn lists 24549 at severity 18 with
no cause or fix
([errors 23000 to 25999](https://learn.microsoft.com/sql/relational-databases/errors-events/database-engine-events-and-errors-23000-to-25999),
read 2026-12-08). So a readback failing 24549 is not the copy failing:
read the copy by Spark or `delta_scan` meanwhile, and retry the endpoint
later.

**A `.drop column` with availability on turns the table's OneLake copy
to Delta column mapping, irreversibly.** On a sandbox table it raised
the copy to reader 3, writer 7, the feature written `COLUMN_MAPPING`
where the Delta protocol names it `columnMapping`, and DuckDB then
refused the table (observed 2026-10-15). Column mapping's protocol
upgrade can't be downgraded
(Learn, *Column mapping for Delta tables*, read 2026-11-18), and
Fabric's Python-notebook readers, `deltalake` and Polars, lack it
(Learn, *Delta Lake table format interoperability*, read 2026-12-15),
bar `deltalake`'s `QueryBuilder` on the 3.12 kernel, which read a
Spark table's (`data-items`' `references/spark/spark.md` § "Spark or a
Python notebook"). DuckDB's `delta_scan` read that Spark table's too,
duckdb 1.4.5 on 2026-12-15, where a DuckDB of unrecorded version and
place refused the copy above, whose feature reads `COLUMN_MAPPING`, so
a Spark table's read is no evidence for a copy Kusto mapped:
`QueryBuilder`, and `delta_scan` at 1.4.5, are untried on one.
Learn's Eventhouse pages don't say a drop sets it, and whether Fabric
Spark reads a copy Kusto mapped is untested. Where a reader without
column mapping reads the copy, through a shortcut too, rebuild the table
rather than drop in place, and **keep the rows, the feed and the table's
own objects first: a row count keeps none of them, and `.drop table`
takes the table's ingestion mappings and policies with it** (Kusto
emulator, 2026-11-19; not yet run in Fabric). Not run end to end here:

1. Pause every feed into `T`, or what lands after the copy goes with
   the drop. An Eventstream destination pauses and resumes "When
   streaming was last stopped", which Learn says loses no data; the
   Eventhouse (Direct Ingestion) destination can't pause, so pause its
   source where that can, or stop the producer (Learn, *Pause and resume
   data streams*, read 2026-11-19).
2. Record the table's objects. Learn's
   `.show database <db> schema as csl script` returns the commands that
   create each table-level ingestion mapping and set each policy
   (*.show database schema command*, read 2026-11-19): keep the ones
   naming `T`. A bare `.create table` restores none, so a Direct
   Ingestion destination keeps sending to a `mappingRuleName` that is
   gone (`eventstream-api.md`), and a table-level retention or caching
   policy falls back to the database's, unnoticed.
3. Copy the rows without the column,
   `.set T_hold <| T | project-away Col`, check `T_hold`'s count against
   `T`'s, and stop for the user's yes.
4. Right before `.drop table`, which deletes the copy, check the counts
   again: a count that moved is a feed step 1 missed.
5. `.create table` without the column, its columns in `T_hold`'s order,
   since ingest from query matches columns by position, not name; rerun
   step 2's mapping and policy commands, the column taken out of each;
   turn availability back on; and run
   `.clear table T cache streamingingestion schema` where streaming
   ingestion feeds it.
6. `.append T <| T_hold` and check the count again. Learn advises
   `with (distributed=true)` past 1 GB and each ingest under 1 GB, split
   across commands; `async` returns at once, its result in
   `.show operations` (Learn, *Ingest from query*, read 2026-11-19).
7. Resume the feed from when it stopped, see new rows land in `T`, and
   only then drop `T_hold`.

`iq-items`' `references/ontology.md`, *No delta column mapping*, is the
same hazard from the reader's side.

**Turn availability off with the portal toggle or
`.alter-merge table T policy mirroring dataformat=parquet with (IsEnabled=false)`,
whose `dataformat` the syntax requires (Learn, *.alter-merge table
policy mirroring command*, read 2026-12-07) — never
`.delete table policy mirroring`.** The two sound interchangeable and
are not: disabling means *"the underlying mirroring data is
soft-deleted and retained in the database"*, whereas *"deleting or
dropping the table mirroring policy will permanently delete the delta
table in OneLake."* Both quotes are Microsoft's, and its
mirroring-policy page nonetheless describes `.delete table policy
mirroring` as the way "to soft-delete the current mirroring policy",
contradicting its own warning further up the same page. Trust the
warning. Where guidance says "toggle X off", name the safe command —
the destructive verb is the better-known one.

A rename attempted while availability is on does not report this
cleanly: it surfaces as a `520` claiming to be temporary. See
`rest-api`'s `references/gotchas.md`.
