# User Data Functions: definition and REST

A User Data Functions item's definition parts, the two forms its
connections take, and its REST surface. Generic CRUD, `getDefinition`
and `updateDefinition`, long-running operations and pagination are
`rest-api`'s, § Definition APIs and § Long-Running Operations. Writing
functions, connections, invocation and deployment are
[user-data-functions.md](../user-data-functions.md)'s.

| | |
| --- | --- |
| REST `type` | `UserDataFunction`, under `/workspaces/{ws}/userDataFunctions/{id}`; Git's status call types it `FunctionSet` (`rest-api` § Git Integration APIs) |
| Git folder | `<display name>.UserDataFunction/` |
| Learn definition | [User Data Function definition](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/user-data-function-definition) |
| Spec folder | [`userDataFunction/`](https://github.com/microsoft/fabric-rest-api-specs/tree/main/userDataFunction): `swagger.json`, `definitions.json`, `examples/` |
| Spec read | `bc8ae82`, 2026-12-01: 7 operations, all generic |

## Definition

One format. **Learn's two pages name the parts differently, and a
portal commit matches the REST page's names with one part fewer**:

| Part | [Git page](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/git-and-deployment-pipelines) | REST definition page | A portal commit |
| --- | --- | --- | --- |
| The code | `function-app.py` | `function_app.py`, required | `function_app.py` |
| The item's JSON | `definitions.json` | `definition.json`, required | `definition.json` |
| Function metadata | `resources/functions.json`, "DO NOT UPDATE THIS FILE" | `resources\functions.json`, required, "for a simple artifact leave an empty json object" | none |
| Private wheels | not named | `privateLibraries\<libraryname>.whl`, optional, Base64 | not seen: no item here held one |
| System file | `.platform` | `.platform`, optional | `.platform` |

Both pages read 2026-12-01. The portal column is two items' folders in
a client sandbox repo, each `.platform`, `definition.json` and
`function_app.py` and nothing else (measured 2026-12-01, *User data
functions source control and deployment*), by listing a
portal-committed item folder. So write `definition.json` and
`function_app.py`, and expect no `resources/` folder.

**`definition.json`** holds `$schema`
(`…/item/userDataFunction/definition/1.1.0/schema.json`), `runtime`
(`PYTHON`), `connectedDataSources[]`, `functions[]` and `libraries`;
Learn's REST page has the property tables, which are not transcribed
here. What the portal writes into it (observed 2026-09-30, three portal
commits; a published item's shape again 2026-12-01, the two folders
above):

- **A new item is `.platform` and a `definition.json` with every list
  empty**, `libraries.public` among them (observed 2026-09-30). The
  first publish adds `function_app.py` and a
  `fabric-user-data-functions` entry of `"type": "PYPI"`,
  `"version": "1.0"`: Library management shows `~= 1.0`, and the
  operator is not serialized.
- **`functions[]` is one entry per `@udf.function()`**, each `name`,
  an empty `description` and `"isPublicEndpointEnabled": true`, and
  **the service sorts it by name**: an entry added by hand out of
  order comes back reordered, one round-trip commit.
- **A connection is one `connectedDataSources[]` entry**: `alias`,
  `artifactId`, `artifactType` and `workspaceId`. § Git is not the live
  definition has its two forms.
- **`artifactType` was `SqlDbNative` for a SQL database** (observed);
  Learn's example shows `Lakehouse` and `Warehouse`, and types the
  property a string. Its `ArtifactType` enum, nine values with
  `DataWarehouse`, `LakeWarehouse` and `Variables` among them, belongs
  to `functions.json`'s bindings. What a Warehouse's, a Lakehouse's or
  a variable library's connection writes in `definition.json` is
  unmeasured.

**Learn's REST example is not valid JSON**: no comma follows the first
`functions[]` object (read 2026-12-01), so copy the shape, not the
text.

**Each part's bytes**, its line endings and how it ends, are
[git-serialization.md](../../git-serialization.md)'s, § 1 and § 4: the
two parts differ, and a local edit that normalizes either comes back
as a whitespace diff.

## Git is not the live definition

- **The connection's IDs differ by route.** Git holds the connected
  item's `logicalId` as `artifactId` beside an all-zero `workspaceId`,
  the zero form Learn's example shows too; `getDefinition` returned
  the item's object ID and the real workspace ID (observed
  2026-10-01). **A create by
  REST in Git's form failed whole**, `ConnectionSourceNotFound`, and
  succeeded once both were rewritten to the real IDs, the new item
  answering at once with no portal step (observed 2026-10-01, one
  same-workspace SQL database connection; not re-run). `fab export`
  writes REST's form and `fab bulk-export` Git's: `rest-api`'s
  `references/cli.md`.
- **`functions.json` may not be needed by REST.** `getDefinition`
  returned three parts, and a create without it built a working item
  (observed 2026-10-01, pending a doc check): Learn's REST page marks
  it required, so send `{}` for it on a REST create until a dated
  create without it, naming that page, is recorded under § Measured
  deltas. A portal commit holds none (§ Definition).
- **A REST-made item serializes as a portal-made one**: committed
  back, its files were byte-identical (observed 2026-10-01).
- **An update from Git publishes.** A function added in Git ran at
  once in Run only mode, with no portal step (observed 2026-10-01), so
  a merge to a synced branch is a release.

## REST beyond the generic set

None in the spec at the SHA above. Three things the generic seven
carry that the spec states:

- **No service principal and no managed identity**: every one of the
  seven lists User as its only supported identity. A deploy that
  writes this item by these calls runs as a user.
- **`getDefinition` needs read and write on the item**, so there is no
  read-only route to a definition, and the sensitivity label is no
  part of it.
- **A create needs the Contributor workspace role** and a workspace on
  a supported Fabric capacity; list needs Viewer.

**Running a function is no operation in the spec.** Its URL and
response are [user-data-functions.md](../user-data-functions.md) § 5's.

No Fabric-hosted MCP server is named for this item on Learn's
[Fabric MCP servers list](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/fabric-mcp-servers-list)
(read 2026-12-01), so there is no `-mcp.md`.

## Measured deltas, and where to look next

- **The part names**, above: Learn's *User data functions source
  control and deployment* says `definitions.json`, `function-app.py`
  and `resources/functions.json`, and a portal commit holds
  `definition.json` and `function_app.py` with no `resources/`
  (measured 2026-12-01, that page). Re-measure by listing a
  portal-committed `<name>.UserDataFunction/` folder.

The other lines above marked observed are one session's, in one
sandbox workspace, and stand until a page covers them or a call here
repeats them. When this file runs out, read the spec's `swagger.json`
and `examples/`, then Learn's definition page. Re-read the spec from
the SHA above: its commits are weekly.
