# Data path: ingestion, store, layers, serving, release

Questions 6 to 10 of the skill's list. Learn's pages, read on 2026-12-23.
Derived lines are marked.

## 1. How each source gets in

**First: can any connector reach the source at all?** Check the
[connector list](https://learn.microsoft.com/fabric/data-factory/connector-overview)
and the
[eventstream sources](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources)
for the source, its sign-in and its paging. An API with a login of its own
or unusual paging often has none, and the rest of the comparison is then
moot: go to the last two rows.

Then the first row that fits, one source at a time:

| Route | Fits | Watch |
| --- | --- | --- |
| Shortcut | The data already sits in a lake or another Fabric item, in a format Fabric reads | Nothing is copied, so the source's uptime and region are yours |
| Mirroring | A supported database, wanted whole and near real time | The copy is read-only and cannot be shaped on the way in |
| Copy job | Batch, incremental or change capture from a supported source | The default for raw landing |
| Pipeline with copy activity | Many sources driven by a table of parameters, or steps before and after | The watermark is yours to keep |
| Eventstream | Events pushed as they happen, routed to more than one place | Its own list of sources and destinations |
| Notebook, to a lakehouse | No connector, or parsing a connector cannot do | Retries, paging, secrets and state are your code |
| Notebook or app, streaming into an eventhouse | No connector, and read within seconds | As above |

Pages: [data movement](https://learn.microsoft.com/fabric/data-factory/decision-guide-data-movement),
[pipeline, dataflow and Spark](https://learn.microsoft.com/fabric/fundamentals/decision-guide-pipeline-dataflow-spark),
[integration](https://learn.microsoft.com/fabric/data-factory/decision-guide-data-integration).

- **Freshness is what the reader needs, not what the source can do.** A
  feed read once a day is a batch, however fast it arrives (derived).
- **Streaming into an eventhouse** is for a latency under a few seconds, or
  many small tables. For a table taking over 4 GB an hour, Learn says to
  consider queued ingestion
  ([policy](https://learn.microsoft.com/kusto/management/streaming-ingestion-policy)).
- Dataflow Gen2 fits where the person who maintains it knows Power Query
  and writes no code.
- **Land the data as it came**, before any rule is applied, so a wrong rule
  is a rerun and not a second extraction (derived). It earns least where
  the source can be read again whole at any time.

## 2. Which store

**Choose per use, not per estate.** Two stores are normal: events in an
eventhouse, history in a lakehouse. Ask in this order:

1. Written by an application, row by row? **SQL database**, or Cosmos DB
   for documents.
2. Events or telemetry, queried within seconds or searched as text?
   **Eventhouse**.
3. Built in T-SQL, or in need of a transaction across tables?
   **Warehouse**.
4. Anything else, and when unsure: **lakehouse**.

What separates them, from Learn's
[comparison](https://learn.microsoft.com/azure/architecture/data-guide/technology-choices/fabric-analytical-data-stores)
and [store guide](https://learn.microsoft.com/fabric/fundamentals/decision-guide-data-store):

| | SQL database | Warehouse | Lakehouse | Eventhouse |
| --- | --- | --- | --- | --- |
| Written with | T-SQL | T-SQL | Spark, Python | KQL |
| Read with | T-SQL | T-SQL | Spark, T-SQL, KQL | KQL, some T-SQL |
| Tens of terabytes and up | No | Yes | Yes | Yes |
| Unstructured data | No | No | Yes | Yes |
| Updates and deletes | Efficient | Moderate | Moderate | Poor |
| Transaction across tables | Yes | Yes | No | Partly |
| Finding a few rows | Fast | Not its strength | Not its strength | Fast |
| Column-level security | Yes | Yes | Yes | No |
| In OneLake as Delta | Yes | Yes | Yes | **Only once turned on** |

- **Create a lakehouse with schemas.** The portal does by default; the REST
  API does not unless the body sends `"enableSchemas": true`. No tool yet
  converts one made without
  ([schemas](https://learn.microsoft.com/fabric/data-engineering/lakehouse-schemas)).
- **Sources that correct their own rows** lean away from an eventhouse for
  anything past the landing (derived from the updates row), unless few rows
  change: a materialized view "works best if the number of records being
  updated (for example, in `arg_max` view) is a small subset of the source
  table"
  ([views](https://learn.microsoft.com/kusto/management/materialized-views/materialized-view-overview)).
- **An eventhouse a Direct Lake model must read** needs OneLake
  availability on. Spark reads it without, through the
  [Kusto connector](https://learn.microsoft.com/fabric/real-time-intelligence/get-data-spark)
  (derived: neither it nor the
  [notebooks page](https://learn.microsoft.com/fabric/real-time-intelligence/notebooks)
  asks for availability).
  While it is on, a table cannot be renamed, change a column's type, take
  row-level security, or have data deleted, truncated or purged
  ([availability](https://learn.microsoft.com/fabric/real-time-intelligence/event-house-onelake-availability)).
- **The team's language outweighs a small technical edge** (derived): the
  store is maintained for years by people who read one of these fluently.

## 3. Bronze, silver and gold

Three questions, separately. They are often answered as one:

1. **Is a layer needed?** Each must do something: bronze keeps what
   arrived, silver cleans and joins, gold is shaped for its readers. A
   source already modelled can go straight to gold.
2. **What separates them?** In rising cost:

   | Separation | Use when |
   | --- | --- |
   | A schema each, one lakehouse | One team builds and nobody reads bronze directly |
   | A lakehouse each, one workspace | Layers differ in how they are secured or maintained |
   | A workspace each | Different people own them, or readers of gold may not see the rest |

   Learn's medallion page recommends the last, and its deployment patterns
   page allows the last two: the skill's § 5 says what decides. A schema
   each is what Learn's materialized lake views
   [tutorial](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/tutorial)
   builds, as an example and not a recommendation.
3. **What builds silver and gold?** Notebooks, materialized lake views,
   warehouse procedures, or an eventhouse's update policies and
   materialized views. Take the engine that can redo a whole table from
   bronze, since a changed rule needs that sooner or later (derived).
   Materialized lake views are Learn's declarative route in a lakehouse,
   and not for updates under a second
   ([when to use](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/overview-materialized-lake-view)).

**One engine for silver and gold** where possible: two means every rule
has two places to live (derived).

## 4. Serving

| Reader | Route |
| --- | --- |
| Reports on lakehouse or warehouse tables | A Direct Lake model |
| Reports on small data, or needing what Direct Lake lacks | An Import model |
| People watching events as they arrive | A Real-Time Dashboard: `rti-items` |
| Analysts writing SQL | The SQL endpoint, or the warehouse |
| Other teams | A shortcut to gold, not a copy: a copy is a second version to keep true (derived) |

Before choosing Direct Lake
([overview](https://learn.microsoft.com/fabric/fundamentals/direct-lake-overview)):

- **The capacity's size sets limits**: up to F32, 300 million rows a table;
  1,500 million at F64. Past one, Direct Lake on OneLake fails to refresh,
  and Direct Lake on SQL falls back to DirectQuery where that is allowed.
- **Where row-level security is enforced decides the kind.** Rules on the
  SQL endpoint are not applied by Direct Lake on OneLake; rules in the
  model work on both.
- **A SQL view cannot be a Direct Lake table** without falling back: build
  gold as tables.

**Define a measure once**, in one shared model, before a second report
copies it (derived). Building and checking the model: `pbi-items`.

## 5. Release

**One question here: is git the truth, or is the workspace?** `deploy` § 1
has the routes and runs them. What the architecture owes that choice:

- A workspace per stage, from [platform.md](platform.md) § 4. Without it
  there is nothing to promote through.
- No ID of one stage written into an item: a variable library, or the
  release tool's parameters.
- **A list of what the release does not carry**: data, connections,
  permissions, capacity settings. Each needs an owner and a written step
  (derived).
- An item type the chosen route cannot deploy is a reason to choose
  another item or another route now, not at the first release (derived).
