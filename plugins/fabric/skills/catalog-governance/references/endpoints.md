# Governance endpoints, by tier

Every row was drilled from Microsoft Learn on 2026-09-11, bar the
policy-set rows (2026-11-02, 2026-12-17), the admin Get Item and List
Item Access Details rows (2026-11-05), the List, Create and Update
Domain rows (2026-11-18), the List Shortcuts, Get Lakehouse, Get
Eventstream Definition and List Item Schedules rows (2026-12-15), the
Assign To Capacity row's line on moves (2026-12-22), the three
tenant-setting rows (2026-12-23) and the
Associate Identity row (its lines' dates), and **none was called against
a tenant**, bar the admin Get Item and Associate Identity
rows' lines dated 2026-12-15, Get Active For Capacity's no-active-set
404 (2026-12-17) and the three tenant-setting rows' calls (2026-12-23).
Where Learn is silent, the row says so
rather than filling the gap.

Permissions wording is Learn's own. "Fabric administrator" means the
tenant role; a domain, capacity or workspace admin does **not** qualify
for any `/v1/admin/*` route.

## Fabric administrator tier — reads

| Operation | Method and path | Scope | SPN / MI | Limits and shape |
| --- | --- | --- | --- | --- |
| List Items | `GET /v1/admin/items` | `Tenant.Read.All` or `Tenant.ReadWrite.All` | Yes | **Preview.** 10/minute per tenant and caller identity type (user or service principal) and 200/hour per tenant; different service principals share the per-minute allowance, and each continuation-page request counts ([reference](https://learn.microsoft.com/rest/api/fabric/admin/items/list-items), read 2026-12-03). 10,000 records per page, ordered Fabric items → Datamarts → Reports → Dashboards → SemanticModels → Apps → Dataflows. `state` supports `active` only. Optional `workspaceId`, `capacityId`, `type`, `state`. The item object carries `creatorPrincipal`, "The item's owner", and `defaultIdentity`, "The item's default identity", with no `include` parameter (reference, read 2026-12-15); whether `defaultIdentity` fills here is unmeasured |
| Get Item | `GET /v1/admin/workspaces/{ws}/items/{id}` | `Tenant.Read.All` or `Tenant.ReadWrite.All` | Yes | **Preview.** 200/hour. One item, as List Items' item object. `type` is **required** for Report, Dashboard, SemanticModel, App and Dataflow; errors `ItemNotFound`, `InvalidItemType`. Wrong results on the dataflow type: `data-items`' `references/dataflow/references/dataflow-api.md`. **On a Lakehouse, `creatorPrincipal`, "The item's owner", stayed the creator once the owner moved**: after a service principal's create, `defaultIdentity` read `type` `ServicePrincipal` and `creatorPrincipal` the same principal typed `User` with a null `userPrincipalName`; after a user's Associate Identity, `defaultIdentity` named the user and `creatorPrincipal` still the principal (measured 2026-12-15, [Get Item](https://learn.microsoft.com/rest/api/fabric/admin/items/get-item), this call before and after the Associate Identity row's). Unmeasured: any other item type, a portal Take over, and Admin List Items' `defaultIdentity` |
| List Item Access Details | `GET /v1/admin/workspaces/{ws}/items/{id}/users` | `Tenant.Read.All` or `Tenant.ReadWrite.All` | Yes | **Preview.** 200/hour, **one item per call**. `type` as Get Item, and the same dataflow caveat. `accessDetails[]`: a `principal` (`User`, `Group`, `ServicePrincipal`, `ServicePrincipalProfile`, `EntireTenant`) and its `itemAccessDetails`, `permissions` (`Read`, `Write`, `Reshare`, `Explore`, `Execute`) and workload `additionalPermissions` (`ReadAll`, `viewOutput`). Learn's summary says it lists "workspace roles", but its schema returns item permissions; whether access that comes from a workspace role is listed is undocumented |
| List Workspaces | `GET /v1/admin/workspaces` | `Tenant.Read.All` or `Tenant.ReadWrite.All` | Yes | 200/hour, 10,000 per page. Filters `type`, `state`. Returns `capacityId`; `domainId` present only when assigned. Both scopes are Learn's ([reference](https://learn.microsoft.com/rest/api/fabric/admin/workspaces/list-workspaces), read 2026-12-03) |
| List Workspace Access Details | `GET /v1/admin/workspaces/{id}/users` | `Tenant.Read.All` | Yes | **Preview** |
| List Domains | `GET /v1/admin/domains` | `Tenant.Read.All` | Yes | 25/minute. Optional `nonEmptyOnly`, `withAssignedWorkspacesOnly`; no `preview` parameter (below). Domain object: `id`, `displayName`, `description`, `parentDomainId`, `defaultLabelId` — an unset `defaultLabelId` is omitted, a `description` reads `""` or is omitted in Learn's samples, and a root domain's `parentDomainId` reads `null` |
| List Domain Workspaces | `GET /v1/admin/domains/{id}/workspaces` | `Tenant.Read.All` | Yes | Response schema not drilled. **The only way to list a domain's workspaces** — there is no Core equivalent |
| List Role Assignments | `GET /v1/admin/domains/{id}/roleAssignments` | `Tenant.Read.All` | Yes | Role is `Admin` or `Contributor`; principal may be `User`, `Group`, `ServicePrincipal`, `ServicePrincipalProfile` or `EntireTenant` |
| List Tenant Settings | `GET /v1/admin/tenantsettings` | `Tenant.Read.All` or `Tenant.ReadWrite.All` | Yes | 25/minute. Read `value`, not the `tenantSettings` key that repeats it (observed 2026-12-23, az 2.90.0), and follow `continuationToken` until none comes back before calling a setting absent. A setting holds `settingName`, `title`, `enabled`, `tenantSettingGroup`, `canSpecifySecurityGroups` and, only where it uses them, the two group lists, the `delegateTo*` flags and `properties` ([reference](https://learn.microsoft.com/rest/api/fabric/admin/tenants/list-tenant-settings), read 2026-12-23) |
| Delegated setting overrides | `GET /v1/admin/domains/delegatedTenantSettingOverrides` | `Tenant.Read.All` or `Tenant.ReadWrite.All` | Yes | Empty `value[]` when no domain has overridden a setting, even where one is delegated to domains (observed 2026-12-23, az 2.90.0). The capacities' and workspaces' lists are the same path under `/v1/admin/capacities/` and `/v1/admin/workspaces/`. **Which value applies is each setting's own order**, so read that setting's Learn page: for [OpenAI as a subprocessor](https://learn.microsoft.com/fabric/fundamentals/copilot-openai-subprocessor), a tenant's off wins whatever a capacity holds ([reference](https://learn.microsoft.com/rest/api/fabric/admin/tenants/list-domains-tenant-settings-overrides), read 2026-12-23) |

### Power BI admin reads

| Operation | Path | Limits and shape |
| --- | --- | --- |
| Get Modified Workspaces | `GET /v1.0/myorg/admin/workspaces/modified` | 30/hour. `modifiedSince` must be between 30 minutes and 30 days ago |
| Post Workspace Info (scan) | `POST /v1.0/myorg/admin/workspaces/getInfo` | 500/hour, 16 concurrent, **1–100 workspace IDs per call** |
| Get Scan Result | `GET /v1.0/myorg/admin/workspaces/scanResult/{id}` | 500/hour; **results expire after 24 hours**. Carries `sensitivityLabel.labelId` (GUID only) and `endorsementDetails` on reports, semantic models, dataflows and datamarts — dashboards carry a label but no endorsement |
| Get Activity Events | `GET /v1.0/myorg/admin/activityevents` | 200/hour. `StartDateTime` and `EndDateTime` must be in the **same UTC day**, within the last 28 days. Admin-only — a data owner gets 403 |
| Get Capacities As Admin | `GET /v1.0/myorg/admin/capacities` | 200/hour. Fields: `admins`, `capacityUserAccessRight`, `displayName`, `id`, `region`, `sku`, `state`, `tenantKey`, `tenantKeyId`. **No `users` field** — upstream claims one; Learn documents none |

**No per-capacity utilization or CU endpoint was found** on 2026-09-11,
across Get Capacities As Admin and the throttling article. That is a
failed search, not a proof of absence — say so that way.

Which tenant settings populate which scanner metadata was **not
drilled**. Do not name one.

## Fabric administrator tier — writes

All require the Fabric administrator role and `Tenant.ReadWrite.All`.

| Operation | Method and path | SPN / MI | Limits, behaviour, failure |
| --- | --- | --- | --- |
| Create Domain | `POST /v1/admin/domains` | Yes | 25/min. `displayName` ≤ 40 chars, `description` ≤ 256. `EntityConflict` if the name exists tenant-wide, `EntityNotFound` for a parent domain that does not exist, `InvalidInput` for an invalid `parentDomainId` |
| Update Domain | `PATCH /v1/admin/domains/{id}` | Yes | 25/min. Body accepts only `displayName`, `description`, `defaultLabelId` — no branding, image or default-domain fields |
| Delete Domain | `DELETE /v1/admin/domains/{id}` | Yes | 25/min. No `preview` parameter. Errors are only `DomainNotFound` and `UnknownError`: **no cascade block, and Learn does not document what happens to subdomains or assigned workspaces** |
| Assign workspaces by IDs | `POST /v1/admin/domains/{id}/assignWorkspaces` | Yes | **10/min.** Synchronous 200. Body `workspacesIds`. "Preexisting domain assignments will be overridden unless bulk reassignment is blocked by domain management tenant settings" |
| Assign by capacities / by principals | `POST .../assignWorkspacesByCapacities` / `...ByPrincipals` | Yes | 10/min. **202 + long-running operation** — poll `Location`, never report the 202 as done |
| Unassign by IDs / all | `POST .../unassignWorkspaces` / `.../unassignAllWorkspaces` | Yes | 25/min |
| Role assignments bulk assign / unassign | `POST .../roleAssignments/bulkAssign` / `bulkUnassign` | Yes | 25/min. `type` is plural — `"Admins"` / `"Contributors"`. Empty success body. `EntireTenant` as Admin fails with `UnsupportedPrincipalTypeForDomainAdminAssignment`; an existing assignment returns `PrincipalWithDomainRoleAssignmentAlreadyExists` rather than erroring the batch |
| Sync roles to subdomains | `POST .../roleAssignments/syncToSubdomains` | Yes | Body carries a `role` of `Admin` or `Contributor`. `SyncingAdminsToSubdomainsIsNotSupported` — only Contributor sync works, consistent with subdomains having no admins of their own |
| Bulk create tags | `POST /v1/admin/tags/bulkCreateTags` | Yes | Takes a `scope` of `Tenant` **or** `Domain` (with `domainId`) — the same endpoint creates domain-scoped tags |
| Delete a tag | Admin tags delete | Yes | Deleting "is removed from all items where it was previously applied". No undo. Exact REST page not drilled; behaviour is from the tags concept doc |
| **Bulk Set Labels** | `POST /v1/admin/items/bulkSetLabels` | **No** | **25/hour, 2,000 items per request.** User only. The label must be in the caller's — or `delegatedPrincipal`'s — label policy. `delegatedPrincipal` accepts `User` only. `assignmentMethod`: `Standard` (automated, the default) or `Priviledged` (manual, Learn's spelling). Also labels linked autogenerated items of Lakehouse, Warehouse, Datamart, SQLDatabase and MirroredDatabase, **whose IDs are not returned** |
| Bulk Remove Labels | `POST /v1/admin/items/bulkRemoveLabels` | **No** | Same limits and permissions |
| Update Tenant Setting | `POST /v1/admin/tenantsettings/{tenantSettingName}/update` | Yes | 25/min. The body requires only `enabled`, but a group list or `delegateTo*` flag left out is cleared (observed 2026-12-23, az 2.90.0): send every writable field as read, by the gate in `SKILL.md` § 6, *Write a tenant setting* ([reference](https://learn.microsoft.com/rest/api/fabric/admin/tenants/update-tenant-setting), read 2026-12-23) |

**The label response is per item, not all-or-nothing.** Every entry in
`itemsChangeLabelStatus` carries its own status: `Succeeded`, `Failed`,
`NotFound`, `InsufficientUsageRights` (the item has a protected label and
rights are insufficient) or `FailedToGetUsageRights` (rights could not be
verified). A 200 on the request says nothing about any item.

**Note the path.** It is `/v1/admin/items/bulkSetLabels`, under *items*,
even though the Learn reference files it under Labels. `rest-api`
and `security` both carried `/v1/admin/labels/…` until
2026-09-12; a vendored copy of either predating that date still has it
wrong.

**No Domains route takes a `preview` parameter.** Create, Get, List and
Update Domain lost their preview versions in November 2026: a request
without the parameter has reached the GA version since August, and one
that still asks for the preview version fails (Fabric November 2026
Feature Summary, read 2026-11-18). None of the four Learn pages lists
the parameter (Learn, read 2026-11-18). Whether `preview=false` is now
rejected or ignored is documented nowhere, so send none.

## Data-owner tier — Core API

Scoped to objects the caller already holds a role on. Results are
trimmed to what the caller can access, so an empty result is not a
tenant-wide statement.

| Operation | Method and path | Permissions | Notes |
| --- | --- | --- | --- |
| List Workspaces | `GET /v1/workspaces?roles=Admin,Member,Contributor` | caller's roles | Comma-separated `roles`; all workspaces if omitted. `domainId` **is** in the schema — no per-workspace `Get` needed |
| List Domains | `GET /v1/domains` | any signed-in user | Only `id`, `displayName`, `description`, `parentDomainId`. No `defaultLabelId`, no membership |
| Assign To Domain | `POST /v1/workspaces/{id}/assignToDomain` | domain contributor **or** domain Admin, **and** workspace Admin. `Workspace.ReadWrite.All` | Synchronous 200. `InsufficientPermissionsToDomain` and `InsufficientWorkspaceRole` name which side is missing. Whether the override tenant setting also governs a *contributor* here is **not documented** |
| Unassign From Domain | `POST /v1/workspaces/{id}/unassignFromDomain` | **workspace Admin only** — no domain role at all | |
| Assign To Capacity | `POST /v1/workspaces/{id}/assignToCapacity` | capacity contributor or Admin, **and** workspace Admin | **202 Accepted** — poll. Non-Power BI Fabric items don't support cross-region migration; target must be Fabric, Fabric trial or Power BI Premium. Moving one from another capacity cancels its jobs and needs a yes from the workspace's owner and from the receiving capacity's owner: the `capacity` skill first |
| Unassign From Capacity | `POST /v1/workspaces/{id}/unassignFromCapacity` | **workspace Admin only** | |
| Update Item | `PATCH /v1/workspaces/{ws}/items/{id}` | write on the item | Accepts **only** `displayName` and `description`; description ≤ 256 chars. This is why endorsement has no API |
| Apply / Unapply Tags | `POST .../items/{id}/applyTags` / `unapplyTags` | **contributor or higher** on the workspace | 25/min. Max 10 tags per item |
| List Capacities | `GET /v1/capacities` | — | "capacities the principal can access (either administrator or a contributor)" |
| List Item Job Instances | `GET .../items/{id}/jobs/instances` | `Item.Read.All` | **100 most recent completed** per item; unlimited for active (Learn). One pipeline's list ran past 100 (observed 2026-12-24) |
| Catalog Search | `POST /v1/catalog/search` | Read or higher on the item; for a table, checked on its parent item | **Preview.** States no excluded item type, and its `ItemType` enum lists `Dashboard` and `Dataflow`; whether a search returns them is unmeasured. An item entry has `id`, `type`, `displayName`, `description`, `catalogEntryType` and `hierarchy.workspace`, plus `hierarchy.workspaceApp` on a report or dashboard distributed through an app; a `Workspace` entry carries no `hierarchy`; a table entry (`catalogEntryType` `Object`) carries no endorsement or sensitivity label (Catalog Search reference, read 2026-12-15). A search also returns workspace-app entries; they and `hierarchy.workspaceApp` are documented only in the [catalog overview](https://learn.microsoft.com/rest/api/fabric/articles/onelakecatalog/overview), as the reference's `CatalogEntryType` has no app value (read 2026-12-15). Take item counts from Admin List Items or List Items: no inventory count, and no label or endorsement coverage, comes from a search |
| Associate Identity | `POST .../items/{id}/identities/default/assign?beta=true` | Write on the item **and all child items** ([identity article](https://learn.microsoft.com/rest/api/fabric/articles/item-management/associate-item-identity), read 2026-12-15); "read and write permissions for the item" ([reference](https://learn.microsoft.com/rest/api/fabric/core/items/associate-identity(beta)), read 2026-12-15) | **Beta.** Gated by `SKILL.md` §6, *Associate Identity's gate*. Assigns to the `Caller` and nothing else; a service principal or managed identity may call it "when the item type in the call is supported" (reference). Stops at the first child failure (identity article), details in `errorInfo`, whose one documented code is `AssignmentFailed`, "insufficient permissions" (reference). Learn lists only Lakehouse and Eventstream (the latter not when sourced from Azure or Fabric Events) (identity article, read 2026-12-15). Use the generic `/items/` path — the type-qualified form "may currently result in an error" (identity article, read 2026-12-15). Verify by Core Get Item, `GET /v1/workspaces/{ws}/items/{id}?include=defaultIdentity`, on the parent: Core List Items with the article's lowercase `?include=defaultIdentity` read `null` for a Lakehouse and its SQL endpoint the same minute Get Item named the owner, and the endpoint's own Get Item has no `defaultIdentity` key (observed 2026-12-15). The [List Items reference](https://learn.microsoft.com/rest/api/fabric/core/items/list-items) spells the value `DefaultIdentity` (read 2026-12-15), and that spelling left the owner out as well (observed 2026-12-24): read a `defaultIdentity` by one Get Item each, never from Core List Items. On a Lakehouse it moved the parent and its SQL endpoint to the caller, `202` to `Succeeded` in 7 seconds, and item settings then showed the caller as owner with no Take over (observed 2026-12-15). The [identity article](https://learn.microsoft.com/rest/api/fabric/articles/item-management/associate-item-identity) documents **202 Accepted** and a long-running operation (read 2026-12-03): poll `Location`, never report the 202 as done. The operation ends in a 200 whose `assignmentStatus` lists the parent and each child. By the [long-running operation article](https://learn.microsoft.com/rest/api/fabric/articles/long-running-operation), `Location` answers with the operation's state while it runs and points at its `/result`, which returns the body, once it completes (read 2026-12-03). The [API reference](https://learn.microsoft.com/rest/api/fabric/core/items/associate-identity(beta)) also lists a 200 on the call itself, "Request completed successfully" (read 2026-12-03) |
| List Shortcuts | `GET /v1/workspaces/{ws}/items/{id}/shortcuts` | read on the item | For `SKILL.md` §6's Associate Identity gate. Paginated: follow `continuationToken` until absent, or targets go unchecked. A `OneLake` target names its `workspaceId` and `itemId`, an external one its `connectionId`; two of the reference's samples carry a target with only its `type`, which names nothing to check ([reference](https://learn.microsoft.com/rest/api/fabric/core/onelake-shortcuts/list-shortcuts), read 2026-12-15) |
| Get Lakehouse | `GET /v1/workspaces/{ws}/lakehouses/{id}` | read on the lakehouse | `properties.sqlEndpointProperties.id` names its SQL analytics endpoint, the child Associate Identity moves with it ([reference](https://learn.microsoft.com/rest/api/fabric/lakehouse/items/get-lakehouse), read 2026-12-15) |
| Get Eventstream Definition | `POST /v1/workspaces/{ws}/eventstreams/{id}/getDefinition` | not drilled | `eventstream.json`'s `sources[]` ([reference](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/api-get-eventstream-definition)), each with a `type`, and a cloud connection's in `properties.dataConnectionId`; a `LakehouseChangeFeed`, `MirroredDatabaseChangeFeed` or `ReferenceLakehouse` source, among others, names an item by `workspaceId` and `itemId`. Its `destinations[]` `type` values are `Activator`, `CustomEndpoint`, `Eventhouse` and `Lakehouse` ([Eventstream REST API](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/eventstream-rest-api)), both read 2026-12-15: list destinations by Get Eventstream Topology, below |
| Get Eventstream Topology | `GET /v1/workspaces/{ws}/eventstreams/{id}/topology` | read on the Eventstream ([reference](https://learn.microsoft.com/rest/api/fabric/eventstream/topology/get-eventstream-topology), read 2026-12-15) | For `SKILL.md` §6's gate, step 5. `destinations[]` name their item by `workspaceId` and `itemId`, `Notebook` and `BusinessEvents` (an Event Schema Set) ones included, and "Additional destination types may be added over time" (reference). The role each type's page states on the destination's workspace: Contributor or higher for an `Activator`, `Eventhouse` or `Lakehouse` one, and on the Eventstream's own workspace to add any ([destinations](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-destinations)); "viewer or higher" on the Event Schema Set's for a `BusinessEvents` one, which "You can't create" through the REST API and whose export "might result in errors" ([business events destination](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-business-events)); none for a `Notebook` one, whose page asks "appropriate permissions to modify Eventstreams and access the Notebook" ([Notebook destination](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-spark-notebook)), all read 2026-12-15. Report a type with no role stated as unchecked |
| List Item Schedules | `GET /v1/workspaces/{ws}/items/{id}/jobs/{jobType}/schedules` | read on the item ([reference](https://learn.microsoft.com/rest/api/fabric/core/job-scheduler/list-item-schedules), read 2026-12-15) | For `SKILL.md` §6's Associate Identity gate. Paginated: follow `continuationToken` until absent, or schedules go unlisted. One call per job type: a Lakehouse's materialized lake view schedules are `RefreshMaterializedLakeViews` ([MLV APIs](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/materialized-lake-views-public-api), read 2026-12-15). No page read lists every job type a Lakehouse or an Eventstream schedules: name the types queried |

### Power BI, per item

| Operation | Notes |
| --- | --- |
| Get Refresh History In Group | **Caller must have Write permission** on the semantic model. OneDrive refresh history is not returned |
| Refresh limits | Shared capacity allows eight scheduled or API-triggered refreshes per day; manual portal refreshes do not count toward it |
| Take over | Semantic models, reports and dataflows keep pre-existing ownership-change mechanisms; warehouses have their own. **Not drilled** — point at them, do not describe them |

## Policy sets (preview) — Core API, any tier

Drilled from Learn on 2026-11-02, the activation and rule rows on
2026-12-17, and called against no tenant, bar Get Active For Capacity's
no-active-set 404 (2026-12-17). A policy set is an ordinary
Fabric item, so these are workspace routes under the item permission
model, not `/v1/admin/*`, bar the one capacity route. Domain and
workspace admin scopes are not in the preview.

| Operation | Method and path | Permissions | Notes |
| --- | --- | --- | --- |
| List Policy Sets | `GET /v1/workspaces/{ws}/policySets` | **Viewer** workspace role; `Workspace.Read.All` | SPN / MI yes. Paginated; `recursive` and `rootFolderId` filter by folder. Each entry's `properties` carries `scope` (`type` `Tenant` or `Capacity`, and the capacity's `id`) and `status`, `Active` or `Inactive` |
| Get Policy Set Definition | `POST /v1/workspaces/{ws}/policySets/{id}/getDefinition?format=Beta` | **read and write** on the policy set; `Item.ReadWrite.All` | SPN / MI yes. 200, or **202 + LRO**. One part, `policySet.json`, beside `.platform`. `Beta` is "not recommended for production use". A set under an encrypted label needs the usage rights to remove it |
| Get Active For Capacity | `GET /v1/capacities/{capacityId}/policySets/active` | administrator of that capacity; `Capacity.Read.All` or `Capacity.ReadWrite.All` | SPN / MI yes. Returns the set's `id`, `displayName`, `description` and `workspaceId`, and no rules. With none active it answered **404**, `errorCode` `NotFound`, `"No active PolicySet was found for Capacity '<id>'."`, where the page names `ActivePolicySetNotFoundForCapacity` (measured 2026-12-17, [reference](https://learn.microsoft.com/rest/api/fabric/policyset/activation/get-active-for-capacity), by this `GET` as that capacity's admin, three reads). Learn's [troubleshooting page](https://learn.microsoft.com/rest/api/fabric/articles/get-started/fabric-api-troubleshooting) says a 404 means a resource "does not exist or is not accessible to the caller", and that `message` "should not be parsed programmatically" (read 2026-12-17); what a wrong ID or a caller who is not the admin gets here is unmeasured. So nothing here tells none active from a capacity unread: take `capacityId` from List Capacities, and report a 404 as either, with its `errorCode`. `Unauthorized`, the page's other code, is a refusal |
| List Policy Rules | `GET /v1/workspaces/{ws}/policySets/{id}/policyRules?beta=true` | **read** on the policy set; `Item.Read.All` or `Item.ReadWrite.All` | **Beta**, "not recommended for production use". SPN / MI yes. Paginated: follow `continuationToken` until absent, or an allow rule goes unread. Each entry has its `id`, `policy`, `conditions`, `effects` and who last modified it when ([reference](https://learn.microsoft.com/rest/api/fabric/policyset/policy-rules/list-policy-rules(beta)), read 2026-12-17) |
| Create, Get, Update, Delete Policy Rule | `POST` the same path; `GET`, `PATCH`, `DELETE` on `.../policyRules/{policyRuleId}?beta=true` | **write** to create or delete, read to get, **read and write** to update; `Item.ReadWrite.All` for each write | **Beta.** Gated by `SKILL.md` §6. SPN / MI yes. Create answers 201, or **202 + LRO**. Update takes `displayName`, `description` and `conditions`, and conditions sent overwrite all the rule had ([operation index](https://learn.microsoft.com/rest/api/fabric/policyset/policy-rules), read 2026-12-17) |
| Replace Policy Rules By Policy | `POST /v1/workspaces/{ws}/policySets/{id}/policyRules/replaceByPolicy?beta=true` | **write** on the policy set; `Item.ReadWrite.All` | **Beta.** Gated by `SKILL.md` §6. SPN / MI yes. Body `policy` and `policyRules`; it "will overwrite all policy rules for the specified policy in the policy set". 200, or **202 + LRO**. Its page caps a policy at 50 rules, where the overview allows 100 in a `Tenant` set ([reference](https://learn.microsoft.com/rest/api/fabric/policyset/policy-rules/replace-policy-rules-by-policy(beta)), read 2026-12-17) |
| Activate | `POST /v1/workspaces/{ws}/policySets/{id}/activate?allowReplace={bool}` | read on the policy set, and capacity admin for a `Capacity` scope; `Item.Read.All` or `Item.ReadWrite.All`, and `Capacity.ReadWrite.All` | Gated by `SKILL.md` §6. SPN / MI yes. Body `{"scopeType": "Capacity", "capacityId": "<id>"}`. `allowReplace` is optional and defaults to false, so another active set fails the call with `PolicySetActivationConflict`; a `scopeType` unlike the set's own is `InvalidActivationScope`. For `Tenant`, see below ([reference](https://learn.microsoft.com/rest/api/fabric/policyset/activation/activate), read 2026-12-17) |
| Deactivate | `POST /v1/workspaces/{ws}/policySets/{id}/deactivate` | as Activate | Gated by `SKILL.md` §6. SPN / MI yes. Body `{"scopeType": "Capacity"}`, with no capacity ID, or `"Tenant"`, which its `ScopeType` lists; the page states a permission for `Capacity` alone, where [Get started](https://learn.microsoft.com/fabric/governance/fabric-policies-get-started) says "Only an administrator of the policy set's admin scope can deactivate or replace it". `PolicySetNotActiveOnScope` where the set is not active ([reference](https://learn.microsoft.com/rest/api/fabric/policyset/activation/deactivate), read 2026-12-17) |

The PolicySet item index also lists Create, Get, Update and Delete
Policy Set and Update Policy Set Definition, which "Overrides the
definition", every rule included. `SKILL.md` §6 sends that update to the
portal, since the definition schema has no `WorkspaceSettingsEditing`
and a set's rules of that policy could be lost. It sends external data
sharing rules there too, as the rule calls' `PolicyType` omits
`ExternalDataSharing` (both read 2026-12-17).

Delete Policy Set is `DELETE /v1/workspaces/{ws}/policySets/{id}`, asking
**write** on the set and `Item.ReadWrite.All`. Its page names no scope
administrator and says nothing of an active set, and its one error of its
own is `ItemNotFound` ([reference](https://learn.microsoft.com/rest/api/fabric/policyset/items/delete-policy-set),
read 2026-12-17), so whether deleting an active set ends its scope's
enforcement is undocumented and unmeasured. `SKILL.md` §6 gates it.

**Three things Learn leaves open** (read 2026-12-17). Report each as it
stands; a search that found nothing is no proof of absence:

- **Activating a `Tenant` set by REST.** Activate's page documents a
  body and a permission for `Capacity` alone, though its `ScopeType`
  enumeration lists `Tenant`. The [policies REST
  page](https://learn.microsoft.com/fabric/governance/fabric-policies-rest-api)
  names "Activate Policy Set (Tenant / Capacity)", a tenant's by a
  Fabric administrator, and the [workspace settings policy
  page](https://learn.microsoft.com/fabric/governance/fabric-policies-edit-workspace-settings)
  says activation supports `ScopeType: "Tenant"`. Neither shows the
  body, so don't guess one.
- **Reading the tenant's active set.** The policies REST page names
  "Read Active Policy Sets", and the one route found is the capacity's.
  List Policy Sets finds it only in a workspace the caller can view.
- **The Policy Evaluation API** is on the policies REST page, and in no
  reference page or REST spec path found.

**Where the reads stop short:**

- **No read documents all three policies.** The definition schema
  (1.0.0) lists `ExternalDataSharing` and `ItemCreation`, and the rules
  API's `PolicyType` lists `ItemCreation` and `WorkspaceSettingsEditing`
  (read 2026-12-17; that policy's effect on Admins is `security`'s). A
  read may return a policy its own list omits, but one neither listed
  nor returned is unread, not rule-less.
- **Tenant-wide discovery is uncalled.** Admin List Items takes a
  `type` filter, and the admin items API's `ItemType` enum lists
  `PolicySet` (Learn, read 2026-11-05), but no call has confirmed the
  route returns policy sets; its item object carries no `properties`
  either way.
- **The audit operation list** names `ReadActiveFabricPolicy`,
  `ReadFabricPolicyRules`, `UpdatedFabricPolicyRules` and
  `DeactivatedPolicySet`. The operation recording a policy's decision
  was not drilled.

## What has no write API at all

Confirmed on 2026-09-11:

- **Endorsement** — promoted, certified, master data. No REST field
  anywhere; `UpdateItemRequest` carries only `displayName` and
  `description`.
- **DLP policies** — "You define a DLP policy in the data loss
  prevention section of the Microsoft Purview portal."
- **Item ownership** — "Currently, there's no API support for changing
  ownership of Fabric items", and takeover does not work as a service
  principal. A Lakehouse and an Eventstream not sourced from Azure or
  Fabric Events are the exception: their owner is the associated
  identity, which the Associate Identity row moves to its caller
  ([Manage identities associated with Fabric items (beta)](https://learn.microsoft.com/rest/api/fabric/articles/item-management/associate-item-identity),
  read 2026-12-15). Mirrored Cosmos DB, SQL DB, SQL MI, Snowflake and
  mirrored databases don't support ownership change at all.
- **A tenant-admin item delete route** — none appears in any admin
  operations listing checked. Absence in the docs, not a tested 404.
