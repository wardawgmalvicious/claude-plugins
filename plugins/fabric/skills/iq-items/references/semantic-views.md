# Fabric semantic views (preview)

A semantic view is a folder of YAML in a lakehouse that defines
datasets, relationships and metrics once, and **publishing it compiles a
read-only Direct Lake on OneLake semantic model** that reports and
agents query. It is a Fabric IQ capability, not an item: it has no item
type and no Git folder, its definition is files in OneLake, and the YAML
stays the source of truth. The model it generates is queried like any
semantic model, which is `pbi-items`' subject, and is never edited:
change the YAML and publish again.

Every claim here is from the Learn pages the table below and § 6 link,
read 2026-12-10, bar § 6's spec line, and nothing was run in a tenant
(§ 10). Past this file, read the page by `microsoft-learn-mcp`, or with
no server, `curl -sL -H 'Accept: text/markdown' <page URL>`
(undocumented, read 2026-11-07), and for the two REST calls the spec's
`lakehouse/` folder.
A live page that contradicts a line here wins: say so, act on the page,
and route the fix by `capture-learning`, bar a dated measured line that
names the page it overrules and the call that measured it, which a page
changed since its date sends back to re-measure. An observed claim is
cited or marked pending a doc check, and stands, marked observed, only
where no page covers it.

| | |
| --- | --- |
| Status | preview, in lakehouses only; a move to GA or to Git support changes § 2 |
| Source | `Context/Semantic Views/<view>/` in the lakehouse: `.yaml` files, yours to edit |
| Generated output | `SystemContext/Semantic Views/<view>/`: TMDL, read-only |
| Generated model | a semantic model named for the view's folder, a child of its lakehouse in the workspace; Direct Lake on OneLake, read-only |
| Format | YAML based on Apache Ossie (incubating), `version: 0.2.0.dev0`, of which Fabric publishes selected constructs |
| REST | List and Publish, both beta, under `/lakehouses/{id}/semanticViews` (§ 6) |
| Learn | [overview](https://learn.microsoft.com/fabric/fundamentals/semantic-views-overview), [YAML reference](https://learn.microsoft.com/fabric/fundamentals/semantic-views-yaml-reference), [create](https://learn.microsoft.com/fabric/fundamentals/semantic-views-create), [publish](https://learn.microsoft.com/fabric/fundamentals/semantic-views-publish), [consume](https://learn.microsoft.com/fabric/fundamentals/semantic-views-consume), [tutorial](https://learn.microsoft.com/fabric/fundamentals/semantic-views-tutorial) |

## 1. A view, or a model authored directly

Learn's overview gives the choice, and semantic views "aren't a new
version or a replacement" of semantic models:

- **A view** when the business logic should sit beside the data, apart
  from the model that runs queries, and be reused across lakehouses.
- **A model authored directly**, `pbi-items`' TMDL, when the solution
  needs what a view lacks in this preview: a source other than a
  lakehouse, a storage mode other than Direct Lake on OneLake, or the
  Power BI model editors and tooling.

Three limits decide it more often than the list above:

- **A workspace connected to Git cannot publish a view** (§ 2), so a
  Git-synced workspace authors its model directly.
- **The YAML carries tables, one-column relationships, DAX measures and
  their descriptions, and nothing else** (§ 4). The YAML reference names
  no construct for a format string, a display folder, a hierarchy, a
  calculation group or a role, and it drops column definitions with a
  warning.
- **Nothing edits the generated model** (§ 8): no XMLA, no Desktop
  remote modeling, no web modeling edit, no REST definition update.

## 2. Where a view cannot publish

Check the workspace before writing any YAML (overview § Publish and
manage views; the publish page repeats it):

- **No publish in a workspace connected to Git, deployment pipelines or
  Power Platform solutions.** Neither the view nor its generated model
  supports CI/CD, Git integration and deployment pipelines included, so
  no deploy carries a view to another workspace: the same definitions
  reach another lakehouse by a shortcut and a publish there (§ 7).
- **No publish in a workspace with workspace-level private links on**,
  since publishing creates a Power BI semantic model, which those
  workspaces do not support. A workspace that holds a generated model
  cannot turn them on either.
- **The same restrictions bind the REST calls.**
- **Creating and publishing need Write on the lakehouse and the
  Contributor role or higher in its workspace.**

## 3. The folders

New and existing lakehouses show **Tables**, **Files**, **Context** and
**SystemContext** in the Explorer pane. For a view, `Context` holds the
source and `SystemContext` the generated output: edit the first, never
the second.

```text
Context/
  Semantic Views/
    sales/                  the view: its folder name is the view's name
      schema/
        schema.yaml
      metrics/
        metrics-revenue.yaml
SystemContext/
  Semantic Views/
    sales/                  generated TMDL, read-only
```

- **The folder under `Context` is named exactly `Semantic Views`.** The
  portal offers no rename or delete for it; OneLake file explorer and
  the OneLake API can do both, and either breaks every view in it.
- **A view is a direct child of `Semantic Views`**, and its folder name
  becomes the view's name and the generated model's name. Each YAML
  file's own `name` is required and unused.
- **Subfolders are not views.** Every `.yaml` file in the view's folder,
  its subfolders and any shortcut inside them merges into one definition
  at publish; file order does not matter. Sibling view folders stay
  independent, each with its own model.
- **Only `.yaml` is read.** A `.yml` file, or any other extension, is
  ignored with no warning and counts toward no limit.
- **Two view folders that differ only by case publish only one**:
  OneLake folder names are case-sensitive and semantic model names are
  not.
- **Split schema from metrics into subfolders to share them apart**,
  since a shortcut shares a whole folder (§ 7). One flat folder, or one
  file, is as valid.
- **The portal makes the structure**: **New semantic view** on the
  ribbon of the **Lakehouse** view, not the **SQL analytics endpoint**
  tab, creates `Context/Semantic Views/<view>/` with a commented starter
  file, `<view>_semantic_view.yaml`, and fails, changing nothing, where
  that view folder exists. Replace or delete the starter once uploaded
  files hold the definition: every `.yaml` in the folder publishes, so
  an unfilled starter can fail the publish.
- **`Context` does not support OneLake security** (overview § Access
  and security).

## 4. The YAML

One definition in one file, from the YAML reference:

```yaml
version: 0.2.0.dev0
name: sales_reference
description: Sales definitions for reports and agents.
datasets:
  - name: sales
    source: dbo.sales
    description: One row per sales transaction line.
  - name: customers
    source: dbo.customers
    description: One row per customer.
relationships:
  - name: sales_to_customers
    from: sales
    to: customers
    from_columns:
      - customer_id
    to_columns:
      - customer_id
metrics:
  - name: Total Net Sales
    description: Sales value after discounts.
    expression:
      dialects:
        - dialect: DAX
          expression: "SUM('sales'[net_amount])"
```

**Every file needs `version` and `name`**, `version` set to
`0.2.0.dev0`: a missing or unsupported version fails the publish. The
rest can be split, so a metrics file needs no `datasets` of its own.
Relationships and metrics are optional, and a view of datasets alone is
valid.

**A construct has one of three outcomes at publish**: it is mapped to
the model, it is left out with a warning that names it while the publish
succeeds, or it fails the publish. A warning never means the omitted
thing works in the model.

| Construct | Published as | Rules |
| --- | --- | --- |
| document `description` | the model's description | in one file only, or the same text in every file that has it; differing text fails |
| dataset `name`, `source`, `description` | a table, named `name`, with its description | `name` unique in the view; `source` a schema-qualified lakehouse table, `dbo.sales`, never a query; columns and their types come from the table |
| relationship `name`, `from`, `to`, `from_columns`, `to_columns` | a relationship | `from` is the many side, `to` the one side, whose column holds unique values; exactly one column each side; no `description` |
| metric `name`, `expression`, `description` | a measure in a table named `Metrics` | needs a `dialect: DAX` entry with a non-empty expression; `name` matches no table name, and two names differing only by case fail |

- **Left out with a warning**: a dataset's `primary_key`, `unique_keys`
  and `fields`, with every column, dimension and data type declared in
  them; a metric's `datatype`; a metric with no DAX dialect, whole, so a
  measure that depends on it cannot evaluate; a dialect entry of
  `ANSI_SQL`, `SNOWFLAKE`, `MDX`, `TABLEAU`, `DATABRICKS`, `MAQL` or
  `BIGQUERY`; `ai_context` and `custom_extensions` wherever they appear,
  Microsoft's own extensions included.
- **`ai_context` configures nothing in the model.** Its instructions,
  synonyms and examples are dropped, and the property has nothing to do
  with the lakehouse's `Context` folder.
- **Fails the publish**: malformed YAML; a key with an empty value,
  which parses as null, so fill it or comment the line out; an empty or
  comment-only file; an empty `dialects` array; a property, value type
  or dialect name the format does not allow; a duplicate name or
  conflicting definition across the merged files; DAX that is invalid
  or references a table, column or measure that does not resolve; a
  limit below exceeded; a view with no eligible `.yaml`.
- **Every relationship is active**, so define one filter path between
  any two tables, with no duplicate, circular or ambiguous path.
- **DAX names the dataset, never its source**: `'sales'[net_amount]` for
  a dataset `sales` whose `source` is `dbo.factsales`, and another
  metric as `[Metric Name]`, with no dependency loop. Quote the
  expression, so YAML does not misread `[` and `'`. The same holds for a
  relationship's `from` and `to`: dataset names, never schema-qualified.
- **An undeclared table resolves in `dbo` only.** Metrics or
  relationships publish without `datasets`, which are then inferred,
  but a table that exists only in another schema fails: declare it with
  its schema-qualified `source`. Two tables of one name in two schemas
  take two datasets with unique names, and a `datasets` array, where
  declared, is never empty.
- **Indent with spaces.**

| Limit, per view | Maximum |
| --- | --- |
| `.yaml` files, subfolders and shortcut content included | 20 |
| Their combined size | 16 MB |
| Generated TMDL | 30 MB |

## 5. Publish

**Saving a file publishes nothing**: it writes the file, validates
nothing and leaves the model as it was.

In the portal, expand `Context` > `Semantic Views`, right-click the
view folder, choose **Publish** and confirm. The command is on view
folders directly under `Semantic Views` alone, and publishes saved
changes only. By REST it is § 6's Publish call.

Publishing merges the view's YAML, validates it against the lakehouse,
writes the TMDL to `SystemContext/Semantic Views/<view>/`, and creates
or updates the model. The first publish can take a while. Publish again
after a change to the YAML or to a referenced table's schema: **there is
no test model**, so connected reports and agents get the update.

- **Errors**: correct the source YAML in `Context`, save and publish
  again. Nothing is fixed or rewritten for you.
- **Warnings**: the publish succeeded and skipped something. Check that
  no measure depends on it.
- **A failed compilation leaves the old output and model unchanged.**
  Where compilation succeeds and the model update fails,
  `SystemContext` can hold newer output than the model: fix the cause
  and run the whole publish again.
- **A name conflict fails it**: the workspace already holds an item of
  the model's name that is not this view's generated model.
- **No lock.** Publish reads the files as they are when it runs: do not
  edit during one, and of two publishes of one view at once, the last
  write wins.
- **An object-level security warning means exposed metadata.** Where a
  view includes tables or columns OLS restricts, the generated TMDL
  names them, and anyone who can read `SystemContext` sees that
  metadata, though the model still enforces OLS on the data.

**Publishing validates the definition, never the business logic.**
Under `SystemContext` > `Semantic Views`, right-click the view folder
for **Open in model view** or **Validate in DQV**, both there once a
model exists, and compare key metrics with values known to be right
before sharing the model.

## 6. REST and the OneLake API

A view has two REST calls of its own, both on the lakehouse; its files
are OneLake's.

| The job | Call |
| --- | --- |
| List a lakehouse's views | `GET /v1/workspaces/{ws}/lakehouses/{id}/semanticViews?beta=true` ([Learn](https://learn.microsoft.com/rest/api/fabric/lakehouse/semantic-views/list%28beta%29)) |
| Publish one | `POST /v1/workspaces/{ws}/lakehouses/{id}/semanticViews/{semanticViewName}/publish?beta=true` ([Learn](https://learn.microsoft.com/rest/api/fabric/lakehouse/semantic-views/publish%28beta%29)) |
| Read, create or edit the YAML | the [OneLake API](https://learn.microsoft.com/fabric/onelake/onelake-access-api), on the files under `Context/Semantic Views/<view>/` |
| Find or make the shortcuts that share definitions | the Core [OneLake Shortcuts](https://learn.microsoft.com/rest/api/fabric/core/onelake-shortcuts) calls: List shortcuts, Get shortcut, Create shortcut |

- **Both calls are beta**: `beta=true` is required, and Learn calls them
  "for evaluation and development purposes only" and "not recommended
  for production use".
- **List** needs read on the lakehouse and one of
  `Lakehouse.Read.All`, `Lakehouse.ReadWrite.All`, `Item.Read.All` or
  `Item.ReadWrite.All`. It pages by `maxResults`, 1 to 100, and
  `continuationToken`, and each entry is a `name` alone, the one
  Publish takes.
- **Publish** needs read and write on the lakehouse and
  `Lakehouse.ReadWrite.All` or `Item.ReadWrite.All`. Its `200` body is
  `semanticModel`, an item reference with `itemId` and `workspaceId`,
  and `warnings`, each with `code`, `message`, `sourcePath`, `line` and
  `column`. Republishing updates the same model.
- **Publish answers `200`, synchronously, "in this release", and a
  client must handle `202` too**, with `Location`, `x-ms-operation-id`
  and `Retry-After`: the polling is `rest-api`'s § Long-Running
  Operations.
- **Publish's own error codes** are `SemanticViewNotFoundOrEmpty`,
  `UnsupportedSemanticViewContent` and `SemanticModelNameConflict`,
  beside `ItemNotFound` and `InvalidItemType`, which List shares.
- **Both pages list a user, a service principal and a managed identity
  as supported, while the overview says publishing "by using a
  third-party token isn't supported"** and defines the term nowhere in
  these pages. Read a refused publish from an automation identity
  against that line first.
- **The spec has both**, `SemanticViews_List_(beta)` and
  `SemanticViews_Publish_(beta)` in
  [`lakehouse/swagger.json`](https://github.com/microsoft/fabric-rest-api-specs/tree/main/lakehouse)
  at `f9be01f` (2026-12-08), with `examples/ListSemanticViews.json` and
  `examples/PublishSemanticView.json`.
- **No call gets, renames or deletes a view.** A view is its files, and
  the model it generated is a semantic model item.

**The OneLake URL of a view's file is composed here, not quoted.** The
OneLake page gives
`https://onelake.dfs.fabric.microsoft.com/<workspaceGUID>/<itemGUID>/<path>/<fileName>`,
a token in the `Storage` audience, and `PUT …?resource=file` to create a
file; the overview gives the path, `Context/Semantic Views/<view>/`. Put
together, with the space encoded, the two are unmeasured (§ 10).
**That `PUT` makes an empty file, and by default replaces one already
there**: the YAML goes in by `PATCH …?action=append&position=0` with
the bytes as its body, then `PATCH …?action=flush&position=<length>`
with none, so an edit is all three calls, never the `PUT` alone, which
leaves a blank `.yaml` that fails the publish (ADLS Gen2 REST
`Path - Create` and `Path - Update`, read 2026-12-10; on OneLake,
unmeasured).

**Create shortcut may not take a `Context` path.** Its page describes
`path` as "including either 'Files' or 'Tables'" (read 2026-12-10),
while the overview sends reuse to that call. Until one is measured, the
portal's **New shortcut** under `Context/Semantic Views` is the route
Learn shows.

## 7. Reuse by shortcut

**A view resolves every table in its own lakehouse, and references
nothing in another.** Reuse is a OneLake shortcut to a view folder, or
to a subfolder of one, and a publish in the consuming lakehouse, which
gets its own generated model. The shortcut shares definitions, never
data: the consuming lakehouse holds the tables and columns the YAML
names.

- **A whole view**: in the consuming lakehouse, a shortcut under
  `Context/Semantic Views` to the source's view folder, then publish
  that shortcut folder.
- **Part of one**: a view folder of the consumer's own, holding a
  shortcut to the shared `metrics/` or `schema/` subfolder beside local
  YAML. The combined definition carries every relationship the shared
  metrics need.
- **Several combined**: shortcuts to other views' folders inside one
  view folder merge with its local files into one definition and one
  model; the source views' models are not combined. Resolve duplicate
  dataset, relationship and metric names first, which differing
  shortcut folder names do not, keep one top-level `description`, and
  define the relationships between the views' datasets explicitly.
- **No circular shortcuts**, such as sales including finance while
  finance includes sales.
- **Keep both lakehouses alike on schemas.** A schema-qualified `source`
  must resolve to that schema and table in the consumer, and mixing a
  schema-enabled lakehouse with one without can fail the publish.
- **§ 4's limits count shortcut content.**
- **A moved, deleted or unreachable shortcut target fails the publish.**
- **A changed shared definition reaches no consumer until that consumer
  republishes.** Publishing the source view republishes no model in
  another lakehouse.

## 8. The generated model

The model is a Power BI semantic model in the lakehouse's workspace,
shown as a child of the lakehouse, and it is read-only.

**Access is the lakehouse's**, and is managed there:

| Lakehouse permission | On the generated model |
| --- | --- |
| Read | Read and Build |
| Write | Write |

Querying also needs access to the underlying tables: a OneLake security
role, or **ReadAll** where OneLake security is off. With OneLake
security on, its rules apply to queries on the model, object- and
row-level security included.

| Route | On a generated model |
| --- | --- |
| A data agent | added as a source like any semantic model |
| A report | live-connected, from the service or by **Connect** in Desktop's OneLake catalog |
| Local measures, or other data beside it | a separate composite model on it, which changes neither the model nor the view |
| Web modeling | opens for inspection only, and needs model Write: Read or Build is not enough |
| Desktop **Edit**, remote modeling | not supported |
| The XMLA endpoint | blocked, read-only access included |
| A definition edit by web modeling or REST, and version history | not supported |
| An ontology generated from it | not supported |
| Git integration and deployment pipelines | not supported |

So a request to change a measure, a relationship or a description on
one is a YAML edit and a publish, and no XMLA tool opens it.

**No separate meter.** The YAML uses OneLake storage, and queries on
the model use the Direct Lake query meters (overview § Costs).

## 9. Rename, delete and cleanup

**A view folder and its model are not kept in step.** Renaming either
can stop later publishes from updating the original model. Deleting one
leaves the other, and a publish after the model is deleted creates a new
model without restoring the reports and agents that were connected.
Deleting the lakehouse deletes its generated models.

To delete a view (the create page § Delete a semantic view), after
finding the reports and agents on its model:

1. Delete the view's folder under `Context/Semantic Views`, never the
   `Semantic Views` folder.
2. Delete the generated model in the workspace. Deleting the folder
   does not.
3. If another view remains in the same lakehouse, publish it, which
   triggers the cleanup of the deleted view's generated output and
   updates that view's own model too, so review its saved YAML first:
   any unpublished edit in it reaches its model's reports and agents.
   With none left, see the paragraph below.
4. Where step 3 published, check that `SystemContext/Semantic
   Views/<view>/` is gone; where it did not, no view remaining or none
   published, report the folder as left, as the paragraph below says
   it stays.

**Nothing cleans up in the background.** Generated output goes only
when a view in the same lakehouse publishes, so the TMDL of the last
view deleted stays in `SystemContext`, with any restricted metadata it
names (§ 5), until one does.

## 10. Not read, and not measured

- **Nothing here was run in a tenant**: no publish, by portal or REST,
  no List call and no OneLake write under `Context`.
- **The Apache Ossie core specification** was not read. The YAML
  reference says Fabric's supported constructs, file composition and
  expression requirements differ from it, so author from that page.
- **What the generated TMDL holds** is unread; Learn's screenshot shows
  one file, `sales.tmdl`, for a view named `sales`.
- **Whether the semantic model item's `getDefinition` answers** for a
  generated model is unread. The consume page rules out edits by REST,
  not reads.
- **The OneLake URL and the Create shortcut path** are § 6's two open
  points.
