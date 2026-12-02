# User Data Functions

A User Data Functions item hosts Python functions that pipelines,
notebooks, Activator rules, Power BI report buttons, Warehouse T-SQL
and REST clients call. It stores no data: a function reads and writes
other items through connections. Read § 1 for its names before
searching, since each surface calls it something else.

Its definition and REST calls have a file of their own. Read it first
for its job; past both files, the REST spec's folder, then Learn, by
the route the skill's `SKILL.md` § 3 names, which also says which side
wins when a page contradicts a line here:

| The job | Read first |
| --- | --- |
| The item's parts in Git and by REST, the two forms a connection's IDs take, what `getDefinition` returns, who may call the item's REST operations | [references/user-data-functions-api.md](references/user-data-functions-api.md) |

## 1. What it is, and its names

A serverless host for Python functions, each with a REST endpoint of
its own, invoked from the callers above
([What are Fabric user data functions?](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/user-data-functions-overview), read 2026-12-01).

| Where | The item | One function |
| --- | --- | --- |
| Learn's data engineering pages | user data functions item | function |
| Power BI's button pane, Warehouse T-SQL | **function set** | **data function**, external function |
| REST, `.platform`, `fab` | `UserDataFunction` | |
| Git's status call, a pipeline activity | `FunctionSet`, `functionSetId` | `functionName` |

**"UDF" names four things in a Fabric estate**: this item, a Spark UDF,
a DAX user-defined function and a T-SQL scalar function. Say which
before answering. Functions in a Fabric App are another authoring
surface, `deploy`'s Fabric Apps reference.

## 2. Write a function

The rules below are Learn's
[programming model](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/python-programming-model)
(read 2026-12-01) unless a line says otherwise.

```python
import fabric.functions as fn

udf = fn.UserDataFunctions()

@udf.connection(argName="sqlDB", alias="<connection alias>")
@udf.function()
def set_cost(sqlDB: fn.FabricSqlConnection, itemKey: str,
             unitCost: float) -> str:
    ...
```

- **The import and `udf = fn.UserDataFunctions()` are required**, and
  `@udf.function()` makes a function invocable: it must annotate its
  return type. An undecorated function is a helper.
- **Parameter names are camelCase with no underscore**, each annotated:
  `productName`, never `product_name`. `req`, `context` and
  `reqInvocationId` are reserved, as parameter and as function names.
  A function's own name may carry underscores, as Learn's samples do.
  **Only publishing enforces the parameter rule**: a local load
  accepted `product_name` (observed 2026-10-01, `fabric-user-data-functions` 1.0.142).
- **Types in**: `str`, `datetime` from an ISO 8601 string, `bool`,
  `int`, `float`, `list`, `dict`, and a pandas `DataFrame` or `Series`
  with the SDK at 1.0.0 or later. **Out**: the same, and `None`. A
  Power BI button takes only a function returning `str` (§ 5).
- **A default makes a parameter optional**, and must be
  JSON-serializable: no set, no tuple. For a list or a dictionary,
  default to `None` and assign inside the function.
- **`@udf.context(argName=…)`**, above `@udf.function()` as a
  connection's decorator is, passes a `UserDataFunctionContext`:
  `invocation_id`, and `executing_user` with `Oid`, `TenantId` and
  `PreferredUsername`. Authorize on `Oid` with `TenantId`: Learn calls
  `Oid` immutable and `PreferredUsername` mutable, set by the user.
  Learn shows no function taking both a connection and the context:
  test the pair before building on it.
- **`raise fn.UserThrownError(message, {…})`** returns a handled error
  with its properties to the caller, the route for a failed business
  rule. `async def` works.
- **`@udf.function(max_batch_size=900)`** lets a Warehouse send up to
  900 rows in one invocation
  ([Use user data functions in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/fabric-user-data-functions), preview, read 2026-12-01).
- **Convert SQL rows before returning them.** A function returning
  `cursor.fetchall()` as it stands delivered a Python repr string, not
  a JSON array (observed 2026-10-01). Build a dictionary per row from
  `cursor.description`, as the sample on Learn's
  [definition page](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/user-data-function-definition)
  does (read 2026-12-01).
- **`datetime.now()` is UTC** in a published function (observed
  2026-10-01).

## 3. Connections, and where a function can write

A connection is made in the portal, **Manage connections**, which
generates an **alias**, and the code names only the alias
([Connect to data sources](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/connect-to-data-sources), read 2026-12-01):

| Source | Through its connection | Class |
| --- | --- | --- |
| SQL database | read and write | `fn.FabricSqlConnection` |
| Warehouse | read and write | `fn.FabricSqlConnection` |
| Lakehouse | files read and write; its SQL analytics endpoint read-only | `fn.FabricLakehouseClient`: `connectToFiles()`, `connectToSql()` |
| Mirrored database | read-only | not named on the page |
| Variable library | reads variables, `getVariables()` | `fn.FabricVariablesClient` |
| Cosmos DB in Fabric, Azure Key Vault | no managed connection: `@udf.generic_connection(argName=…, audienceType="CosmosDB"` or `"KeyVault")`, a token as **the item's owner** | `fn.FabricItem` |

- **The alias is the contract.** Renaming or deleting a connection
  fails every function still naming the old alias, at run time. The
  portal derives the alias from the source's name; one
  was the item's name with its underscores removed (observed
  2026-10-01).
- **A connection can reach another workspace**: the catalog lists every
  supported source the user can read.
- **Managing connections needs Write** on the item and Read on the
  source.
- **What a managed connection cannot do**
  ([Service details and limitations](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/user-data-functions-service-limits), read 2026-12-01):
  reach a source that is not Fabric-native; reach an item whose name
  holds curly braces or non-ASCII characters; authenticate as a service
  principal, a managed identity or a workspace identity.
- **Whose identity a managed connection runs as is on no page read.**
  Learn says only that "the connection handles authentication when
  your function runs"; its ownership page has a new owner replace a
  connection that stopped working (§ 4). Until measured, do not rely
  on the
  database's own permissions to tell one caller from another: gate in
  the function (§ 4).

## 4. Who may change it, and who may call it

Learn has no permissions page for the item (searched 2026-12-01); the
rules sit on five pages:

| To | Needs | Page |
| --- | --- | --- |
| Edit and publish the code | to be the item's **owner**, alone | limits page |
| Open Develop mode and Test, manage connections | Write on the item | *Test your User Data Functions*; *Connect to data sources* |
| Run a published function | **Execute**, granted by **Share** as *Execute Functions and View Functions Logs* | [translytical tutorial](https://learn.microsoft.com/power-bi/create-reports/translytical-task-flow-tutorial) |
| Add a schedule | Contributor or higher on the workspace | *Schedule a user data function* |
| Take the item over | read and write on it; no API changes an owner | [Take ownership of Fabric items](https://learn.microsoft.com/fabric/fundamentals/item-ownership-take-over) |

All read 2026-12-01. Three consequences:

- **One owner is the only editor.** A co-developer with Write tests in
  Develop mode and cannot publish. A takeover moves that right. A
  connection the new owner cannot reach may then stop working, with a
  warning, and Learn has the new owner replace that one; the item's
  schedules stay with the old owner's authentication.
- **Execute is the gate on callers, and it is per item**, not per
  function. A report viewer without it gets *Something went wrong*
  from a data function button. To let one team write and every viewer
  read, share Execute with that team's group alone.
- **Inside the function, `executing_user` is the caller**: on Learn,
  the identity that authorized the invocation, and from the portal the
  signed-in user (observed 2026-10-01); a report button's call was not
  run here. A rule finer than Execute, such as which rows a caller may
  change, checks `Oid` and `TenantId` there.

**A client outside Fabric** needs, on its app registration, the
delegated **Power BI Service** permission `UserDataFunction.Execute.All`
or `item.Execute.All`, and the function's **Public access** on: Run
only mode, the function's **Properties**, beside its **Public URL**
([Invoke from a Python application](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/tutorial-invoke-from-python-app), read 2026-12-01).
The definition holds it as `isPublicEndpointEnabled`, `true` on every
function a portal publish wrote
([user-data-functions-api.md](references/user-data-functions-api.md)).

## 5. Call it

| Caller | How | What to know |
| --- | --- | --- |
| REST client | `POST` the function's Public URL, a JSON body keyed by parameter name | below |
| Pipeline | the **Functions** activity, type *Fabric user data functions*, over a *User Data Functions* connection | output is `@activity('<name>').output`; its JSON below |
| Notebook | `notebookutils.udf.getFunctions('<item name or id>', '<workspace id>')`, then `.functionName(…)` | Python, Scala and R; needs Read on the item; an exception reaches the notebook |
| Power BI button | a **data function** button | the function must return `str`; the button holds an explicit workspace, function set and function |
| Warehouse T-SQL (preview) | `CREATE OR ALTER FUNCTION dbo.f [RETURNS <type>] AS EXTERNAL FUNCTION <function set>.<function>` | a proxy, type `XF` in `sys.objects`; rerun it after each publish that changes the signature or `max_batch_size`, or calls fail |
| Activator rule | an action on the rule | `rti-items`' Activator reference, § 6 for parameters and § 11: such an Activator cannot be committed or deployed |
| Schedule | the item's **Settings > Schedule** | a published function, its name in the required `FunctionName` parameter; the *Controller* is a variable library variable |

Pages: [pipeline activity](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/create-functions-activity-data-pipelines),
[NotebookUtils](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-user-data-function),
[translytical task flows](https://learn.microsoft.com/power-bi/create-reports/translytical-task-flow-overview),
[Warehouse](https://learn.microsoft.com/fabric/data-warehouse/fabric-user-data-functions),
[schedule](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/schedule-functions)
(all read 2026-12-01). The Warehouse's T-SQL side is
[t-sql-surface.md](../warehouse/references/t-sql-surface.md)'s.

**By REST.** Learn shows no URL form, only the Public URL to copy. One
read
`https://api.fabric.microsoft.com/v1/workspaces/{ws}/userDataFunctions/{item}/functions/{name}/invoke`
and took a token for `https://api.fabric.microsoft.com` (observed
2026-10-01); Learn's sample asks for
`https://analysis.windows.net/powerbi/api/user_impersonation`. The
response is `functionName`, `invocationId`, `status`, `output` and
`errors[]`, each error a `name`, a `message` and optional `properties`;
`status` is `Succeeded`, `BadRequest`, `Failed`, `Timeout` or
`ResponseTooLarge` (the Python application page, read 2026-12-01):

| HTTP | Means |
| --- | --- |
| 400 | a missing or wrong parameter value, type or name, **or Public access off** |
| 403 | the response was too large |
| 408 | ran past the time limit |
| 409 | an unhandled exception, or the user's credentials |
| 422 | a `UserThrownError` |

A `UserThrownError` read `"status": "BadRequest"`, with an `errorCode`
of `UserThrown` and its properties under `properties` (observed
2026-10-01).

**A pipeline's activity JSON is on no page.** A portal-written one had
`"type": "AzureFunctionActivity"`, with `functionName`,
`functionSetId` (the item's `logicalId`, in Git), an all-zero
`workspaceId`, a connection GUID and a flat `parameters` map, and its
run output added `monitoringUrl` and `executionDuration` (observed
2026-10-01). The REST definition's activity enum lists `AzureFunction`
and not that string
([data-pipeline's REFERENCE.md](../data-pipeline/references/REFERENCE.md));
which one a portal-written Azure Functions activity carries is
unmeasured.

## 6. Develop, publish, limits

- **Develop mode** edits and tests code, published or not, and needs
  Write; **Run only mode** shows and runs what was last published, the
  view a user with Execute gets
  ([Test your User Data Functions](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/test-user-data-functions), read 2026-12-01).
- **Publishing takes minutes, then a two-minute cooldown** holds the
  next publish, from the portal, the VS Code extension, a Git import or
  a deployment pipeline. A library change needs a publish too.
- **Published code runs Python 3.11; Develop mode's Test runs 3.12**,
  and Test is absent in Brazil South, Israel Central and Mexico
  Central.
- **Limits**: 4 MB of request parameters; 240 seconds, or 100 through
  the public endpoint; a 30 MB response; a private `.whl` of 28.6 MB,
  platform-independent; logs kept 30 days. The network must allow
  `multipart/form-data` to Fabric, or publishing and a library upload
  fail as a CORS error. All on the limits page (read 2026-12-01), bar
  the wheel's form, on
  [Manage libraries](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/how-to-manage-libraries),
  which gives the size as under 30 MB (read 2026-12-01).
- **Logs** show up to 50 entries a function, arrive minutes late, may
  be sampled, and stop at 250 MB a day
  ([View logs](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/view-function-logs), read 2026-12-01).
- **Cost** is reported to the Capacity Metrics app for creating,
  publishing, running and storing functions (the limits page).

## 7. Deploy it

**What a reference to or from the item does when the item moves a
stage**:

| Link | Held as | After a deploy |
| --- | --- | --- |
| Function to a Fabric source | in Git, the source's `logicalId` and an all-zero workspace | unmeasured: Learn says connections "are added" to the new item, fabric-cicd's page that they "always point to the original items unless parameterized" |
| Code to its connection | the alias string | holds while the alias does |
| Power BI button to a function | an explicit workspace, function set and function | **stays on the source stage's function**: re-point it in the target report (the translytical overview) |
| Warehouse proxy to a function | the function set's and function's names, in the live Warehouse | **not carried by Git**, which carried a plain function beside it (observed 2026-10-01): a post-deploy script recreates it |
| Notebook to a function | a name or an ID, with an optional workspace ID | by name, the same workspace's item |
| Pipeline activity to a function | `functionSetId`, an all-zero workspace, a connection GUID | form observed (§ 5); the rebind unmeasured |

Each route:

- **Git**: a supported item, and **an update from Git publishes** the
  code with no portal step (observed 2026-10-01), so the cooldown
  counts and a merge is a release. The folder's files are
  [user-data-functions-api.md](references/user-data-functions-api.md)'s:
  Learn's Git page names them wrongly.
- **Deployment pipelines**: supported; "All connections and libraries
  are added to new user data functions items created in other
  environments"
  ([source control and deployment](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/git-and-deployment-pipelines), read 2026-12-01).
  The autobinding section of the deployment process page never names
  the item (read 2026-12-01). The route itself is `deploy`'s.
- **fabric-cicd**: a supported type since v0.1.31 (its
  [changelog](https://microsoft.github.io/fabric-cicd/latest/changelog/)),
  and a publish can take a few minutes
  ([item types](https://microsoft.github.io/fabric-cicd/latest/reference/item_types/), read 2026-12-01).
  Its page names `definitions.json` and `functions.json`; a portal
  commit holds neither. What its ID rewrite does to a connection is
  `deploy`'s `references/fabric-cicd.md`.
- **The deploying identity.** The item's typed REST operations list
  User as their only supported identity
  ([user-data-functions-api.md](references/user-data-functions-api.md)),
  and Learn's item management overview has no row for the type (read
  2026-12-01). Before planning a service principal's publish of this
  item, run one against a scratch workspace.
- **No route carries a share.** A deployment pipeline copies no item
  permissions
  ([The deployment pipelines process](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/understand-the-deployment-process), read 2026-12-01),
  so Execute is shared again on each stage.

## 8. Write-back from a report

The usual case: people enter values in a report, against rows a load
owns, and a model shows both. Learn calls the Power BI form a
translytical task flow; the function side is the same from any caller.

1. **Pick the store by the connection table** (§ 3). A SQL database
   or a Warehouse takes a T-SQL write; a lakehouse takes files only,
   its SQL endpoint being read-only. Learn recommends a SQL database
   "for most write-back scenarios" (the translytical overview), and
   the two engines differ as `SKILL.md` § 2 says.
2. **Keep entered rows in a table of their own**, keyed by the
   loaded rows' business key. A table the load truncates or
   overwrites loses every entry at the next run; a separate table is
   never in the load's path, and the model or a view joins the two.
3. **Write one row per key**: update, then insert when nothing
   matched, or `MERGE` where the engine has it. Pass values as query
   parameters, never built into the SQL string: they come from a
   report user. Stamp each row with the caller's `Oid` and a UTC time
   (§ 2).
4. **Refuse bad input with `UserThrownError`**, whose message goes
   back to the caller, and return a `str`, which a button requires.
5. **Gate the writers** (§ 4): Execute to the entering team's group
   alone, and an `Oid` check for any rule within the team.
6. **Plan the read side.** Learn says updated values "appear
   immediately" for Direct Lake and DirectQuery reports, and after the
   task flow's own refresh for import
   ([What are Fabric user data functions?](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/user-data-functions-overview), read 2026-12-01).
   A Direct Lake model reads a SQL
   database through its OneLake replica
   ([sql-database.md](../sql-database/sql-database.md) § Fabric-Specific
   Context), whose lag that sentence does not address: measure it
   before promising immediacy. The model is `pbi-items`'.
7. **Per stage, redo what no deploy carries** (§ 7): the function's
   connection where it did not rebind, the button's function, each
   Warehouse proxy, and the Execute share.

## 9. Not settled by a page

- The identity a managed connection uses at run time (§ 3).
- Whether a connection rebinds to the target stage's source, by Git,
  a deployment pipeline or fabric-cicd, and the Git form of a
  connection to another workspace (§ 7).
- Whether a service principal can publish the item by any route
  (§ 7).
- What a Warehouse's, a lakehouse's or a variable library's
  connection writes in `definition.json`, whether an unused connection
  is serialized, and whether a private wheel reaches Git.
- What turning Public access off stops beyond the Public URL, and its
  default on an item made by REST or Git.
- A schedule's serialization, the *Controller*'s on and off values,
  and how the Warehouse batch preview is switched on.

Not read at all: the VS Code extension's local debugging, Business
events as a source, and the GraphQL custom authorizer.
