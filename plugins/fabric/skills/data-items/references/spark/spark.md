# Spark / PySpark in Fabric

This file holds notebooks, lakehouses and the Spark item definitions.
Each job below has a reference of its own: read it before answering one.
An item's definition and REST calls have files of their own; past one,
the REST spec's folder, then Learn, by `microsoft-learn-mcp`, or with no server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read 2026-11-07). A live page that contradicts a line
here wins: say so, act on the page, and route the fix by
`capture-learning`, bar a dated measured line that names the page it
overrules and the call that measured it, which a page changed since its date
sends back to re-measure. An observed claim is cited or marked pending a doc
check, and stands, marked observed, only where no page covers it.

| The job | Read first |
| --- | --- |
| A notebook's definition, its cell shape, or its run, Livy session and job instance calls; testing Spark code from the CLI in a throwaway notebook | [notebook-api.md](references/notebook-api.md) |
| A Spark job definition's V1 or V2 definition, or its run and Livy calls | [spark-job-definition-api.md](references/spark-job-definition-api.md) |
| An environment's definition parts, or its staging, library and publish calls | [environment-api.md](references/environment-api.md) |
| A lakehouse's definition, shortcuts, `enableSchemas` create payload, or its table, maintenance and MLV calls | [lakehouse-api.md](references/lakehouse-api.md) |
| Workspace Spark settings and custom pools (the spec's `spark` folder, not an item) | Learn's [Workspace Settings](https://learn.microsoft.com/rest/api/fabric/spark/workspace-settings) and [Custom Pools](https://learn.microsoft.com/rest/api/fabric/spark/custom-pools); the default runtime, `environment.runtimeVersion`, is read and set as *Delta MERGE* shows; nothing else here is measured |
| A Spark job queued, slow or failed; Livy sessions; the History Server | [spark-monitoring.md](references/spark-monitoring.md) |
| Error handling in a notebook's code | [error-handling.md](references/error-handling.md) |
| A materialized lake view | [mlv.md](references/mlv.md) |
| AI Functions on a DataFrame | [ai-functions.md](references/ai-functions.md) |
| A whole outcome, such as a medallion build or a reconciliation, handed to Fabric to run autonomously | § Project Osmos, below |

## Project Osmos: a whole outcome, run in Fabric (preview)

**Asked to have a whole outcome run autonomously in Fabric, name
Microsoft's service for it, the Fabric data engineering agent (Project
Osmos), with the limits below, and let the user choose.** Given one
end-to-end outcome and a default lakehouse, it plans, writes and runs
Spark notebooks on SparkCore, validates the result, and keeps running
after the local client disconnects (Learn's
[overview](https://learn.microsoft.com/fabric/data-engineering/data-engineering-agent-overview),
read 2026-12-22). A local agent reaches it through Microsoft's own
[`project-osmos` skill](https://github.com/microsoft/skills-for-fabric/blob/main/plugins/fabric-skills/skills/project-osmos/SKILL.md),
in the `fabric-skills` plugin of `microsoft/skills-for-fabric`; this
skill holds no copy of it. A notebook the user wants written here is
still this file's.

The limits are from Learn's
[get started](https://learn.microsoft.com/fabric/data-engineering/data-engineering-agent-get-started)
page (read 2026-12-22):

- **Preview**, under the
  [supplemental preview terms](https://go.microsoft.com/fwlink/?linkid=2240967):
  not intended for production use, no service-level agreement, and
  perhaps only in selected regions.
- **A task consumes both Spark compute and language model tokens**, its
  testing and validation runs included (§ Monitor the task).
- **Not available for a workspace with outbound access protection on**
  (§ Current limitations), nor on a Fabric trial SKU (§ Prerequisites).
- **A tenant setting must be on** for the account and the capacity:
  *Users can use Copilot and other features powered by Azure OpenAI*. A
  capacity in a region without OpenAI needs the page's two cross-region
  settings too, and the user needs Contributor or higher on the
  workspace (§ Prerequisites).

## Settle before a write

**Before the first run or call that writes, alters or drops a table or a
file, settle these six.** Take the permission boundary from the request or
the repository's instructions alone, since the notebook's own code shows
what it writes, not what the user permits; the code may answer the other
five too. State all six before writing. Where one is still open and a
wrong guess could lose, duplicate or expose data, ask the user, or in a
handed-off task return the question to the caller; otherwise state the
default you took.

| Setting | The question |
| --- | --- |
| Permission boundary | Which named resources are read-only, and which writable? |
| Safety pattern | Staging, clone-and-promote, or direct iteration? |
| Promote step | How does verified staged output become the final output? |
| Rerun semantics | Does a rerun fail, append, deduplicate or replace? |
| Schema evolution | May the output schema change, and within what limits? |
| Artifact format and destination | What is saved, a notebook or something else, and where? |

They are the settings Learn has the user review before a Project Osmos
run, less its reasoning effort, applied here to any notebook or
lakehouse write (get started § Review the task settings, read
2026-12-22). **The permission boundary only guides the work: Fabric and
OneLake permissions enforce it**, so a resource that must not change is
protected by its permissions, not by the answer.

## Key Constraints

- Fabric Spark cannot access arbitrary external HTTP/HTTPS URLs — land data in lakehouse `Files/` first (via pipeline Copy activity, OneLake API, or curl)
- Use `abfss://` URI format for OneLake paths in Spark: `abfss://{workspace}@onelake.dfs.fabric.microsoft.com/{item}.Lakehouse/{path}`
- Use workspace GUIDs (not names) in ABFS URIs — spaces are not allowed
- `mssparkutils` for Fabric-specific notebook operations (credentials, secrets, file management)
- Use Delta Lake format for all Lakehouse tables

## Runtime Context vs Spark Session Config

Two different things that are often confused:

| Need | API |
|---|---|
| Workspace / item identity (workspace ID + name, notebook ID + name, default lakehouse ID + name, userId) | `notebookutils.runtime.context["currentWorkspaceId"]` (etc.) — a dict, documented public API, works in pure-Python notebooks |
| Spark session tuning (shuffle partitions, AQE, Delta settings, case sensitivity) | `spark.conf.set(...)` / `spark.conf.get(...)` |

`spark.conf.get("trident.workspace.id")` also returns the workspace ID but is internal Spark conf, not documented surface, and is unavailable in pure-Python notebooks. Prefer `notebookutils.runtime.context` for identity lookups; reserve `spark.conf.*` for session tuning.

## Power Query M in a notebook (preview)

`notebookutils.powerquery` runs Power Query M from a notebook and
returns PySpark DataFrames, through existing Fabric connections,
gateway-backed ones included. Learn marks it preview, **read operations
only** ([NotebookUtils Power Query utilities](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-power-query),
read 2026-11-21; its examples are PySpark, and it says nothing of a
Python notebook).

```python
notebookutils.powerquery.executeQuery(query_name, script, connections=None)
```

- **`query_name`** is a string or a list of unique, nonempty names. A
  string returns a DataFrame. **A list returns a `QueryResults`
  container, even for one name**: `successes` and `failures` dicts,
  `results["Q"]` (raises `QueryExecutionError` on a failed query),
  `get("Q")`, `is_all_success()` and `raise_if_failed()`.
- **`script`** is an M expression, which NotebookUtils wraps in an M
  document as a query of that name, or a whole M document. Several queries
  need a document that begins `section`, each requested one a `shared`
  member.
- **`connections`** are Fabric connection names or IDs, a string or a
  list; omit it for a query needing none. The M script still names the
  source, so its details must match the connection. A duplicate name
  needs the ID. The list is not assigned to queries by position: every
  query in the document sees all of it.
- **Limits**: 230 seconds per evaluation, 180 through a gateway; names
  to 80 characters; the document to 512 KiB as UTF-8, the wrapper
  included; up to 100 connections.
- `notebookutils.powerquery.help()` and `help("executeQuery")` list the
  module's own help.

## Spark or a Python notebook

**Write a Lakehouse table a Direct Lake model reads from Spark**, for
V-Order and deletion vectors. **A new workspace writes no V-Order**: its
default `writeHeavy` resource profile sets
`spark.sql.parquet.vorder.default` to `false`, so before that write set
it to `true`, or set `spark.fabric.resourceProfile` to `readHeavyForPBI`.
`readHeavyForSpark` doesn't set it, though Learn's
[V-Order](https://learn.microsoft.com/fabric/data-engineering/delta-optimization-and-v-order)
page says it does; its
[profiles overview](https://learn.microsoft.com/fabric/data-engineering/resource-profiles-overview)
and
[profile configurations](https://learn.microsoft.com/fabric/data-engineering/configure-resource-profile-configurations)
agree it doesn't (read 2026-12-10). A Python notebook with DuckDB or Polars
suits small reads, API ingestion and admin or metadata jobs, and pandas
only where a library needs it. Learn's
[Choosing a notebook kernel](https://learn.microsoft.com/fabric/data-engineering/fabric-notebook-selection-guide)
weighs the choice (read 2026-12-10). Its Delta feature table per engine
is dated June 2026, against Runtimes 1.3 and 2.0, and the open-source
engines ship often, so check a feature there, bar one a line below
measured since or scopes by kernel, which overrules it. In its order:

- **The table's Delta features.** No Python engine, delta-rs, DuckDB or
  Polars, writes deletion vectors, on by default from Runtime 2.0, and
  a write from one to a table that has them fails with compatibility
  errors. **Reading them takes DuckDB's `delta_scan`, or on the 3.12
  kernel `deltalake`'s `QueryBuilder`, each tried on the mounted path
  alone, `abfss` untried.** On 3.12, against a Runtime 2.0 table with
  one row deleted, `deltalake` 1.5.0's
  `DeltaTable(...).to_pyarrow_table()` and Polars 1.34.0's `read_delta`
  and `scan_delta` each refused the table, "not yet supported by the
  deltalake reader" or "by the polars delta scanner", on the mounted
  path, `to_pyarrow_table()` and `read_delta` by `abfss` too, while
  `QueryBuilder().register(<name>, DeltaTable(...)).execute(...)` and
  duckdb 1.4.5's `delta_scan` returned the nine rows left (observed
  2026-12-15, a client workspace, one run). The refusal names the
  table's reader features, not its rows, and deletion vectors are a
  Runtime 2.0 table's default feature, at reader 3 and writer 7, in
  the feature matrix of Learn's
  [Delta Lake table format interoperability](https://learn.microsoft.com/fabric/fundamentals/delta-lake-interoperability);
  the run's column-mapped table, created without
  `delta.enableDeletionVectors`, carried them too. So those calls refuse
  Runtime 2.0's tables whether or not a row was deleted. On 3.12,
  `QueryBuilder`'s read overrules for that call the interoperability
  page's § Current limitations, which says the pinned `deltalake` reads
  no deletion vectors, and Polars' refusal overrules the kernel guide's
  June 2026 table, which marks Polars' read supported (both read
  2026-12-15). On 3.10 and 3.11, which pin `deltalake` 0.18.2, Polars
  1.6.0 and duckdb 1.2.2, nothing was probed: expect `deltalake` and
  Polars to refuse, whatever the kernel guide's table marks, as the
  interoperability page says, naming `deltalake` as Polars' backend,
  though 3.12's Polars refused in its own scanner; read with
  `delta_scan` there, untried at 1.2.2, which the interoperability page
  offers for "some tables" `deltalake` cannot read. Neither
  delta-rs nor Polars reads type widening or V2 checkpoints.
  Spark alone writes V-Order, which speeds Direct Lake reads,
  and liquid clustering, identity and generated columns, Change Data
  Feed and type widening. Polars lacks column mapping. `deltalake`
  writes it only from python-v1.6.1, past every kernel's pin (its
  release notes, read 2026-12-15). On 3.12 its `QueryBuilder` read a
  renamed column, as DuckDB's `delta_scan` did, where
  `DeltaTable(...).to_pyarrow_table()` refused the table, which carried
  `deletionVectors` too (the same run); on 3.10 and 3.11 the kernel
  guide's no for delta-rs stands, unprobed. No Python engine reads a
  shallow clone.
- **The compressed data size.** Python engines are faster under about
  140 MB and still ahead at 1 to 2 GB; at 10 to 13 GB Spark with the
  Native Execution Engine is competitive and a single-node engine can
  run out of memory at low vCore counts; at 100 GB and above Spark is
  fastest. Learn's line: the Python kernel under about 1 GB, Spark at
  1 GB or growing to it, starting on a single-node 8-vCore session from
  the starter pool, which starts in about 5 seconds and scales out with
  no rewrite. Between 1 and 10 GB, where the engines trade places,
  benchmark on real data, each run its own job, not in an open session.
  Give both engines 8 vCores: the Python notebook by `%%configure`, and
  Spark by an Environment on the starter pool with one executor, since
  that pool by default adds a worker within minutes
  (Choosing a notebook kernel, read 2026-12-16). Alternate the two over
  several runs, confirm every run produced the same rows, and time each
  from submit to finish, recording its session start apart, since a slow
  start can decide a small job: the kernel guide gives this setup about
  5 seconds with a prewarmed pool, while customized compute can take
  2 to 5 minutes (Spark compute overview, read 2026-12-16). An
  Environment's compute is editable only once a workspace admin turns on
  **Customize compute configurations for items** (Spark compute
  configuration settings, read 2026-12-16).
- **The workload's shape.** API orchestration, REST or gRPC calls and
  small interactive exploration suit the Python kernel, whose default
  node is 2 vCores to the starter pool's 8.
- **The upkeep.** A table written only from Python engines needs
  OPTIMIZE and VACUUM LITE run by hand through delta-rs, and only
  Spark's full VACUUM clears orphaned files. DuckDB writes by INSERT
  alone and never writes a checkpoint, so its log grows unbounded.
  DuckDB and Polars have no live monitoring, Microsoft supports only
  their OneLake integration, and their APIs change between versions.

## Python notebooks (no Spark)

A Python notebook runs no Spark session, so most of this file does not
apply to it. **Tell the two apart by the `# META` header first**: a
Python notebook has `kernel_info.name: "jupyter"`, a
`jupyter_kernel_name` such as `"python3.12"` and cells in
`language_group: "jupyter_python"`, where a Spark one has
`synapse_pyspark`. The rest is from Learn, read in full 2026-10-27
([Python experience](https://learn.microsoft.com/fabric/data-engineering/using-python-experience-on-notebook),
[known limitations](https://learn.microsoft.com/fabric/data-engineering/notebook-limitation),
[`notebookutils.fs`](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-file-system)).

- **Compute is one node, 2 vCores and 16 GB by default.** The kernel is
  Python 3.10, 3.11 or 3.12, defaulting to 3.12. `%%configure` takes
  only `vCores` (4, 8, 16, 32 or 64 recommended), `defaultLakehouse` and
  `mountPoints`: no Spark conf, no `retriableOptions` documented there.
  Put it first, or restart the session.
- **Libraries come from `%pip` or `%conda` inline**, which behave alike
  and restart no kernel. Restart with
  `notebookutils.session.restartPython()`, not `sys.exit(0)`. A custom
  wheel goes in Built-in resources. Learn's Known limitations says
  environment integration is not available on Python notebooks, so there
  is no Environment item to attach.
- **An inline install is off in a pipeline or API run, Spark notebooks
  too**, Learn's Known limitations says. Turn it on with the run
  parameter `_inlineInstallationEnabled`: on the Job Scheduler run's
  parameter map, `{"value": "true", "type": "bool"}`, which installed
  and imported a package on both kernels. The `"type": "Boolean"` of
  Learn's list-shaped sample was refused there at submit, value `true`
  and `"true"` alike, on a Python notebook; the list shape itself is
  untested (a client workspace, 2026-11-12, one run each;
  [notebook-api.md](references/notebook-api.md) § Running a notebook).
  With no parameter, a Python notebook's `%pip` installed anyway, once,
  and a Spark notebook's run failed, twice. It is unsupported in a
  `notebookutils.notebook.run()` reference run and in high concurrency,
  and kept across no run, so a dependency can change between runs.
- **A relative path in `notebookutils.fs` is the local
  `/home/trusted-service-user/work`, not the default lakehouse.** Spark
  reads `Files/x` from the lakehouse; here that finds nothing, so use
  `/lakehouse/default/Files/x`. `cp()` runs as `fastcp()`, and `mv()`
  defaults `create_path` to `True`, where Spark's is `False`.
- **Delta needs no Spark here: delta-rs and DuckDB come preinstalled
  to read and write it**, with Polars and scikit-learn, though "some
  Delta Lake features might not be fully supported" (Python experience, read 2026-11-12).
  Which ones, and when they rule a Python notebook out: § Spark or a
  Python notebook, above.
  pandas, pyodbc and `requests` imported with no install as well (observed 2026-11-07, a client workspace's probe runs).
- **`notebookutils.data.connect_to_artifact()` returns a T-SQL
  connection** to a lakehouse, a warehouse or a SQL database, in
  preview and on Python notebooks only (Python experience, read 2026-11-12).
- **The run's own job instance ID is not in `runtime.context`**:
  `currentRunId` is filled in a reference run only
  ([runtime context](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-runtime), read 2026-11-12).
  The environment variable `MSNOTEBOOKUTILS_SPARK_SYNAPSE_NBS_RUNID`
  held it in every probe run, which is undocumented, so check it
  against the Job Scheduler's list before relying on it (observed 2026-11-07, a client workspace's Python notebook; Spark untested).
- **A variable library's limits are in `variable-library`**, which
  this section does not repeat.

## Lakehouse Setup

- **`enableSchemas` is set at lakehouse creation time only** and cannot be retrofitted; the create payload is in [lakehouse-api.md](references/lakehouse-api.md) § Creating one.
- Schemas use lowercase names by convention (`bronze`/`silver`/`gold` for medallion). `DROP SCHEMA <name> CASCADE` removes the schema with all its tables.
- **Cross-lakehouse Spark SQL** uses 3-part names, `lakehouse.schema.table`, within a workspace and 4-part ones, `workspace.lakehouse.schema.table`, across workspaces. Verify access permissions on each lakehouse.
- Lakehouse delete cascades irreversibly: SQL Endpoint deleted, all OneLake data permanently removed, shortcuts pointing in become inaccessible, dependent notebooks fail at runtime.
- **Shortcuts as definition payload**: `shortcuts.metadata.json` and its target types are in [lakehouse-api.md](references/lakehouse-api.md) § Definition.
- **`Context` and `SystemContext`, beside Tables and Files in the
  Explorer pane, are semantic views' (preview).**
  `Context/Semantic Views/<view>/` holds a view's YAML, and
  `SystemContext/Semantic Views/<view>/` the TMDL a publish generates,
  read-only. The folder name `Semantic Views` is exact, and renaming or
  deleting it by OneLake breaks every view in it; a published view also
  puts a read-only semantic model in the workspace, as a child of the
  lakehouse, and cannot publish where the workspace is connected to Git.
  The YAML, the publish and the lakehouse's two beta `semanticViews`
  calls are `iq-items`' `references/semantic-views.md` (Learn's
  [semantic views overview](https://learn.microsoft.com/fabric/fundamentals/semantic-views-overview),
  read 2026-12-10).

### Spark views

A Spark view stores no data: `CREATE OR REPLACE VIEW` saves its query,
and every read runs it
([Learn](https://learn.microsoft.com/fabric/data-engineering/lakehouse-spark-views)).
To keep the results, use a table or an MLV ([mlv.md](references/mlv.md)).

- **Only Spark and the lakehouse can read a Spark view.** The SQL
  analytics endpoint and semantic models, Direct Lake ones included,
  don't see it yet (Learn, 2026-10-24), so what a SQL query or a model
  must reach goes in a table or an MLV.
- **The notebook's default lakehouse decides where a view lands.** With
  schemas enabled, the view is a file in OneLake beside the tables, which
  a file property marks as a view, and after a refresh Lakehouse explorer
  lists it under its schema, where its menu renames or deletes it and
  Properties shows its query. Without schemas, the view goes to the
  metastore, and the explorer never shows it.
- **A non-schema lakehouse gets a OneLake view** from a session whose
  default lakehouse has schemas, with the target named in the view's name:

  ```sql
  CREATE OR REPLACE VIEW myworkspace.non_schema_lakehouse.my_view AS
  SELECT * FROM myworkspace.non_schema_lakehouse.my_table
  WHERE status = 'active'
  ```

- **A view can span lakehouses and workspaces.** Its query can join
  4-part names from any lakehouse you have access to, and a 4-part view
  name, `workspace.lakehouse.schema.my_view`, creates it outside the
  default lakehouse.

## Lakehouse Table Maintenance (impacts SQL Endpoint performance)

- Run `OPTIMIZE` regularly to compact small files (target 128 MB – 1 GB per file)
- Schedule `VACUUM` with the first frequent load. Each rewrite leaves the
  files it replaced until a `VACUUM` past the retention, 7 days by
  default, and `DRY RUN` lists what one would delete
  ([VACUUM](https://learn.microsoft.com/fabric/data-engineering/delta-lake-vacuum),
  read 2026-12-24). A micro-batched lakehouse with none held 93.26 GB of
  silver and gold for 3.21 GB live, about 53 GB of it under 7 days old and
  so out of a default `VACUUM`'s reach (observed 2026-12-23, one client estate):
  there, change the rewrite. To size one, set the table folders' bytes in
  OneLake against the live files' `size_bytes` from `deltalake`'s
  `DeltaTable(...).get_add_actions(flatten=True)`
- Refresh a Direct Lake model before a `VACUUM` that could delete the
  version it reads: `pbi-items`' `references/tmdl/tmdl.md` *Direct Lake
  Configuration*
- V-Order is on by default in a workspace created before April 2025 and
  off in a newer one (§ Spark or a Python notebook, above; Learn's
  [Lakehouse and Delta Lake tables](https://learn.microsoft.com/fabric/data-engineering/lakehouse-and-delta-tables),
  read 2026-12-10), so read `spark.sql.parquet.vorder.default` in the
  session
- Avoid high-cardinality partition columns; aim for partitions ≥ 1 GB
- SQL Endpoint metadata sync lag is normally < 1 minute but increases with: many lakehouses per workspace, small-file fragmentation, large ETL volume, or SQLEP idle > 15 min (this describes the legacy background sync)

### Delta MERGE

**Guard `WHEN MATCHED` with a NULL-safe compare of the non-key
columns** where the source can replay rows the target holds, as a
lookback window or an inclusive boundary row does. Unguarded, each
replayed row updates to its own values, counts in `num_updated_rows`,
which a gate such as a model refresh reads as a change, and has its
file rewritten.

```sql
MERGE INTO target AS t USING source AS s ON t.id = s.id
WHEN MATCHED AND NOT (
      t.amount <=> s.amount
  AND t.modified_at <=> s.modified_at
) THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
```

On Fabric the guard also leaves unchanged rows' files alone, even beside
`WHEN NOT MATCHED`, and a run that changes nothing commits no version:
check `numTargetFilesRemoved` and `numTargetRowsCopied` in
`DESCRIBE HISTORY` (observed 2026-12-07, Fabric Spark
3.5.5.5.4.20261106.1, one row per file: guarded, 2 files removed and 0
rows copied; unguarded, 5 removed). Learn's
[low shuffle merge](https://learn.microsoft.com/fabric/data-engineering/low-shuffle-merge)
page, on by default in every runtime, does not say so (read
2026-12-07). Open-source Delta's classic executor prunes touched files
by clause conditions only in a MERGE with no `NOT MATCHED` clause
(`ClassicMergeExecutor.findTouchedFiles`, v3.2.0), so off Fabric
filter unchanged rows out of the source instead.

**Cap a `MAX()` watermark at the present.** One row stamped in the
future moves it past changes the load never read, and every run still
succeeds: two source rows stamped 5 h ahead cost one silver table 366
keys in a day, 41 never inserted and 325 stale (observed 2026-12-21, one client estate).
Cap the new watermark at the current time in the column's own zone, and
correct or quarantine a row stamped ahead of it before it lands, since
whatever keeps the newest stamp per key, a dedupe or a KQL `arg_max`
view, holds the false version over later real ones. The tell is a
watermark later than now, or one that stays put over many successful runs
while the rows read fall to 0 or 1. To repair, first correct
or quarantine the row at its source, or the next load brings it back.
Then rewind every layer's watermark, the downstream ones too, and delete
or re-stamp the false row. Where the store only appends, append a
corrected version stamped just after the false one, but only once that
time has passed: sooner, it is one more row stamped ahead, hiding every
real change until then.
Learn's
[incremental copy tutorial](https://learn.microsoft.com/fabric/data-factory/tutorial-incremental-copy-data-warehouse-lakehouse)
takes `MAX(LastModifytime)` with no cap (read 2026-12-22).

**Make a `MERGE` source give one answer however often it is read.**
SCD2's usual source, the changed rows unioned with themselves under a NULL
key, reads them twice: once to close the old version, once to open the
new. Where those rows come from `ROW_NUMBER() OVER (PARTITION BY <key>
ORDER BY <change time> DESC) = 1` and two of a key's rows share a change
time, each read can pick a different one. One run left a key with two open
versions and committed, and every later run failed
`[DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE]`, 41 in a day
(observed 2026-12-23, one client estate).
The opposite split would fail nothing: a version closed, none opened, and
the key gone from every reader of current rows (reasoned, not seen).
`.cache()` does not prevent it: with ties made random over 3,000 keys, 730
ended with two open versions cached, 717 uncached and 0 after
`.localCheckpoint(eager=True)` (observed 2026-12-23, same estate's sandbox).
So do both:

- End the `ORDER BY` in a column that cannot tie, such as a hash of the
  row. A file's modification time can: `rti-items`'
  `references/eventhouse/references/onelake-availability.md`.
- Checkpoint the changed rows before the union,
  `changed = changed.localCheckpoint(eager=True)`, and build both
  branches from what it returns, or write them to a table first and read
  that. A checkpoint of the unioned source comes too late: each branch
  has picked its row by then.

Delta's own guard comes too late as well. In its default `auto` mode it
materializes a source whose plan holds a window, but as one result, the
union's two branches worked out inside it (inferred from
`MergeIntoMaterializeSource.scala` and `DeltaSparkPlanUtils.scala`,
delta-io/delta v3.2.0 to v4.1.0, read 2026-12-24; Fabric runs its own
build). To repair a failing table, end the open version loaded first
where the other starts: a drop and reload loses the history (proposed,
not run).

**A named `INSERT` list takes schema evolution on Runtime 2.0, not
1.3.** With `spark.databricks.delta.schema.autoMerge.enabled` on, a
MERGE whose `WHEN NOT MATCHED THEN INSERT (<cols>) VALUES (<exprs>)`
names a column the target lacks added it on 2.0 and failed on 1.3 with
``[DELTA_MISSING_SET_COLUMN] SET column `<col>` not found given columns: [...]``,
the name lowercased: one table, statement and data on both runtimes
(observed 2026-12-11, a client workspace pair, Delta 3.2.1.20261021.2 on 1.3 and 4.2.0.20260929.1 on 2.0).
Learn's
[schema evolution](https://learn.microsoft.com/fabric/data-engineering/delta-lake-schema-evolution)
page shows only `INSERT *` and `UPDATE SET *` (read 2026-12-11), and
which Delta release began to cover a named list is unread. So read the
runtime first: the workspace default is `environment.runtimeVersion` in
`GET /v1/workspaces/{id}/spark/settings`, an attached environment's is
its `Setting/Sparkcompute.yml` `runtime_version`, and each commit's
`commitInfo.engineInfo` names its engine. A workspace made before 2.0
became the default keeps 1.3, and no item definition holds that
default, so a step rehearsed in one stage can fail in the next. On 1.3,
`ALTER TABLE ... ADD COLUMNS` first, or use `INSERT *` and
`UPDATE SET *`; moving the workspace to 2.0 is a `PATCH` to the same
path with `{"environment":{"runtimeVersion":"2.0"}}`, live from the next
Spark session
([runtimes](https://learn.microsoft.com/fabric/data-engineering/runtime),
read 2026-12-11), and a migration its guide plans.

### New SQL analytics endpoint metadata sync (GA, November 2026)

Faster sync that keeps data queryable within seconds of landing.
**Generally available, and the default for a new endpoint**: provisioning
one sets the workspace to **New metadata sync**. An existing endpoint
keeps the sync it was created with: new if the workspace had New
metadata sync on then, else the legacy sync above until upgraded (Learn's
[metadata sync](https://learn.microsoft.com/fabric/data-engineering/sql-analytics-endpoint-metadata-sync#new-metadata-sync)
page, read 2026-11-21).

- **Enable**: Workspace settings → Data Warehouse → New metadata sync.
  It applies to new endpoints in the workspace and upgrades no existing
  one.
- **Upgrade an existing endpoint** by three REST calls, which Learn
  marks preview though the sync itself is GA:
  1. Check the version: `metadataSyncMigrationStatus` returns `V1`
     (legacy) or `V2` (new); the item details' **Metadata sync** reads
     **Legacy** for V1.
  1. Run `preflightMetadataSyncUpgrade`, which assesses each table and
     changes none. It blocks a table with multi-part checkpoints, more
     than 1,000 commits since its last checkpoint, or `id` column
     mapping.
  1. Run `upgradeMetadataSync`, a maintenance activity, since it changes
     tables. One table upgraded makes the endpoint V2; a table that
     fails stays on V1 and doesn't sync automatically, and a resend
     retries only those. Scheduled `refreshMetadata` calls
     are no longer needed for V2 tables.

  Methods, paths and responses:
  [sql-endpoint-api.md](../warehouse/references/sql-endpoint-api.md).
- **Architecture**: external-tables-based Delta-log parsing with decoupled schema-vs-data change detection (schema changes and data changes refresh separately), plus a periodic background refresh and on-demand refresh when a read query hits stale data.
- **New DMV** `sys.dm_db_external_tables_log_status` — `last_update_time_utc`, `latest_log_version`, `latest_checkpoint_version`, `is_blocked` (`1` = last update blocked, `0` = succeeded).
- **Targeted manual refresh** (new-sync endpoints only, for data-only changes):

  ```sql
  EXEC sys.sp_dw_refresh_ext_table 'dbo.<table>';
  ```

  For schema changes (add/drop tables or columns, type changes) use the full-item Refresh SQL endpoint metadata REST API instead.
- **`varchar(max)` columns come through only on new metadata sync**:
  Learn's
  [lakehouse SQL endpoint](https://learn.microsoft.com/fabric/data-engineering/lakehouse-sql-analytics-endpoint#limitations)
  page supports the type only on endpoints enabled with it, and keeps the
  8 KB truncation on a lakehouse endpoint not using it, shortcuts to a
  mirrored item included. Learn's
  [data types](https://learn.microsoft.com/fabric/data-warehouse/data-types#autogenerated-data-types-in-the-sql-analytics-endpoint)
  page still maps a Lakehouse `STRING`, or `VARCHAR(n)` of 2000 or more,
  to `varchar(8000)`, naming `varchar(max)` only for mirrored items, so
  the two pages disagree (both read 2026-12-05).
- **Limitations**: no support for multi-part checkpoint (a deprecated
  Delta feature — tables containing them fail to update).

## Notebook REST API / UI Upload

The cell shape (`source` as an array of strings, or the upload fails with
`400 exceptionCulprit:1`), `outputs` and `execution_count`, and the default
lakehouse binding in `metadata.dependencies.lakehouse`:
[notebook-api.md](references/notebook-api.md) § Cells for the REST
definition APIs.

### Definition API gotchas

`getDefinition` as a POST with a `'{}'` body, the `{Location}/result` fetch
and `updateMetadata`: `rest-api` § Definition APIs.

## Notebook execution via REST

The run call, its `defaultLakehouse` and pool configuration, job states
and the retry rule: [notebook-api.md](references/notebook-api.md) §
Running a notebook.

### In-notebook auto-restart (`%%configure retriableOptions`)

For pipeline-driven notebook runs, the notebook itself can opt into automatic restart after system failures using `%%configure` (April 2026):

```python
%%configure
{
  "retriableOptions": {
    "enabled": true,
    "maxAttempt": 3
  }
}
```

`enabled` is the on/off switch; `maxAttempt` (singular) caps total attempts. Place it as the first cell, same as any other `%%configure`. This complements — does **not** replace — the pipeline activity-level retry; configure one layer or the other to avoid stacking retries that multiply CU consumption.

Distinct from the "never retry POST" rule in [notebook-api.md](references/notebook-api.md): that rule applies to **external orchestrators** submitting jobs via REST; `retriableOptions` is evaluated **inside** Fabric's notebook runtime. New feature — verify the schema against current Microsoft Learn before relying on it in production.

## Other Spark item definitions

### SparkJobDefinition

Formats, parts, the JAR limit, and the V2 update that deletes the main
file: [spark-job-definition-api.md](references/spark-job-definition-api.md).

### Environment

Parts, the default format and the live-pool limit:
[environment-api.md](references/environment-api.md).

## Reference

- Microsoft Learn: [What is a lakehouse in Microsoft Fabric?](https://learn.microsoft.com/fabric/data-engineering/lakehouse-overview)
- Microsoft Learn: [Apache Spark compute in Microsoft Fabric](https://learn.microsoft.com/fabric/data-engineering/spark-compute)
- Microsoft Learn: [NotebookUtils (formerly MSSparkUtils) for Fabric](https://learn.microsoft.com/fabric/data-engineering/notebook-utilities)
- Comprehensive MS Learn link bundle (concept / notebooks / lakehouse / performance / SJD / environments / runtime / best practices): [references/REFERENCE.md](references/REFERENCE.md)

## See also

- rest-api skill — notebook definition upload API and LRO pattern
- [error-handling.md](references/error-handling.md) — Tier 1/2 convention for notebook code
- [warehouse's monitoring.md](../warehouse/references/monitoring.md) — Query Insights for SQLEP queries against lakehouse tables
- [spark-monitoring.md](references/spark-monitoring.md) — Livy session listings, Spark History Server mirror, notebook wall-clock attribution
