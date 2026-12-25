# fabric-cicd (Python deployment library)

Microsoft's official open-source Python library for **code-first CI/CD into Fabric workspaces**. It abstracts the Fabric REST item-definition APIs: point it at a Git checkout of a Fabric Git-synced workspace folder and it publishes every in-scope item into the target workspace.

**Version / install:** current is v1.6.0, released 2026-12-14 (PyPI, read 2026-12-15). `pip install fabric-cicd` (or `uv add fabric-cicd`). Python 3.11–3.15: 1.6.0 dropped 3.9 and 3.10. Docs: [microsoft.github.io/fabric-cicd](https://microsoft.github.io/fabric-cicd/latest/) · repo: [github.com/microsoft/fabric-cicd](https://github.com/microsoft/fabric-cicd).

**v1.0 (April 2026) was a breaking release**: `token_credential` became **required** — the `DefaultAzureCredential` fallback and implicit Fabric-notebook auth were removed. Any pre-1.0 sample that omits the credential no longer runs.

## Deployment model

- **Full deployment every run** — no commit-diff inspection. The target workspace converges to the repository state; drift is overwritten. (`get_changed_items(repository_directory, git_compare_ref="HEAD~1")` exists if you want to scope a run yourself.)
- **A failed item ends the run after its type.** Types publish in a fixed order (`SERIAL_ITEM_PUBLISH_ORDER`, 1.6.0 source: VariableLibrary, Warehouse, MirroredDatabase, MirroredAzureDatabricksCatalog, Lakehouse, SQLDatabase, CosmosDBDatabase, Environment, UserDataFunction, Eventhouse, KQLDatabase, SparkJobDefinition, Notebook, SemanticModel, Report, PaginatedReport, CopyJob, DataBuildToolJob, KQLQueryset, Dataflow, DataPipeline, Reflex, Eventstream, KQLDashboard, GraphQLApi, ApacheAirflowJob, MountedDataFactory, Ontology, DataAgent, MLExperiment, Map, GraphModel, GraphQuerySet, AppBackend, OrgApp, OrgAppAudience, DeploymentPlan; 1.6.0 moved KQLDatabase ahead of SemanticModel, fabric-cicd#1202, where 1.4.0 published it after Report); the rest of the failing type finishes, `Failed to publish 1 item(s): [...]` is logged, and `publish_all_items` raises, so earlier types stay published and later ones are never attempted. Treat the target as half-converged: stop the release there (no schema publish, no post-deploy steps), fix, and re-run, since a full publish converges and item IDs held across four publishes (a client trial publish, observed twice 2026-10-16; the per-type error collection read in the 1.4.0 source, the outer loop not). **A type that may fail, such as one new to the stage, can publish in a call of its own, last**: leave it out of `config.yml`'s `item_types_in_scope`, and after the job's other steps call `deploy_with_config` again with `config_override={"core": {"item_types_in_scope": ["<Type>"]}}`, keeping the job failing when that pass fails; its same-workspace references rebind as in a full publish (§ Item-type caveats) (observed 2026-12-11, 1.4.0: a data agent published alone after the rest). This holds only where no item in the first call references an item of that type new to the target: the first call rebinds that reference too, and fails `Cannot replace logical ID` (§ Item-type caveats, 1.4.0 source). Where the type fails because the principal is outside *Users can create Fabric items*, it holds only where the first call also creates nothing (§ Troubleshooting).
- Source layout = what Fabric Git integration writes: `<item-name>.<ItemType>/` folders (plus optional workspace subfolders) and an optional `parameter.yml` / `config.yml` at the repository-directory root. Don't hand-craft item folders — commit them from the portal.
- Only item types with source-control + public-API support are deployable (37 types as of v1.6.0, the six since v1.4.0 being OrgApp and OrgAppAudience in 1.5.0, and DeploymentPlan, MirroredAzureDatabricksCatalog, AppBackend and GraphQuerySet in 1.6.0: changelog, 1.6.0 source). Workspace monitoring's `Monitoring` is not among them (1.6.0 and `main`, read 2026-12-22).
- Deploys into the tenant of the executing identity.

## Quick start

```python
from azure.identity import AzureCliCredential
from fabric_cicd import FabricWorkspace, publish_all_items, unpublish_all_orphan_items

workspace = FabricWorkspace(
    workspace_id="<target-workspace-guid>",     # or workspace_name=
    environment="PROD",                          # must match parameter.yml env keys
    repository_directory="<path-to-workspace-folder>",
    item_type_in_scope=["Notebook", "DataPipeline", "Environment"],  # omit → all types
    token_credential=AzureCliCredential(),       # REQUIRED since v1.0
)

publish_all_items(workspace)
unpublish_all_orphan_items(workspace)            # delete workspace items not in repo
```

## Core API

```python
FabricWorkspace(*, repository_directory, token_credential,
                item_type_in_scope=None, environment="N/A",
                workspace_id=None, workspace_name=None)
# workspace_id takes precedence over workspace_name; one is required.

publish_all_items(ws, item_name_exclude_regex=None,
                  folder_path_exclude_regex=None, folder_path_to_include=None,
                  items_to_include=None,          # ["Name.ItemType", ...]
                  shortcut_exclude_regex=None,
                  deployment_plan=None)           # a plan's display name; bulk publish only (1.6.0)

unpublish_all_orphan_items(ws, item_name_exclude_regex="^$",  # default excludes nothing
                           items_to_include=None)

deploy_with_config(config_file_path, *, token_credential,
                   environment="N/A", config_override=None)   # → DeploymentResult

append_feature_flag(flag) / remove_feature_flag(flag) / get_supported_feature_flags()
change_log_level("DEBUG")
configure_fabric_fqdn(workspace_id)   # private-link workspaces — call BEFORE FabricWorkspace
get_changed_items(repository_directory, git_compare_ref="HEAD~1")
constants.EXTRA_HEADERS = {"x-correlation-id": "..."}   # 1.5.0+: sent on every Fabric API request
```

The selective-publish parameters (`items_to_include`, `folder_path_*`, `shortcut_exclude_regex`) require their **experimental feature flags** (below) or they're ignored.

`constants.EXTRA_HEADERS` adds its headers to every Fabric API request
the library sends; setting a reserved one, such as `Authorization`,
`Content-Type` or `User-Agent`, raises an error, and HTTP trace output
redacts the values (`optional_feature.md` § Custom HTTP Headers and
`constants.py`, 1.6.0). In `config.yml` it takes the per-env mapping
form (§ Config-file deployment).

## Authentication

Pass any `azure.identity` `TokenCredential`:

| Context | Credential |
|---|---|
| Local dev | `AzureCliCredential()` / `AzurePowerShellCredential()` |
| ADO / GitHub SPN | `ClientSecretCredential(client_id=..., client_secret=..., tenant_id=...)` |
| OIDC / federated | `WorkloadIdentityCredential()` |
| Self-hosted agent / Azure VM | `ManagedIdentityCredential()` |
| Fabric notebook | custom wrapper below |

Running **inside a Fabric notebook** (implicit auth was removed):

```python
import time
from azure.core.credentials import TokenCredential, AccessToken

class FabricNotebookCredential(TokenCredential):
    def get_token(self, *scopes, **kwargs):
        return AccessToken(notebookutils.credentials.getToken("pbi"), int(time.time()) + 3600)
```

The identity needs Contributor+ on the target workspace (Admin for `enable_hard_delete`). SPNs additionally need the tenant setting *Service principals can call Fabric public APIs*, as the admin portal titles it (older Learn pages: *can use Fabric APIs*) — same prerequisites as any Fabric REST automation (see `rest-api`'s `references/auth.md`) — and, to create an item the target lacks, *Users can create Fabric items* ([the skill's body](../SKILL.md) § 2 Preflight).

A service principal also needs Read on the Variable Library's
connections (`variable-library` § Gotchas), and becomes the run
identity of every pipeline it publishes (`deploy` § 5 Verify).

## parameter.yml

Environment-specific value substitution applied to file contents at publish time, keyed by the `environment` passed to `FabricWorkspace`. Lives at the repository-directory root.

### find_replace — string / regex replacement

```yaml
find_replace:
  - find_value: "123e4567-e89b-12d3-a456-426614174000"   # dev lakehouse GUID as committed
    replace_value:
      PPE:  "f47ac10b-58cc-4372-a567-0e02b2c3d479"
      PROD: "9b2e5f4c-8d3a-4f1b-9c3e-2d5b6e4a7f8c"
    item_type: "Notebook"                 # optional filters
    item_name: ["Hello World"]            # exact, case-sensitive
    file_path: "**/notebook-content.py"   # abs / relative / glob
```

Optional: `is_regex: "true"` (then `find_value` is a regex; **capture group 1** is what gets replaced — include surrounding context in the pattern), `ignore_case: "true"`.

```yaml
  # Re-point a notebook's default lakehouse to the target workspace's copy
  - find_value: \#\s*META\s+"default_lakehouse":\s*"([0-9a-fA-F-]{36})"
    replace_value:
      _ALL_: "$items.Lakehouse.Example_LH.$id"
    is_regex: "true"
    item_type: "Notebook"
```

### key_value_replace — JSONPath-targeted replacement

```yaml
key_value_replace:
  - find_key: $.properties.activities[?(@.name=="Load_Intake")].typeProperties.source.datasetSettings.externalReferences.connection
    replace_value:
      PPE:  "6c517159-d27a-41d5-b71e-ca1ecff6542b"
      PROD: "0f2ef3d1-1f34-4e0e-9483-6c8dbc077514"
    item_type: "DataPipeline"
```

### spark_pool — Environment-item pool remapping

```yaml
spark_pool:
  - instance_pool_id: "72c68dbc-0775-4d59-909d-a47896f4573b"
    replace_value:
      PPE:  { type: "Capacity", name: "CapacityPool_Medium" }
      PROD: { type: "Capacity", name: "CapacityPool_Large" }
```

### semantic_model_binding — post-deploy connection binding

```yaml
semantic_model_binding:
  default:
    connection_id:
      _ALL_: "<connection-guid>"          # or per-env keys; string or list
  models:
    - semantic_model_name: "Sales Model"
      connection_id:
        PPE:  "<guid>"
        PROD: "<guid>"
```

### Dynamic replacement variables

Usable in `replace_value` (not combinable with `is_regex`):

| Variable | Resolves to |
|---|---|
| `$workspace.$id` / `$workspace.$name` / `$workspace.$name_encoded` | Target workspace id / name / URL-encoded name |
| `$workspace.<name>.$id` | Another workspace's id by name |
| `$items.<Type>.<name>.$id` | Deployed item's id (type/name **case-sensitive**, attribute lowercase) |
| `$items.<Type>.<name>.$sqlendpoint` | Lakehouse / Warehouse / MirroredDatabase / SQLDatabase connection string; SQLDatabase's carries the port, `<server>,1433` |
| `$items.SQLDatabase.<name>.$sqlendpointfqdn` | SQLDatabase server FQDN, no port (1.5.0) |
| `$items.<Type>.<name>.$sqlendpointid` | Lakehouse / MirroredDatabase endpoint id |
| `$items.Eventhouse.<name>.$queryserviceuri` | Eventhouse query URI |

The 1.6.0 source also resolves `$sqlendpoint` and `$sqlendpointid` for
MirroredAzureDatabricksCatalog (`PROPERTY_PATH_ATTR_MAPPING`), which the
parameterization page's table does not list.

### Other mechanics

- `_ALL_` env key = same replacement for every environment.
- `$ENV:var_name` in `replace_value` reads a pipeline/OS environment variable — requires the `enable_environment_variable_replacement` feature flag.
- `extend:` — list of relative paths to split parameter files into templates.
- Validation runs automatically at deploy start (deployment halts on failure); pre-validate with `devtools/debug_parameterization.py`.
- Dynamic variables **work in bulk publish mode**, which orders items into dependency batches; only a current-workspace `$items.*` `replace_value` with no `item_type`, `item_name` or `file_path` filter forces the fallback to standard publish (`optional_feature.md`, 1.6.0; wrong here since 1.4.0, fabric-cicd#1117). A `find_replace` or `key_value_replace` value starting `$items.` makes every deployed-items refresh fetch the SQL endpoint of every Lakehouse, MirroredDatabase, MirroredAzureDatabricksCatalog, Warehouse and SQLDatabase in the target workspace, and every Eventhouse's query URI, skipping one still provisioning with a warning; only a variable naming that empty attribute then fails, `Value does not exist for attribute '<attr>' in the <Type> item '<name>'` (`_refresh_deployed_items`, `_parameter/_utils.py`, 1.6.0 source; not run). The parameterization page says any dynamic variable triggers the fetch, and that a provisioning endpoint fails the deployment before any publish.

## Config-file deployment (`deploy_with_config`)

Single-call deployment driven by a `config.yml` — the same file `fab deploy` consumes. **Every field accepts either a scalar (all envs) or a per-env mapping** (`dev:` / `test:` / `prod:`), bar a dictionary-valued constant such as `EXTRA_HEADERS`: a dictionary under `constants` is always read as a per-env mapping, so it must take that form (`config_deployment.md`, 1.6.0).

```yaml
core:
  workspace_id:                 # or workspace: <name>; id wins
    dev:  "8b6e2c7a-..." 
    test: "2f4b9e8d-..."
    prod: "7c3e1f8b-..."
  repository_directory: "."     # relative to config.yml
  item_types_in_scope: [Notebook, DataPipeline, Environment, Lakehouse]
  parameter: "parameter.yml"

publish:                        # optional; omitted → publish everything
  exclude_regex: "^DONT_DEPLOY.*"
  folder_exclude_regex: { dev: "^/DONT_DEPLOY_FOLDER" }   # flag-gated; mutually
  folder_path_to_include: { prod: ["/DEPLOY_FOLDER"] }    #   exclusive per env
  items_to_include: ["Hello World.Notebook"]              # flag-gated
  skip: { dev: true, test: false, prod: false }

unpublish:                      # optional; omitted → orphans ARE unpublished
  exclude_regex: "^DEBUG.*"
  skip: { prod: true }

features:                       # feature flags to enable
  - enable_shortcut_publish

constants:                      # override fabric_cicd.constants values
  DEFAULT_API_ROOT_URL: "https://api.fabric.microsoft.com"
```

```python
deploy_with_config("config.yml", token_credential=cred, environment="prod",
                   config_override={"publish": {"skip": {"prod": False}}})
```

`config_override` is merged before validation (`validate_config_file`, step 3, 1.4.0 source). A `features` or `constants` override replaces the file's whole section, or adds it; overrides of `core.workspace_id`, an absolute `core.repository_directory` and `core.item_types_in_scope` ran (a client publish, 2026-11-17). It cannot create the `core` section, `core.repository_directory`, or a workspace identifier where the file has neither `workspace_id` nor `workspace` (`Cannot create workspace identifier 'core.<setting>'`, source; not triggered), so a config whose workspace comes from elsewhere carries a placeholder GUID.

To run a deployment plan (1.6.0), name it per env and turn bulk publish
on **for that env alone**. A plain `features:` list applies to every env
(`config_overrides_scope`, 1.6.0 source), so it would put dev and test
into bulk publish too, where an item with the all-zero `logicalId`
stops the run and every Lakehouse's definition is imported. Merge these
keys into the example above, not beside it: YAML keeps only the last of
a repeated key, silently. An env set to `null` runs no plan and
publishes as usual; `null` rather than a missing key keeps
`enable_strict_environment_mapping` passing (§ below).

```yaml
publish:
  deployment_plan: { dev: null, test: null, prod: "Release plan" }
features:                       # each env keeps its own flags
  dev:  [enable_shortcut_publish]
  test: [enable_shortcut_publish]
  prod: [enable_shortcut_publish, enable_experimental_features, enable_bulk_publish]
```

**With bulk off, or fallen back to standard, a named plan stops the
deploy before anything publishes** (`publish.py`, 1.6.0 source), and a
shell-only Warehouse in scope is enough to fall back (§ Troubleshooting,
the bulk row). Deployment Plan under § Item-type caveats has the rest.

```text
Executing a deployment plan requires bulk publishing. Use bulk publishing or omit the 'deployment_plan' parameter.
```

**A per-env mapping that leaves out the target environment skips that
setting**, which can widen a deploy: a missing env in
`core.item_types_in_scope` deploys every type, and one in
`unpublish.skip` runs the unpublish. The
`enable_strict_environment_mapping` flag (1.6.0) makes each such gap a
validation error, before anything publishes:

```text
'core.item_types_in_scope' is not set for environment 'prod'. Available environments: ['dev']. Without strict mapping, the setting for that environment is ignored. Add 'prod' to the mapping, or set it to null to keep the default.
```

Set an env to `null` to leave it unset on purpose: it acts as a missing
key and passes the strict check. `null` is valid only as an env value
inside a mapping; a field that is itself `null`, such as
`item_types_in_scope: null`, fails validation, flag or not. An override
that sets `features` replaces the section, this flag included, as above;
one set by `append_feature_flag()` stays (`config_deployment.md`, 1.6.0).

## Feature flags (`append_feature_flag`)

| Flag | Effect |
|---|---|
| `enable_lakehouse_unpublish` / `enable_warehouse_unpublish` / `enable_sqldatabase_unpublish` / `enable_eventhouse_unpublish` / `enable_kqldatabase_unpublish` / `enable_cosmosdbdatabase_unpublish` / `enable_graphmodel_unpublish` / `enable_appbackend_unpublish` | Allow orphan deletion of **data-bearing items**, or ones that delete child items with them — off by default as data-loss protection |
| `enable_hard_delete` | Bypass workspace recycle bin on unpublish; requires workspace **Admin** |
| `enable_shortcut_publish` / `continue_on_shortcut_failure` | Deploy Lakehouse shortcuts / tolerate shortcut failures |
| `enable_lakehouse_definition_publish` | Standard publish deploys the Lakehouse definition, not only its shell; bulk publish always does (1.6.0) |
| `enable_warehouse_definition_publish` | Deploy a Warehouse's SQL project: schema, shared queries, pre/post-deployment scripts (1.5.0) |
| `enable_purge_data` | Let a definition update purge a Semantic Model's data where it must, for every model in the batch; refresh them afterwards (1.5.0) |
| `enable_strict_semantic_model_binding` | Fail the deploy when a `semantic_model_binding` connection cannot bind, not just log it (1.5.0) |
| `enable_strict_environment_mapping` | Fail `config.yml` validation where a per-env mapping leaves out the target env (1.6.0) |
| `disable_workspace_folder_publish` | Don't create workspace subfolders |
| `enable_environment_variable_replacement` | Activate `$ENV:` in parameter.yml |
| `enable_response_collection` | `publish_all_items` returns collected API responses |
| `enable_experimental_features` + `enable_bulk_publish` | Single bulk-import API call instead of per-item. The Bulk Import Item Definitions API is GA (September 2026); the library still gates it behind its experimental flag, whose own status is unverified |
| `enable_experimental_features` + `enable_items_to_include` / `enable_exclude_folder` / `enable_include_folder` / `enable_shortcut_exclude` | Activate the selective-publish parameters |

Enumerate at runtime: `get_supported_feature_flags()`.

## Item-type caveats (the ones that bite)

**A same-workspace reference committed as a `logicalId` rebinds to the target's own item, with no `parameter.yml` rule.** For every text file of every item type but a Variable Library, `.platform` aside, the publish replaces each repository item's `logicalId` with that item's GUID in the target, then an all-zero workspace ID with the target's (`_publish_item`, `_replace_logical_ids`, `_replace_workspace_ids`, 1.4.0 source). **The rebinding ignores `item_types_in_scope`**: `_refresh_repository_items` reads every item folder under `repository_directory` and takes each one's GUID from the target, so a call scoped to one type still rebinds references to items it does not publish, and where such an item is not in the target yet it fails `Cannot replace logical ID '<id>' as referenced item is not yet deployed.` (1.4.0 source, read 2026-12-11). Git integration stores a same-workspace reference as exactly that pair, so upstream's "always point to the original ... unless parameterized" (item-types page, v1.4.0) holds only for a reference by real ID: cross-workspace, or a literal GUID. Read each reference's committed form before planning a rule. Read back after a client trial publish (2026-10-16, 1.4.0), each naming the target's own item: notebooks' `default_lakehouse` and `default_lakehouse_workspace_id`; a data agent's `datasource.json` `artifactId` and `workspaceId`, draft and published; an Activator's `kqlSource-v1` `eventhouseItem.itemId` and `workspaceId`, while its real-ID `metadata.workspaceId` and `querySetId` came through unchanged; and a KQL queryset's `databaseItemId`, its empty `clusterUri` filled with the target eventhouse's query URI.

- **Warehouse**: **shell-only by default**; `enable_warehouse_definition_publish` (1.5.0) deploys the schema, shared queries and pre/post-deployment scripts from a Git-exported SQL project, but a Warehouse with a non-null creation payload or no `.sqlproj` stays shell-only (item-types page, 1.6.0). One shell-only Warehouse in scope drops a bulk publish to standard for every type (§ Troubleshooting).
- **SQL Database**: **shell only** — no tables/views/procs deployed. Pair with SqlPackage/dacpac for schema (see the data-items skill's SQL Database reference).
- **Lakehouse**: standard publish creates the **shell only** by default, schema-enabled when `lakehouse.metadata.json` has `defaultSchema`; `enable_lakehouse_definition_publish` (1.6.0) adds the definition's metadata and ALM settings, with `parameter.yml` applied to them, and `data-access-roles.json` only where `alm.settings.json` sets `DataAccessRoles` to `Enabled` (`microsoftEntraMembers` ignored); bulk publish always deploys the definition; no route deploys table definitions or data (item-types page, 1.6.0). Shortcuts are flag-gated. Deletion blocked unless `enable_lakehouse_unpublish`. Shortcuts whose targets are Variable Library references publish under `enable_shortcut_publish`, resolved through the active value set, and keep `propertiesConfiguredByVariables` (observed 2026-10-16, 1.4.0). Shortcuts publish with their Lakehouse, before every KQL Database, so one whose target is a table no earlier item made fails the Lakehouse, `Failed to publish '<shortcut>' for lakehouse <name>`, and, unless `continue_on_shortcut_failure` is set, the run stops after that type (§ Deployment model): no re-run converges. That flag logs the failure as a warning and publishes on (`_items/_lakehouse.py`, 1.4.0 source; not run), so one publish also keeps the failure to the shortcuts, but exits clean. Two passes keep it a failure: the full publish without `enable_shortcut_publish`, then `deploy_with_config` again with `config_override={"core": {"item_types_in_scope": ["Lakehouse"]}, "features": ["enable_shortcut_publish"]}`, which published four shortcuts, changed no other item, and failed on the same missing table (a client publish, 2026-11-17, 1.4.0); whether a table a publish has just created serves a shortcut, with no OneLake availability set, was not run. **The shortcut pass deletes every deployed shortcut its `shortcuts.metadata.json` lacks**, before creating any, whenever the file lists at least one, whatever `unpublish` says: it is not the orphan unpublish (`_items/_lakehouse.py`, 1.4.0 source, read 2026-11-17; not run), so a file a workspace snapshot shrank takes shortcuts out of the target.
- **Lakehouse owner**: **a service principal's first publish leaves the principal owning the Lakehouse and its SQL analytics endpoint.** A create "automatically assigns the calling identity as the item's associated identity", which item settings show as the owner ([Manage identities associated with Fabric items (beta)](https://learn.microsoft.com/rest/api/fabric/articles/item-management/associate-item-identity), read 2026-12-15), and the first publish is a create, `POST /items` `201`, after which Get Item `?include=defaultIdentity` and the portal's Owner named the principal (observed 2026-12-15, fabric-cicd 1.4.0, a scratch workspace). **One API call, polled to `Succeeded`, moves it, no Take over**: a user's Associate Identity (beta), `"assignmentType": "Caller"`, made that user the owner of both in item settings, its `assignmentStatus` listing each `Succeeded`; `defaultIdentity` named the user on the Lakehouse's Get Item, the endpoint's Get Item carrying no such key, while `creatorPrincipal` and "Created by" kept the principal (same run); `catalog-governance`'s `references/endpoints.md` has the call and its reads. **A shell-only republish leaves the owner alone**: after that call, a standard republish as the principal of the existing Lakehouse sent only `PATCH /items/{id}`, no definition update, and the user stayed owner (same run, 1.4.0, shortcut publish off; under `enable_shortcut_publish`, or after a portal Take over instead, not run). A republish that deploys the definition was not run: `enable_lakehouse_definition_publish` sends `updateDefinition` for an existing Lakehouse (`_lakehouse.py`, `_publish_item`, 1.6.0 source), and bulk publish always imports the definition. Why the owner matters, and what is still unmeasured, is `security`'s gotcha "a service principal must not own the lakehouse".
- **Notebook**: `.py` and `.ipynb` supported. Attached-lakehouse GUIDs need parameterization (regex example above) unless the notebook has **Lakehouse Auto-Binding in Git** on — per notebook, off by default — which stores a logical ID that Git sync, deployment pipelines and bulk import rebind. The built-in **Resources** folder can now be committed to Git too (optional, off by default), though Learn says deployment pipelines and public APIs don't carry it yet. A lakehouse committed as a `logicalId` and the zero workspace needs no rule (above); one committed as a real GUID still does. Whether fabric-cicd carries the Resources folder is untested.
- **Environment**: custom pool references need the `spark_pool` section; resources not source-controlled.
- **Semantic Model / Report**: use `semantic_model_binding` for connections; report→model rebinding handled when both deploy together.
- **Dataflow**: same-workspace dependencies auto-ordered; first deployment still needs a manual publish/refresh.
- **Variable Library**: the **active value set is selected by the `environment` value** — the deploy picks the value set matching the environment name. Where a deployment plan runs, an explicit `ActiveValueSetName` in the plan wins over `environment` and cannot be overridden at deploy time; edit the plan to change it (item-types page, 1.6.0).
- **Eventhouse / KQL Database**: parameterization not applied to these types; KQL table data not source-controlled. A re-publish re-applies `DatabaseSchema.kql` but sets no mirroring policy, so one set by hand (`.alter table ... policy mirroring`) survives it (observed 2026-10-16, 1.4.0).
- **Real-Time Dashboard**: each data source whose `clusterUri` is `""` is looked up by its `name` among the deployed KQL databases, so **`name` must be the database's display name**. Any other label fails `Cannot find the KQL Database source with name '<name>' as it is not yet deployed.`, the database deployed or not (`_kqldashboard.py` `replace_cluster_uri`, 1.4.0 source). A matched source gets the target database's query URI, the passes above rewrite `database` (committed as the `logicalId`) and `workspace` (the zero GUID), and `databaseArtifactId`, a real ID, comes through as committed (a client trial publish, 2026-10-16, 1.4.0). A source with `clusterUri` already set skips the lookup (source; not run). **The portal reads `databaseArtifactId`, on the cluster `clusterUri` names**: one left naming another workspace's database, with `database`, `workspace` and `clusterUri` rewritten to the target's, failed every tile `Entity ID '<id>' of kind 'Database' was not found.` (a client publish, 2026-11-17, 1.4.0), so per stage it must name that stage's own database, on the eventhouse the publish writes into `clusterUri`. See `rti-items`' `realtime-dashboard.md` § *File anatomy*.
- **Data Pipeline / Copy Job / Mirrored Database / Paginated Report**: connection references are **not** source-controlled — parameterize connection GUIDs (`key_value_replace` on `externalReferences.connection`) and pre-create connections in the target.
- **Data Pipeline schedules**: `.schedules` publishes as a definition part like any other file, no exclusion covering it (1.4.0 source), and **each publish recreates the schedules under new IDs**. Each kept its Variable Library Boolean binding (`"enabledControlType": "VariableReferenceManaged"`), read the active value set's `enabled` and `enabledEvalState: Normal` at once, and restarted its variable read from the recreation (a client trial publish, two publishes, 2026-10-16; that Fabric's definition update recreates them, not the library, is inferred). Read them with List Item Schedules after every publish rather than tracking their IDs. **A publish without the part leaves the schedules alone**: a staged copy of the item folders lacking `.schedules` kept both schedule IDs, their `createdDateTime`, the owner `User` and the variable binding at `enabledEvalState: Normal`, read by List and Get Item Schedule before and after (a client publish, 2026-11-17, 1.4.0). So a service principal's publish leaves the part out to keep a user-owned, variable-bound schedule working: one a service principal owned read `VariableReferenceResolutionFailed` in the same estate on 2026-10-20.
- **Cosmos DB database**: `find_replace` is not applied, the first deploy creates the definition without data, and unpublish needs `enable_cosmosdbdatabase_unpublish` (upstream item-types page, 2026-10-01).
- **User Data Function**: Git stores a same-workspace connection as the target's `logicalId` and an all-zero `workspaceId`, which a REST create rejects with `ConnectionSourceNotFound` until both become the object ID and the real workspace ID (observed 2026-10-01). The generic logical-ID pass should make that rewrite when the connected item's folder is in the repository directory (the pass above, which ran for four other types on 1.4.0 on 2026-10-16; a UDF was not among them), so upstream's "always point to the original items unless parameterized" holds across workspaces. No `resources/functions.json` is needed, whatever upstream says.
- **Deployment Plan** (1.6.0): `find_replace` is not applied, and a
  standard publish may leave the plan's references unresolved, showing
  "Removed from workspace" though the items are in the target: reassign
  them in the portal, or publish in bulk, which resolves them.
  **Publishing a plan does not run it.** Name one to run in
  `publish_all_items(deployment_plan=...)` or `publish.deployment_plan`;
  it must be in the repository directory even where the target has it.
  **Running it needs bulk publish and a single batch**: if bulk is off or
  falls back, or `$items.*` dependencies split the publish into batches,
  the deploy stops before publishing anything. Any shell-only Warehouse
  in scope falls back, so a plan beside a Warehouse needs
  `enable_warehouse_definition_publish` and every Warehouse to have a
  `.sqlproj` and no creation payload (`_bulk_publish_utils.py`,
  `_warehouse.py`, 1.6.0 source). First, every Variable
  Library in scope publishes and activates its value set (Variable
  Library above). An item that needs a post-deploy step, such as an
  Environment's publish or a semantic model's connection binding, may
  fail when the plan runs it (item-types page, `optional_feature.md`,
  1.6.0).
- **App Backend** (1.6.0, preview in Fabric): connectors in `rayfin.yml`
  point at their original source items, even in the same workspace,
  unless parameterized, and nothing inside the frontend and functions
  ZIP bundles is parameterized. Database rows, uploaded storage objects,
  app users and secret values are not deployed; secret names are, so set
  each value in every target after the first deploy. A deploy applies
  `data/dab-config.json`'s schema changes to the target app, and removing
  an entity or field can be destructive. **Its child SQL Database and
  User Data Functions are not source-controlled**: with either type in
  unpublish scope, exclude them by `item_name_exclude_regex`
  (`unpublish.exclude_regex` in `config.yml`), or the orphan unpublish
  deletes them. Its own unpublish needs `enable_appbackend_unpublish`,
  and takes the children, database, users, storage and secrets with it
  (item-types page, 1.6.0).
- **Org App Audience** (1.5.0): its files sit in a `.children` folder
  under the parent Org App's, whose workspace folder it takes, and its
  `parentAppId` and content references rebind to the target's items.
  1.6.0 publishes audiences one at a time to fix publish failures
  (fabric-cicd#1222), so deploy them on 1.6.0 or later (item-types page,
  changelog).
- **Graph Query Set** (1.6.0): points at the original Graph Model, even
  in the same workspace, unless `find_replace` parameterizes the item
  and workspace IDs in its model reference; a first deploy may lose
  query nodes from the editor, so load the model's data before it
  (item-types page, 1.6.0). How Git commits that reference was not read.
- **Mirrored Azure Databricks Catalog** (1.6.0): connections are not
  source-controlled. Create the Databricks connection before deploying,
  and any ADLS Gen2 storage connection the definition references, each
  one the deploying identity can use (item-types page, 1.6.0).
- **ML Experiment / Mounted Data Factory**: shell only / requires the external ADF to exist.

Full 37-type matrix (v1.6.0): [reference/item_types](https://microsoft.github.io/fabric-cicd/latest/reference/item_types/).

## Pipeline wiring (ADO / GitHub Actions)

Canonical pattern — auth step establishes an Azure context, then a plain Python step runs the deploy script:

- **Azure DevOps**: `AzureCLI@2` or `AzurePowerShell@5` task with a service connection, inline step runs `python deploy.py`; SPN secrets via a Key-Vault-linked variable group. Tutorial: [CI/CD with Azure DevOps + fabric-cicd](https://learn.microsoft.com/fabric/cicd/tutorial-fabric-cicd-azure-devops).
- **GitHub Actions**: `azure/login` with **OIDC federated credentials** (`permissions: id-token: write`), branch→environment mapping via `environment: ${{ github.ref_name }}`, workspace ids from environment-scoped `vars`/`secrets`.
- Inside the script, branch/environment name selects the `environment` argument, which selects the parameter.yml / config.yml env keys.

Full YAML: [example/release_pipeline](https://microsoft.github.io/fabric-cicd/latest/example/release_pipeline/).

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| 401 / "credential required" | v1.0 removed implicit auth — pass an explicit `TokenCredential`; check workspace role |
| Old sample without `token_credential` fails | Same breaking change — update the constructor call |
| Parameter not substituted | Env name mismatch with `replace_value` keys; `find_value` not byte-exact; validate with `devtools/debug_parameterization.py` |
| Item deploy fails, vague error | `change_log_level()` + set `FABRIC_CICD_FILE_LOGGING_ENABLED` — full stack traces go **only** to `fabric_cicd.error.log` |
| Recreate-after-delete fails | Wait ~5 min between deleting and recreating an item with the same name |
| Orphan Lakehouse/Warehouse not deleted | Intentional — needs the matching `enable_*_unpublish` flag |
| `items_to_include` / folder filters ignored | Missing `enable_experimental_features` + the specific flag |
| Bulk publish "Dependencies could not be resolved" | All dependent items must be in the same batch. Bulk itself drops **the whole deploy** to standard publish, logging `Falling back to standard deployment. Reason: <reasons>`, on an unfiltered current-workspace `$items.*` `replace_value`, or on any Warehouse selected for publish that is shell-only: the default, unless `enable_warehouse_definition_publish` is on and every such Warehouse has a `.sqlproj` and no creation payload (a shell-only Warehouse logs `unsupported item types: Warehouse`, plus `DataBuildToolJob` where that type is in scope or the scope is omitted). Other dynamic variables and an omitted `item_type_in_scope` do not (`optional_feature.md`; `_bulk_publish_utils.py`, `_warehouse.py`, 1.6.0 source) |
| `Duplicate item '<name>.<Type>' found in <path>, <path>. Item names must be unique per item type.`, before anything publishes, first on the upgrade to 1.6.0 in a repo that deployed clean | Two item folders share a type and `displayName`, which 1.5.0 and earlier published one of, reported nothing about and called success. Rename one. The check covers only types in `item_type_in_scope` and items `items_to_include` and `item_name_exclude_regex` leave in, ignores folder filters, and also catches two copies carrying the all-zero `logicalId` (fabric-cicd#1185, 1.6.0 source) |
| Private-link workspace unreachable | `configure_fabric_fqdn(workspace_id)` **before** constructing `FabricWorkspace` |
| 429 rate limiting | Smaller batches; retry-after in the error log |
| Selective run wanted despite full-deploy model | `get_changed_items()` + `items_to_include`, or accept full deploys (the design intent) |
| `Cannot find the KQL Database source with name '<name>' as it is not yet deployed.`, the database deployed | The dashboard data source's `name` is not the database's display name: [Item-type caveats](#item-type-caveats-the-ones-that-bite), Real-Time Dashboard |
| `Semantic model not found in the repository. Cannot deploy a report with a relative path without deploying the model.`, the model in scope | On Windows, an 8.3 short `repository_directory`: the report's `byPath` is `resolve()`d to the long form and compared by exact `Path` equality with paths walked from the short one (1.4.0 source; reproduced 2026-10-16). Pass the long path, `cygpath -lw` in Git Bash or `Path(dir).resolve()` before constructing `FabricWorkspace`. Linux runners have no short names |
| A Variable Library, first in the publish, fails `InvalidValueOrTypeMismatch` / `ReferencedEntityNotFoundOrAccessDenied` | The identity lacks Read on a connection its active value set names: `variable-library` § Gotchas |
| `Failed to publish VariableLibrary '<name>': Unhandled error occurred calling POST on ...` with `Message: An unexpected error occurred while processing the request.  []`, for one identity alone | Cause unknown, and it can clear with nothing changed: one deploy app failed so on 2026-11-21 and 2026-11-30, while a user and a second app configured alike published the item, then passed on 2026-12-11 (observed 2026-11-21 to 2026-12-11, 1.4.0). Once its setup compares equal to an identity that publishes, replay its calls in a dispatch-only workflow under the deploy job's environment before another investigation, and take each failure's time and request id, from the response a `change_log_level()` run logs whole (1.4.0 source, read 2026-12-11), to a support case |
| `Failed to publish <Type> '<name>': ... Message: The feature is not available.`, a service principal creating an item new to the target, such as a DataAgent or Notebook, on a workspace with capacity, while updates to items the target holds publish | The principal is outside the tenant setting *Users can create Fabric items*, which refuses it every new Fabric item and lets updates through, so the refusal first shows on an item new to the stage; admitted to the setting, the same call on `api.powerbi.com`'s items route created both types (observed 2026-12-07 and 2026-12-11, fabric-cicd 1.4.0). Admit the deploy group as [the skill's body](../SKILL.md) § 2 Preflight says. Until then, publishing the new type last in a call of its own ([Deployment model](#deployment-model)) lets the rest converge only where the first call creates nothing, every item it holds already in the target, since the setting refuses a create of any Fabric item, and no item in it references a new item of that type: one that does, such as a Data Pipeline running a new Notebook, fails the first call `Cannot replace logical ID '<id>' as referenced item is not yet deployed.` ([Item-type caveats](#item-type-caveats-the-ones-that-bite)), the types after it are never tried, and only admitting the group clears it. Learn says the setting does not gate Power BI items ([Fabric tenant settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-microsoft-fabric-tenant-settings), read 2026-12-11); whether a principal outside it may create a semantic model or report is unmeasured |
| `Failed to publish <Type> '<name>': ... The field Description must be a string or array type with a maximum length of '256'.`, an item's first publish to a workspace | Its `.platform` `metadata.description` is over 256 characters, Create Item's cap ([Learn](https://learn.microsoft.com/rest/api/fabric/core/items/create-item), read 2026-12-11), which Git sync does not enforce: two synced workspaces held 260 (observed 2026-12-11, GET of a client estate's items). The type fails as [Deployment model](#deployment-model) says. Keep each at 256 or fewer, by Python's `len`, and guard it in CI; whether an existing item's update enforces it is unmeasured |
| `Failed to publish OrgApp '<app>': Operation failed. Error Code: UpdateDependencyFailure. Error Message: <report>`, the app new to the target, every other type published | The identity holds Contributor, and an org app's create needs reshare on the items it holds (observed 2026-12-24, 1.6.0; the cause inferred from Learn's rule and from the fix). A workspace Admin publishes the app once in that stage, and the same identity's next publish passes: `pbi-items`' `references/apps/apps.md` § 4, REST |

## Reference

- Docs: [microsoft.github.io/fabric-cicd](https://microsoft.github.io/fabric-cicd/latest/) — [getting started](https://microsoft.github.io/fabric-cicd/latest/how_to/getting_started/) · [parameterization](https://microsoft.github.io/fabric-cicd/latest/how_to/parameterization/) · [config deployment](https://microsoft.github.io/fabric-cicd/latest/how_to/config_deployment/) · [feature flags](https://microsoft.github.io/fabric-cicd/latest/how_to/optional_feature/) · [troubleshooting](https://microsoft.github.io/fabric-cicd/latest/how_to/troubleshooting/) · [changelog](https://microsoft.github.io/fabric-cicd/latest/changelog/)
- Microsoft Learn: [Fabric ci-cd overview](https://learn.microsoft.com/rest/api/fabric/articles/fabric-ci-cd) · [Choose the best CI/CD workflow](https://learn.microsoft.com/fabric/cicd/manage-deployment) · [ADO tutorial](https://learn.microsoft.com/fabric/cicd/tutorial-fabric-cicd-azure-devops)
- Repo: [github.com/microsoft/fabric-cicd](https://github.com/microsoft/fabric-cicd) (issues, `devtools/` debug scripts)

## See also

- [fab-deploy.md](fab-deploy.md) — `fab deploy`, the wrapper over this library
- [deployment-pipelines.md](deployment-pipelines.md) — service-side
  deployment pipelines: Fabric Core `deploymentPipelines/...`, or Power BI
  `pipelines/...` through `fab api -A powerbi`
- rest-api skill — the underlying item-definition / LRO API patterns; token audiences, SPN setup and 401 debugging in its `references/auth.md`
- variable-library skill — value-set selection semantics this library keys off `environment`
