# Supported T-SQL surface and OPENROWSET

What works (as opposed to the unsupported lists in `warehouse.md`, which are the
ones that bite), plus the OPENROWSET read/ingest surface. No local engine
checks a line here, as `warehouse.md` says: a SQL Server or Azure SQL
Database container's verdict on a statement is evidence neither way.

## Supported features

- Standard and nested CTEs
- Window functions (ROW_NUMBER, RANK, DENSE_RANK, NTILE, LAG, LEAD, aggregates OVER)
- CROSS APPLY / OUTER APPLY
- PIVOT / UNPIVOT
- FOR JSON (last operator only)
- COALESCE, NULLIF, IIF, CHOOSE
- `ROLLUP`, `CUBE`, `GROUPING SETS` and the `()` grand total in `GROUP BY` — counted among What's New's "Warehouse T-SQL enhancements" (preview, 2026-10-02), but standard T-SQL that SQL Server, Azure SQL and SQL database in Fabric support too, so not Warehouse-only
- **Regular expressions (preview)** in Warehouse and the SQL analytics
  endpoint: the scalar `REGEXP_LIKE`, `REGEXP_REPLACE`, `REGEXP_SUBSTR`,
  `REGEXP_INSTR` and `REGEXP_COUNT`. The table-valued `REGEXP_MATCHES` and
  `REGEXP_SPLIT_TO_TABLE` are **not available**. Collation is not honoured:
  case sensitivity comes from the `i` and `c` flags (`c`, case-sensitive,
  is the default). `REGEXP_LIKE` returns a Boolean, so it cannot be a
  column: wrap it in `CASE WHEN REGEXP_LIKE(...) THEN ... END`. Learn
  [regular expressions](https://learn.microsoft.com/fabric/data-warehouse/regular-expressions)
  (ms.date 2026-10-05, read 2026-11-14)
- **User-defined functions** in Warehouse and the SQL analytics endpoint
  (`CREATE [OR ALTER] FUNCTION`): **scalar UDFs are GA** (Fabric Updates
  Blog, 2026-11-23; CREATE FUNCTION carries no preview label, though
  What's New still lists them preview, 2026-11-30); **inline
  table-valued functions** are **preview**, and **external UDFs**
  (`CREATE FUNCTION <name> AS EXTERNAL FUNCTION <function_set>.<function>`,
  which call a Fabric User Data Function remotely) are **preview** in
  Warehouse only, per Learn
  [Use user data functions](https://learn.microsoft.com/fabric/data-warehouse/fabric-user-data-functions)
  (read 2026-11-30). The engine inlines an
  eligible scalar UDF by Expression Block or Scalar UDF inlining,
  choosing from the definition; `sys.sql_modules.inline_eligibility_mask`
  is `0` neither, `1` Scalar UDF inlining, `2` Expression Block
  inlining, `3` either. A non-inlineable one needs `WITH INLINE = AUTO`
  to be created and is callable standalone only: in a `SELECT ... FROM`
  query on a user table it fails with "Scalar UDF execution is currently
  unavailable in this context." Nesting is up to four levels when a UDF
  body references a table, view or inline TVF, else 32, and a query
  relying on Scalar UDF inlining can fail past 10 UDF calls. Warehouse
  alone, not the SQL analytics endpoint, may call a scalar UDF from
  `INSERT`, `UPDATE` and `DELETE`. Learn
  [CREATE FUNCTION](https://learn.microsoft.com/sql/t-sql/statements/create-function-sql-data-warehouse?view=fabric)
  (read 2026-11-30)
- Cross-database queries via 3-part naming (same workspace AND same region only)
- Session-scoped #temp tables (prefer distributed with `WITH (DISTRIBUTION = ROUND_ROBIN)`)

## Warehouse-only query syntax

Warehouse and SQL analytics endpoint only: Learn says SQL Server, Azure SQL Database, Managed Instance and **SQL database in Fabric** don't support these. Status is split: What's New labels them preview ("Warehouse T-SQL enhancements", "Warehouse analytical functions", 2026-10-02), while the Learn syntax pages carry no preview label (2026-10-06). Gate production use until the two agree.

- **FROM-first queries** — `FROM dbo.Customer SELECT CustomerId, CustomerName;`. The trailing `SELECT` is optional and **omitting it means `SELECT *`**; `SELECT`-first and `FROM`-first can't mix in one query block.
- **`GROUP BY ALL` / `ORDER BY ALL`** without a column list. Not SQL Server's deprecated `GROUP BY ALL <columns>`, which means something else.
- **`QUALIFY`** — filters on window-function results after they are computed (`FROM` → `WHERE` → `GROUP BY` → `HAVING` → window functions → `QUALIFY` → `ORDER BY`), so top-N per group needs no CTE or subquery. The predicate must contain a window function; `UPDATE` and `DELETE` don't accept it.
- **`MEDIAN`, `QUANTILE`** (exact) and **`APPROX_MEDIAN`, `APPROX_QUANTILE`** (approximate, cheaper on large data) — aggregate or window form, `OVER` takes `PARTITION BY` only, numeric input only, no `DISTINCT`, returns `float(53)`.

## OPENROWSET surface

- Formats: **Parquet, CSV, TSV, JSONL**
- Available on Warehouse for read AND ingest (CTAS / `INSERT...SELECT`)
- Explicit schema via `WITH (col type, ...)` clause when needed
- Wildcards and Hive-partitioned paths supported (`year=*/month=*/*.parquet`)
- Complex Parquet types (maps, lists) returned as JSON text — use `JSON_VALUE` / `OPENJSON`
- Slower than materialized tables — ingest for repeated access

## Ingestion options

- **COPY INTO** for external file ingestion — highest throughput. `FILE_TYPE`: `PARQUET` / `CSV` / `JSONL` (JSONL added April 2026). Requires Storage Blob Data Reader on ADLS or SAS in CREDENTIAL. Set `WITH (AUTO_CREATE_TABLE = 'TRUE')` to create the target table on the fly. Files ≥ 4 MB optimal.
  - **Workspace identity** is a third option (GA, August 2026): `WITH (CREDENTIAL = (IDENTITY = 'Workspace Identity'))` impersonates the workspace identity only when reading the source — Azure Blob Storage, ADLS Gen2 or OneLake — while the statement runs as, and is audited to, the executing user. Grant the workspace identity Storage Blob Data Reader on the storage (Blob, ADLS Gen2) or Contributor on the source workspace (OneLake); the user needs at least Viewer on the target warehouse's workspace and `INSERT` on the table, but not `ADMINISTER DATABASE BULK OPERATIONS`.
- **`bcp` is supported as a preview feature** for bulk load/export from the command line; the same BCP API (preview) serves client APIs such as C# `SqlBulkCopy` and Java `SQLServerBulkCopy`. The `BULK LOAD` T-SQL statement is **not** supported. `BULK INSERT` **is**, for compatibility: Warehouse maps it to `COPY INTO` behavior with classic loading options, so it carries SQL Server code over, but write new in-engine ingestion as COPY INTO / OPENROWSET (Learn, 2026-10-06; before then this file called `BULK INSERT` unsupported).

## CTAS Synapse-vs-Fabric rules

These rules differ from dedicated SQL pools (Synapse) — common gotcha when porting:

- `WITH (DISTRIBUTION = ...)` — **not supported** (distribution is engine-managed)
- `CLUSTERED COLUMNSTORE INDEX` hints — **not supported** (indexing is automatic)
- `WITH (CLUSTER BY (col1, col2, ...))` — **supported** (max 4 columns; preview)
- Explicit column definitions — **not allowed** (types inferred from SELECT)
- Variables in CTAS — **not allowed** (wrap in `sp_executesql`)
- Use explicit `CAST()` to control inferred types
