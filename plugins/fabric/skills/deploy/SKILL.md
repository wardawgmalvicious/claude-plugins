---
name: deploy
description: "Use when deploying, promoting or releasing Microsoft Fabric or Power BI items between workspaces — dev → test → prod, CI/CD — by any route: the fabric-cicd Python library (`FabricWorkspace`, `publish_all_items`, `parameter.yml`, `config.yml`), `fab deploy`, Git integration's Update From Git, or a deployment pipeline, scripted or run from Azure DevOps or GitHub Actions. Also a Fabric app (Rayfin, the `AppBackend` item): `npx rayfin up` across workspaces, its Git and pipeline route, and linking its scaffold's `.agents/skills/` into Claude Code. Picks the route, checks the identity, shows the plan and stops before writing to a later stage, then verifies the deploy."
when_to_use: "Use when asked to deploy, promote or release a workspace or its items, set up a release pipeline for one, deploy a Fabric app or open a Rayfin project, create a deployment pipeline or assign a workspace to a stage, or debug a deploy: a 403 that is a missing pipeline role rather than a workspace role, an item duplicated instead of overwritten, a report that lost its semantic model, rules that didn't apply, a parameter.yml value not substituted, or a greyed-out deploy-to-previous-stage button."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Deploying Fabric content

A deploy moves item definitions from a source, a Git branch or a
workspace, into a target workspace. Four routes do it, each with its own
reference; this file picks one and wraps it in the steps every route
shares. Take them in order: a wrong route invalidates every step after
it.

Past a route's reference, its tool's own docs as markdown source,
`curl -s https://raw.githubusercontent.com/microsoft/<repo>/main/docs/<path>.md`
with `<repo>` `fabric-cicd` or `fabric-cli`, then Learn, by
`microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read 2026-11-07). A live page that contradicts a line here wins:
say so, act on the page, and route the fix by `capture-learning`, bar
a dated measured line that names the page it overrules and the call that
measured it, which a page changed since its date sends back to re-measure.
An observed claim is cited or marked pending a doc check, and stands, marked
observed, only where no page covers it.

## 1. Pick the route

| Source of truth | Route | Learn's option | Read |
| --- | --- | --- | --- |
| Git, one branch pushed to each stage by a script or CI | the fabric-cicd Python library | 2 | [fabric-cicd.md](references/fabric-cicd.md) |
| Git, the same in one command | `fab deploy --config`, which wraps the library and reads its `config.yml` and `parameter.yml` | 2 | [fab-deploy.md](references/fab-deploy.md), then [fabric-cicd.md](references/fabric-cicd.md) |
| Git, a branch per stage, each stage's workspace connected | Git integration's Update From Git | 1 | `rest-api` § Git Integration APIs |
| The workspace: dev promoted to test and prod in the service | deployment pipelines | 3 | [deployment-pipelines.md](references/deployment-pipelines.md) |
| A Fabric app's Rayfin project, `rayfin/rayfin.yml` | `npx rayfin up`, or Git integration then deployment pipelines; fabric-cicd 1.6.0 or later also moves the built definition, not the source (§ 2 of its reference) | — | [fabric-apps.md](references/fabric-apps.md) |

**A Rayfin project, built or deployed, starts at
[fabric-apps.md](references/fabric-apps.md) § 1**: its scaffold's own
skills sit in `.agents/skills/`, where Claude Code does not look.

Learn's option 2 also names the Bulk Import Item Definitions API, which
the library calls under `enable_bulk_publish`; Learn's
[tutorial](https://learn.microsoft.com/fabric/cicd/tutorial-bulkapi-cicd)
calls it directly.

**Never deploy into one workspace by both routes.** The library makes
its target match the repository, overwriting whatever a pipeline
promoted, and an item a Git route adds to a pipeline stage is not paired
with its source
([deployment-pipelines.md](references/deployment-pipelines.md) § Item
pairing and autobinding). Git on the first stage with pipelines onward is
not a mix: it is option 3, whose source of truth Learn gives as "Fabric
workspace (Git only through dev)" (read 2026-10-09). Decision guide:
[Choose the best Fabric CI/CD workflow](https://learn.microsoft.com/fabric/cicd/manage-deployment).

## 2. Preflight, every route

**Identity.** Name the identity the deploy will run as, and check:

- a workspace role on the target: Contributor or above for the library
  and `fab deploy`, Admin for `enable_hard_delete`, and Admin or Member
  to create an org app or change what it holds: under a Contributor
  identity, a workspace Admin publishes it once in each stage first
  (`pbi-items`' `references/apps/apps.md` § 4, REST);
- for a service principal, on any route, the tenant setting *Service
  principals can call Fabric public APIs* (older Learn pages: *can use
  Fabric APIs*), and, to create an item the target lacks, *Users can
  create Fabric items*. Outside the second, every create of a Fabric
  item fails `The feature is not available.` while updates to items the
  target holds pass, so it first shows on an item new to the stage
  (observed 2026-12-07 and 2026-12-11, fabric-cicd 1.4.0); Learn's page
  on the setting names no error and no service principal
  ([Enable Fabric](https://learn.microsoft.com/fabric/admin/fabric-switch),
  read 2026-12-11). Admit the deploy principals' group to it directly,
  not nested in a group whose workspace roles it would inherit. A
  capacity admin can override the setting for one capacity, for the
  workspaces on it (same page), so a clean tenant read is not the
  answer: a Fabric administrator reads both settings' groups by
  `GET /v1/admin/tenantsettings`, then the target capacity's overrides by
  `GET /v1/admin/capacities/{capacityId}/delegatedTenantSettingOverrides`
  ([Learn](https://learn.microsoft.com/rest/api/fabric/admin/tenants/list-capacity-tenant-settings-overrides-by-capacity-id),
  read 2026-12-11);
- on any route that publishes a Variable Library, Read on each
  connection and item its active value set references, User on a
  connection for a service principal (`variable-library` § Gotchas);
- for Update From Git, the caller's own Git credentials, and more than
  the REST page's Contributor: write permission on every item, item
  ownership where a tenant switch blocks non-owners, and Build on
  external dependencies, by Learn's
  [Git permissions table](https://learn.microsoft.com/fabric/cicd/git-integration/git-integration-process#permissions);
  from 2026-12-01, no Git integration at all without read-write
  permission on the workspace's items (read 2026-10-13);
- for a deployment pipeline, a second permission system on top of the
  workspace roles, pipeline Admin, and on an app registration's
  delegated token the deploy-only scope, `Pipeline.Deploy` or
  `DeploymentPipeline.Deploy.All`, which an `az` token deployed without
  ([deployment-pipelines.md](references/deployment-pipelines.md) §
  Permissions, § Delegated scopes).

**What can move.** Each route carries its own set of item types: the
library's caveats are in [fabric-cicd.md](references/fabric-cicd.md) §
Item-type caveats, and a pipeline skips whatever is missing from
[deployment-pipelines-tables.md](references/deployment-pipelines-tables.md)
§ Supported item types. Four caveats cross routes, and each lives here:

- **Deployment plans** (preview): attach one through Update From Git,
  Deploy Stage Content or Bulk Import (Learn, 2026-10-06). A plan run
  through any of these APIs needs the token's `Item.Execute.All` beside
  the operation's own scope, a service principal or managed identity
  works only if every item in the operation supports it, and a run that
  fails rolls nothing back
  ([plan automation](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-automation)).
  The pipeline call's shape is in
  [deployment-pipelines.md](references/deployment-pipelines.md) §
  Deploying.
  The fabric-cicd library, 1.6.0 or later, also publishes a plan item and
  can run one, only in a bulk publish of a single batch
  (*Deployment Plan* in
  [fabric-cicd.md](references/fabric-cicd.md#item-type-caveats-the-ones-that-bite)).
  Learn's
  [workflow options](https://learn.microsoft.com/fabric/cicd/manage-deployment),
  plan automation and
  [plan overview](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-overview)
  pages deny that the library supports plans (read 2026-12-15), and this
  line overrules all three on a run. With `enable_experimental_features`
  and `enable_bulk_publish` set, 1.6.0's
  `publish_all_items(ws, deployment_plan="<name>")` sent
  `bulkImportDefinitions?beta=true` with `options.deploymentPlan`, and the
  plan's post-deploy notebook job ran to `Completed`, where the same
  publish without the argument started none
  (measured 2026-12-15, manage-deployment, deployment-plan-automation, deployment-plan-overview).
  That run was a user through `AzureCliCredential`, updating two notebooks
  and the plan in place, and its `az` token met no scope error; a service
  principal and a first publish were not run.
- **OneLake image URLs**: deployment pipelines don't rewrite them. A
  report whose visuals source images from OneLake carries the workspace
  GUID in each URL, so a promoted copy keeps loading them from the source
  workspace, and nothing fails or warns until access to that workspace is
  revoked or it is deleted:

  ```http
  https://onelake.dfs.fabric.microsoft.com/<workspace-guid>/<item-guid>/Files/<path>/<file-name>
  ```

  Upstream's remedies are deployment-pipeline parameters or a rewrite
  after deployment. Whether `parameter.yml`'s `find_replace` reaches a
  report definition for this is unverified, and whether Git integration,
  `fab deploy` or the library rewrite these URLs is undocumented, which is
  not "no"
  ([Learn](https://learn.microsoft.com/power-bi/visuals/power-bi-onelake-files)).
- **PBIR reports**: item 9 of Learn's general limitations lists them as
  unsupported in deployment pipelines, yet a PBIR-stored report has
  deployed to Test and Prod and redeployed in production use, per the
  pipeline's own records (2026-08-25/26). Treat item 9 as a claim to test,
  not a blocker, and don't stop the `pbir-*` workflow on it; the evidence
  is in
  [deployment-pipelines-tables.md](references/deployment-pipelines-tables.md)
  § Supported item types.
- **Direct Lake semantic models** are the one model type a pipeline
  doesn't autobind: deployed with its lakehouse, the target model still
  points at the source stage's lakehouse until a rule rebinds it, and
  which rule depends on the flavour
  ([deployment-pipelines.md](references/deployment-pipelines.md) § Item
  pairing and autobinding).

## 3. Plan, then stop

Before this session itself runs any of these, show what will change and
wait for the user's yes, as `land-branch` stops before `main`:

- a write to any stage past the first, test and prod above all;
- an orphan delete: `unpublish_all_orphan_items`, a `config.yml` whose
  missing `unpublish` block unpublishes orphans by default, or
  `enable_hard_delete`, which bypasses the recycle bin;
- a backward deploy, or an unassign, which destroys the stage's
  deployment history and its rules for good;
- a Fabric app's `--force` on `npx rayfin up`, `up db apply`,
  `up storage apply` or `dev storage apply`, any of which can drop data
  ([fabric-apps.md](references/fabric-apps.md) § 4);
- a deploy that runs a deployment plan, by any route: its actions run
  jobs, so show them;
- an `AppBackend` publish or a deploy of an app with functions, where the
  checks in [fabric-apps.md](references/fabric-apps.md) § 4 find a schema
  change, child items an orphan pass would delete, or an owner mismatch.

"Deploy it to prod" names a target, not what changes there, so it is not
the yes. Writing a CI pipeline file, or a script for the user to run,
deploys nothing and needs no stop.

What to show, by route:

- **Library or `fab deploy`**: every run is a full deploy, so list the
  item types and folders in scope, whether orphans go, any
  `enable_*_unpublish` flag that lets a data-bearing item be deleted, and
  any `deployment_plan` named for the target, with the actions it runs.
- **Update From Git**: the `changes[]` from Get Status: the incoming
  items it will add, replace or delete, and any `conflictType` of
  `Conflict`, which stops it unless the plan adds a `conflictResolution`.
  Say so if it does, since that keeps one side's version of each
  conflicting item. The body is `rest-api`'s, § Git Integration
  APIs.
- **Deployment pipelines**: no API compares stages before a deploy, so
  list the stage items with their pairing. An unpaired item lands as a
  new copy, a selective deploy deletes nothing in the target, and an
  empty target stage gets a new workspace whose only admin is the
  deploying identity.

## 4. Run

Read the route's reference, from the table in step 1, before its first
call: request shapes, flags and limits are not repeated here. On a
pipeline,
[deployment-pipelines-tables.md](references/deployment-pipelines-tables.md)
adds the supported items, the full permission tables and the rule
limitations.

## 5. Verify

A deploy moves metadata, not data, on every route. After one:

1. Read the operation's result. A pipeline deploy that failed keeps its
   error on one step of `executionPlan.steps[]`, and the steps after it
   stay `NotStarted`, not deployed
   ([deployment-pipelines.md](references/deployment-pipelines.md) §
   Deploying).
2. Refresh in the target, each dataflow before the semantic models that
   read it.
3. Check pairing and bindings: on a pipeline, each item's pairing through
   List stage items; on any route, each report bound to the target's
   semantic model and each Direct Lake model reading the target's
   lakehouse.
4. Name what the deploy did not carry. On a pipeline that includes a
   semantic model's refresh schedule, credentials and role assignments
   ([deployment-pipelines-tables.md](references/deployment-pipelines-tables.md)
   § What a deploy copies). Name, too, what it changed: a first publish
   as a service principal makes it the run identity of every data
   pipeline it wrote, so run one by hand that reaches its connections
   before a schedule fires (`data-items`,
   `references/data-pipeline/data-pipeline.md` § 8).

## 6. When it fails

| Symptom | Cause, and where the fix is |
| --- | --- |
| 403 from a pipeline call | Say which system is missing: pipeline Admin, a workspace role on both stages, or `Pipeline.Deploy` on an app registration's delegated token. [deployment-pipelines.md](references/deployment-pipelines.md) § Permissions, § Delegated scopes |
| 401 or "credential required" from the library | Since v1.0 it needs an explicit `token_credential`. [fabric-cicd.md](references/fabric-cicd.md) § Troubleshooting |
| An item duplicated instead of overwritten | Pairing. [deployment-pipelines.md](references/deployment-pipelines.md) § Item pairing and autobinding |
| A report that lost its semantic model | Autobinding, in the same section |
| Rules that didn't apply | Rules apply on the next deploy. [deployment-pipelines.md](references/deployment-pipelines.md) § Deployment rules |
| A `parameter.yml` value not substituted | [fabric-cicd.md](references/fabric-cicd.md) § Troubleshooting |
| An orphan lakehouse or warehouse not deleted | On purpose, behind a flag. [fabric-cicd.md](references/fabric-cicd.md) § Feature flags |
| Deploy to the previous stage greyed out | [deployment-pipelines.md](references/deployment-pipelines.md) § Limits and gotchas |
| A 404 from `fab api` on a pipeline path | The audience. [deployment-pipelines.md](references/deployment-pipelines.md) § Through `fab` |
| Update From Git refuses to start | `rest-api` § Git Integration APIs |
| Anything else on a pipeline | [deployment-pipelines-tables.md](references/deployment-pipelines-tables.md) § Troubleshooting |

## See also

- `rest-api` — long-running operations, Git integration, and the
  definition APIs every route sits on; `fab api` mechanics in its
  `references/cli.md`; token audiences and service principal setup in
  its `references/auth.md`
- `variable-library` — value sets, the other way to vary config
  per stage
- A Data Factory pipeline's activities are `data-items`', a
  different thing from a deployment pipeline despite the name
