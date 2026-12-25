---
name: catalog-governance
description: "Audit and remediate Microsoft Fabric governance posture through the REST APIs — what the OneLake catalog Govern tab reports, done by API. Covers domains and subdomains, workspace-to-domain and workspace-to-capacity assignment, domain roles, sensitivity-label coverage and bulkSetLabels, tags, description and endorsement coverage, item ownership, and which Fabric policy set is active and what it allows (preview), split by caller tier: Fabric administrator (/v1/admin/*, scanner API) versus data owner (Core API plus workspace, domain or capacity roles). Use when asked to audit governance, find unlabeled, undescribed or unendorsed items or workspaces with no domain, bulk-assign workspaces to a domain, change labels in bulk, or say who can fix a finding. Gates every irreversible write and names the fixes that have no API. For catalog search use rest-api (fab find); for workspace roles and OneLake security use security."
model: inherit
# effort: max   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Governing the Fabric estate

The OneLake catalog's **Govern** tab reports a tenant's governance
posture across three areas — *Manage your data estate*, *Protect, secure
& comply*, and *Discover, trust, and reuse*. It also hosts governance
experiences, **Policies** (preview) among them (§3, *Policy sets*),
and administrative ones
— capacities, workspaces, tenant settings, Azure connections, workloads
and more — each shown as far as the viewer's admin role allows (Learn,
2026-10-06). Govern itself went generally available in September 2026,
rolling out by region, with the Admin portal standing in where it has
not arrived; What's New keeps its February 2025 preview row too (Learn,
2026-10-13). This skill does the same work through the REST APIs, where
it can be counted, scheduled and fixed in bulk.

The output is **findings**, not a rewrite. Do not write to a tenant
unless asked separately, and then only through §6.

Four neighbours own the adjacent ground:

- **Catalog search** — finding an item across workspaces — is the
  Explore tab. That is `fab find` and `POST /v1/catalog/search`, both
  `rest-api`'s.
- **Access** — workspace roles, item permissions, OneLake security, and
  the shape of the `sensitivityLabel` field including resolving its GUID
  through Graph — is `security`. This skill measures label
  *coverage*; that one explains what a label does.
- **REST mechanics** — long-running operations, `continuationToken`
  pagination, `Retry-After` and 429 handling — is `rest-api`.
- **Curating item metadata**, and Microsoft's own take on this ground,
  is the Govern Skills the Fabric Updates Blog announced on 2026-10-28,
  in [microsoft/skills-for-fabric](https://github.com/microsoft/skills-for-fabric)
  (MIT). There `onelake-catalog-cli` (read at v0.3.20, 2026-11-02) runs
  the same tier-by-action grid as this skill, and adds a curate mode:
  an owner's item descriptions, display names and tags, and table and
  column descriptions through the OneLake table API. This skill keeps
  its own ground and vendors none of it.

Everything below was drilled from Microsoft Learn on 2026-09-11, bar
the *Policy sets* material (2026-11-02, 2026-12-17), and
**none of it has been exercised against a tenant from this machine**,
bar the calls `references/endpoints.md` dates, 2026-12-15 to 2026-12-23.
Treat it as first-party documentation, not as verified practice.
Past it, its `references/`, then Learn, by `microsoft-learn-mcp`
(`microsoft_docs_search`, then `microsoft_docs_fetch`), or with no server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read 2026-11-07). A live page
that contradicts a line here wins: say so, act on the page, and route
the fix by `capture-learning`, bar a dated measured line that names the
page it overrules and the call that measured it, which a page changed since
its date sends back to re-measure. An observed claim is cited or marked
pending a doc check, and stands, marked observed, only where no page covers
it.

## 1. Establish the caller's tier before anything else

**Tier is the API surface the caller can reach, not their job title.**
Getting this wrong wastes a whole audit: the endpoints that answer
"across the tenant" refuse everyone who is not a Fabric administrator,
and no amount of retrying changes that.

| Tier | Surface | Scope |
| --- | --- | --- |
| **Fabric administrator** | `/v1/admin/*`, Power BI admin (scanner, activity events) | The whole tenant |
| **Data owner** | Core API (`/v1/workspaces`, `/v1/items`, `/v1/domains`), Power BI per-item | Only objects the caller holds a role on |

A **domain admin, capacity admin or workspace admin who is not also a
Fabric administrator is a data owner here.** The admin endpoints say so
in as many words — "The caller must be a Fabric administrator" — and
answer `InsufficientPrivileges`, "The caller doesn't have permissions to
call the API", to everyone else.

**A 403 is the answer, not an obstacle.** Report the tier boundary and
route the finding to someone who can act (§7). Never go around it by
trying the same read through another surface.

### The domain-admin gap — say this up front

A domain admin who is not a Fabric administrator **has no API that
returns their domain's posture.** `GET /v1/admin/domains/{id}/workspaces`
requires the Fabric administrator role, and the Core API has no
equivalent: `GET /v1/domains` lists domains with only `id`,
`displayName`, `description` and `parentDomainId` — no membership, and
not even the `defaultLabelId` the admin version carries.

So a data-owner audit covers **workspaces the caller can reach**, never
"my whole domain". State that limitation before running it, rather than
producing a number that quietly means something narrower than asked.

### Service principals are a separate gate

- Admin reads and most admin writes accept a service principal or
  managed identity, but only once a tenant admin enables it. There are
  **two independent switches** — one for read-only admin APIs, one for
  the admin APIs used for updates — each limited to a named security
  group.
- **Bulk label writes reject them outright.** `bulkSetLabels` and
  `bulkRemoveLabels` support `User` only; a service principal cannot set
  a sensitivity label at all (§6).
- Item ownership takeover likewise "doesn't cover ownership takeover as
  a service principal". Associate Identity does make a principal that
  calls it the owner, which §6's gate keeps off a Lakehouse.

### `fab` reaches the admin tier, not the data-owner one

The Fabric CLI's domain verbs — `ls`, `get`, `mkdir`, `rm`, `set`,
`assign`, `unassign` against `.domains` — and **every** `fab label`
command require tenant-level Fabric Administrator privileges, per the
CLI's own docs. `fab label` also reads label names from a local JSON
file registered with `config set local_definition_labels`.

A data owner assigning their own workspace to a domain therefore cannot
use `fab assign .domains/...`, even though the Core API would allow it.
Use the REST passthrough instead:

```bash
fab api -X post "workspaces/$WS_ID/assignToDomain" -i '{"domainId":"<id>"}'
```

See `rest-api` for `fab` syntax and token audiences: its
`references/cli.md` and `references/auth.md`.

## 2. Audit before you remediate

Establish the current state first, in the caller's own tier. An audit
mode does not write, even when asked mid-run: if the answer to a finding
is a write, say so, switch deliberately, and apply §6's gate. Do not
improvise a write inside an audit.

## 3. What to measure, and where it actually comes from

The trap in this whole skill, stated once:

**`GET /v1/admin/items` carries no sensitivity label, no endorsement and
no domain.** Its item object is `id`, `type`, `name`, `description`,
`state`, `lastUpdatedDate`, `workspaceId`, `capacityId`,
`creatorPrincipal`, `defaultIdentity`, `tags` and `folderId` — nothing
else. An "unlabeled items" count taken from it is not a finding; it is
the API's silence. Labels and endorsement come from the **Power BI
scanner API**, or per item from Core `sensitivityLabel`.

| Area | Check | Fabric admin source | Data owner source |
| --- | --- | --- | --- |
| Estate | Workspaces with no domain | Admin List Workspaces — `domainId` omitted when unassigned | Core List Workspaces (`?roles=Admin`) — `domainId` is in the schema |
| Estate | Domains without admins; contributor scope | Admin List Domains + role assignments | none — see the gap in §1 |
| Estate | Capacity assignment, state, region | Admin capacities; `capacityId` per workspace | Core List Capacities — only capacities the caller administers or contributes to |
| Protect | Unlabeled items | Scanner `sensitivityLabel.labelId` (GUID only) | Core items' `sensitivityLabel` (see `security`) |
| Protect | DLP coverage | Govern tab report only — no API drilled | none |
| Protect | Active policy set per scope (preview) | no admin route found; the Core reads, given their roles | Core Get Active For Capacity, as that capacity's admin; for any other capacity, and the tenant, Core List Policy Sets per workspace — see *Policy sets* below |
| Access | Item-level sharing: who holds `Reshare`, `Write` or `ReadAll` on an item | Admin List Item Access Details, one call per item (Preview) | not drilled |
| Trust | Missing descriptions | Admin List Items `description` | Core List Items |
| Trust | Endorsement coverage | Scanner `endorsementDetails` — absent on dashboards, which cannot be endorsed | not drilled |
| Trust | Tag coverage | Admin List Items `tags` | Core List Tags + per-item tags |
| Trust | Staleness | `lastUpdatedDate`; activity events | Job instances; refresh history |
| Trust | Ownership | Admin List Items: `defaultIdentity` on a Lakehouse, `creatorPrincipal` on other types; a SQL analytics endpoint or an Eventstream unresolved — *Who owns an item* below | Core Get Item `?include=defaultIdentity` on each Lakehouse Core List Items lists, and on each Eventstream whose definition shows no events source; for a SQL analytics endpoint, its Lakehouse's, paired by Get Lakehouse and reported as inferred; none for the rest, as no Core item object carries `creatorPrincipal` ([Get Item](https://learn.microsoft.com/rest/api/fabric/core/items/get-item), read 2026-12-15) |

Per-endpoint permissions, scopes, limits and response fields are in
[references/endpoints.md](references/endpoints.md). Read it before
writing any call.

### Who owns an item

**A Lakehouse's owner is its `defaultIdentity`, as is an Eventstream's
with no Azure or Fabric Events source, and a Lakehouse's SQL analytics
endpoint's is inferred from its Lakehouse's; every other type's is
documented as its `creatorPrincipal`. The bullets below say when to
report it as unresolved instead.** The
identity the two supported items associate "will appear as the owner of
the item in item settings" ([Manage identities associated with Fabric
items
(beta)](https://learn.microsoft.com/rest/api/fabric/articles/item-management/associate-item-identity),
read 2026-12-15), and a Lakehouse's `creatorPrincipal`, which Admin
List Items documents as "The item's owner", stayed its creator once its
owner moved (`references/endpoints.md`, Get Item). A `defaultIdentity`
on another type, as the List Items reference's sample shows on a
Notebook, is not documented as its owner (read 2026-12-15). Whether
`creatorPrincipal` follows a Take over, on any type, is unmeasured.

- **No bulk read has been seen to fill it.** Admin List Items documents
  the field, unmeasured. Core List Items, which that article says returns
  it with `include`, left it out for a Lakehouse in either spelling,
  `defaultIdentity` or `DefaultIdentity`, a minute from a Core Get Item
  that filled it (observed 2026-12-24). So read a Lakehouse's or such an
  Eventstream's by one Get Item each, Admin at 200/hour or Core, again
  after an owner move, whose own minute can read `null`
  (`references/endpoints.md`), and with none there, report it unresolved.
- **A SQL analytics endpoint's own Get Item has no `defaultIdentity`**
  (`references/endpoints.md`). A Lakehouse's endpoint moved with its
  Lakehouse (same): report its owner as the Lakehouse's, inferred, or
  as a split §6 reported named it. A data owner pairs the two by Get
  Lakehouse's `properties.sqlEndpointProperties.id`; no admin read does. Not
  every endpoint has a Lakehouse: a mirrored database makes its own ([Open
  mirroring](https://learn.microsoft.com/fabric/mirroring/open-mirroring),
  read 2026-12-15). Report the owner of an endpoint no read paired with
  a Lakehouse as unresolved, never its `creatorPrincipal`.
- **An Eventstream with an Azure or Fabric Events source** is outside
  associated identities, and no page read says which field names its
  owner, nor does any admin read show an Eventstream's sources: report
  its `defaultIdentity` as the owner only where its definition was read
  and showed no such source (§6's gate, step 1), and else the owner as
  unresolved.

### Policy sets (preview)

**A Fabric policy set allows or blocks user actions at tenant or
capacity scope, and only an active one does anything.** It is a
`PolicySet` item in a workspace on a Fabric capacity, and one set is
active per scope at most (Learn, 2026-11-02; the reads, 2026-12-17).
Audit which set is active for each scope, and what its rules allow:

- **A capacity's active set** (`references/endpoints.md`): Get Active For
  Capacity, as the capacity's admin, gives the set's `id` and `workspaceId`;
  a 404 may mean none active or a capacity unread: report it as either.
- **The tenant's, or a capacity's you don't administer**: List Policy
  Sets, per workspace, shows a Viewer each set's `scope` (`Tenant`, or
  `Capacity` with its `id`) and `status` (`Active` or `Inactive`). No
  read by scope was found for the tenant. For either, none `Active` in
  workspaces the caller can view, even as an admin, is no proof of none.
- **Rules**: List Policy Rules (beta) needs read on the set, Get Policy
  Set Definition (format `Beta`) read *and write*. Each rule is a
  `policy`, its `conditions` and an `Allow` effect. Neither read
  documents all three policies: report one it neither lists nor returned
  as unread, not as rule-less (`references/endpoints.md`).
- **Report the rules as an allow list.** Once a policy has rules, an
  action no rule matches is **denied**, so one narrow allow rule blocks
  everything else. Learn gives a policy with no rules its default, but
  the portal also lets an admin set one to *Blocked*, and neither read
  documents a field for that: call a rule-less policy's state
  unconfirmed, not the default.
- **Enforcement reaches only** the users the *Policies (preview)* tenant
  setting covers, less exceptions; the audit logs record each decision.

Learn also names a Policy Evaluation API, with no reference page found:
say so rather than guess a route. Activation and rule writes are §6's.

## 4. Reporting conventions

A governance statistic with no denominator is not evidence. Every
number this skill reports carries four things.

**The denominator, and what it excludes.** Admin List Items returns
**active items only**. Bulk domain assignment "excludes *My
workspaces*", so personal workspaces are outside any domain finding.
The Govern tab excludes subitems such as tables, cross-tenant and guest
scenarios, and third-party workload items from its charts, and is
unavailable when Private Link is on.

**Pagination completeness.** Follow `continuationToken` until it is
absent or null. Admin List Items returns at most 10,000 records per page
**in a fixed type order** — Fabric items, then Datamarts, Reports,
Dashboards, SemanticModels, Apps, Dataflows — so a walk that stops early
does not lose a random sample, it loses the Power BI types at the end of
that order. Say how many pages were read.

**Freshness, and which clock.** API reads are live. The Govern tab's
admin insights come from Admin Monitoring Storage, which "refreshes
automatically every day", so "there could be gaps between the data
reflected and the actual state". A data owner's insights refresh every
time the tab opens. An API count that disagrees with the portal by less
than a day is the expected behaviour, not a bug.

**Which population.** On the Govern tab a *data owner* means **items you
own**; a data-owner API audit is usually scoped by **workspace role**.
Those are different sets. Name the one you used.

Flag **Preview** surfaces in the report: admin List Items, Get Item,
List Item Access Details and List Workspace Access Details, and Catalog
Search are each documented as Preview and "not recommended for
production use".

Per finding: the evidence (endpoint and count), the consequence, the
recommended action, **which tier can perform it**, and the effort.

## 5. Throttling shapes the plan

Limits are per endpoint and differ by an order of magnitude, so a sweep
has to be planned rather than fired:

| Endpoint | Limit |
| --- | --- |
| Admin List Items | 10 per minute per tenant and caller identity type (user or service principal), service principals sharing it, **and** 200 per hour per tenant; each continuation page is a request ([reference](https://learn.microsoft.com/rest/api/fabric/admin/items/list-items), read 2026-12-03) |
| Admin Get Item, List Item Access Details / List Workspaces / activity events / capacities | 200 per hour |
| Admin List Domains, tenant settings, domain CRUD, role assignments, tag apply | 25 per minute |
| Domain workspace assignment (by IDs, capacities, principals) | 10 per minute |
| `bulkSetLabels` / `bulkRemoveLabels` | 25 per hour, 2,000 items each |
| Scanner `postWorkspaceInfo` | 500 per hour, 16 concurrent, 1–100 workspaces per call |

**List Item Access Details takes one call per item**, so 2,000 items
take ten hours at that limit: scope an access sweep to the workspaces or
item types at risk, never the whole tenant.

On top of each, a **per-identity unified quota in a fixed 60-second
window**; spend it all at the start of a window and nothing more
succeeds until the next one. A 429 has two distinct causes —
`RequestBlocked` (rate) and `CapacityLimitExceeded` (tenant capacity
overload) — which need different responses; honour `Retry-After` either
way (`rest-api`).

Scanner results **expire after 24 hours**, and `getModifiedWorkspaces`
accepts a `modifiedSince` between 30 minutes and 30 days ago. Neither
window is the activity-event one, which is a single UTC day per call
within the last 28 days.

## 6. Gates before irreversible writes

These sit here, in the always-loaded body, because a gate buried in a
reference file gets read and skipped. **Every row's gate must pass
before the call.**

| Write | Tier | Gate that fires first |
| --- | --- | --- |
| **Delete a domain** | admin | List subdomains (`parentDomainId`) and the assigned workspaces of the domain **and each subdomain**; name them and get explicit confirmation. The API documents no cascade block — only `DomainNotFound` and `UnknownError` — and Learn does not say what becomes of the workspaces. Do not tell the user they will simply be unassigned. |
| **Bulk-assign workspaces to a domain** | admin | Read every target's current `domainId` and present the reassignments before writing: assignment "will be overridden unless bulk reassignment is blocked by domain management tenant settings", and that setting is **enabled by default**. By-IDs is synchronous; by-capacities and by-principals are 202 + LRO. |
| **Assign or unassign one workspace** | data owner | A move is a reassignment: name the domain being left. Needs domain contributor **or** domain admin **and** workspace Admin; `InsufficientPermissionsToDomain` versus `InsufficientWorkspaceRole` tells you which is missing. Unassigning needs workspace Admin only. |
| **Remove a domain role assignment** | admin | Confirm the domain is not left without an admin, and name the principal. `EntireTenant` can only ever be a Contributor. Syncing role assignments to subdomains works for Contributors only. |
| **Delete a tag** | admin | Count the items carrying it first — deletion "is removed from all items where it was previously applied", with no undo. |
| **Bulk sensitivity-label change** | admin | Dry-run the exact item list with before and after labels, then confirm. **User only — no service principal or managed identity.** 25 requests/hour, 2,000 items each; the label must be in the caller's (or the delegated user's) label policy. The response is **per item**, not all-or-nothing: read every status, and treat `InsufficientUsageRights` and `FailedToGetUsageRights` as protected-label refusals rather than transient errors. The label also lands on linked autogenerated items, whose IDs are not returned. |
| **Write a tenant setting** | admin | Read the current value, show it beside the proposed one and get explicit confirmation: the blast radius is the tenant. Build the body from that read, `enabled`, `enabledSecurityGroups`, `excludedSecurityGroups`, each `delegateTo*` flag and `properties` as the setting holds them, and change only what was asked: a group list or delegation flag left out is cleared, and `enabled` sent alone turned a setting limited to one group on for the whole organization (observed 2026-12-23, az 2.90.0). Then read it back; it can take 15 minutes to reach everyone. `tenant-settings` holds the full gate, where the plugin carries it. Enabling domain-admin delegation for certification lets domain admins override *any* tenant-level certification setting, not only enable/disable as the checkbox implies. |
| **Assign a workspace to a capacity** | data owner | Moving one from another capacity cancels its jobs and needs a yes from the workspace's owner and from the receiving capacity's owner: read the `capacity` skill on moving a workspace first. Needs workspace Admin plus capacity contributor or admin. Returns **202** — do not report success from the 202; poll to a terminal state. Non-Power BI Fabric items cannot migrate across regions, and the target must be a Fabric, Fabric trial or Power BI Premium capacity. |
| **Associate an item identity** (beta) | data owner | **It moves the item's owner**: the identity set "will appear as the owner of the item in item settings" ([Manage identities associated with Fabric items (beta)](https://learn.microsoft.com/rest/api/fabric/articles/item-management/associate-item-identity), read 2026-12-15), as a Lakehouse's and its SQL endpoint's did (`references/endpoints.md`). It assigns the identity to the **caller** and nothing else. Run *Associate Identity's gate*, below, step by step. |
| **Activate, deactivate, replace or delete a policy set** (preview) | scope admin, with read on the set: Fabric administrator for `Tenant`, capacity admin for `Capacity`; to delete, write on the set, the reference naming no scope admin | Read the set's rules and those of the set active for that scope now, and show both, then get explicit confirmation naming the set and its scope before activating or deactivating: activating replaces the active set, and once it propagates, up to 15 minutes, a policy with rules denies every action no rule allows. **`allowReplace` defaults to false**, so Activate fails with `PolicySetActivationConflict` while another set is active: send `true` only after both sets' rules were shown and the replacement confirmed, never as a retry. Deactivating returns the scope to the system defaults. Git cannot activate. Activate documents a request body for `Capacity` alone, and Deactivate, whose body takes `Tenant` too, a permission for `Capacity` alone: take either for a `Tenant` set to the portal, and say why (`references/endpoints.md`). **Before deleting**, read the set's `status` and rules, and show both. **Never delete an `Active` set**: its scope's administrator deactivates it first, by this row. Say that Learn does not document what deleting an active one does. **Deleting a set cannot be undone**: policy sets are not a recoverable item type, and Fabric "irreversibly deletes" those ([Retention and recovery](https://learn.microsoft.com/fabric/admin/retention-recovery#supported-item-types), read 2026-12-17). Say so, and get explicit confirmation naming the set before the call. |
| **Create, update, replace or delete a policy rule** (beta) | write on the set, plus read to update; the reference names no scope admin | The rule calls list `ItemCreation` and `WorkspaceSettingsEditing` alone: take an external data sharing rule, and any update of the whole definition, to the portal, and say why (`references/endpoints.md`). Read the policy's rules now and show them beside the proposed ones, saying whether the set is active: on an active one the change is enforced within 15 minutes. A policy's first rule makes it an allow list. Deleting its last, or replacing them with none, ends that list: **say before the call** that it may reopen the action, in a state §3 calls unconfirmed. Replace Policy Rules By Policy overwrites **every** rule of that policy: send the full list to keep. Then get explicit confirmation naming the set and the policy before any of these calls. |
| **Create or update a domain** | admin | Send no `preview` parameter: the preview versions were removed in November 2026 (`references/endpoints.md`). `displayName` is capped at 40 characters and `description` at 256; a duplicate name returns `EntityConflict`. Update accepts only `displayName`, `description` and `defaultLabelId`. |

`assignmentMethod` on a label write defaults to `Standard`, which Learn
defines as "set by an automated process"; `Priviledged` (Learn's
spelling) means manual. Choose it deliberately — the two are treated
differently by default-label policies.

### Associate Identity's gate

**The new owner takes over every job the old one did**: a supported
item uses its associated identity "for all purposes that the owner was
previously used for, such as access to connections and more" ([Manage
identities associated with Fabric items
(beta)](https://learn.microsoft.com/rest/api/fabric/articles/item-management/associate-item-identity),
read 2026-12-15, *the identity article* below). So each step checks,
before the call, what the caller must hold once it owns the item; each
read it names is in `references/endpoints.md`.

1. **The item is in scope**: a Lakehouse, or an Eventstream with no
   Azure or Fabric Events source (the identity article). Read an
   Eventstream's source `type`s from its definition, and stop on one of
   the event groups [Introduction to Azure and Fabric
   events](https://learn.microsoft.com/fabric/real-time-hub/fabric-events-overview)
   names: Azure Blob Storage, workspace item, job, OneLake, capacity or
   anomaly detection events (read 2026-12-15).
2. **Name the current owner** beside the caller in the confirmation,
   from Core Get Item `?include=defaultIdentity`, or as unresolved where
   it carries none.
3. **On a Lakehouse, call as a user**, since a principal that calls
   makes itself the owner. [Troubleshoot OneLake security for SQL
   analytics endpoints](https://learn.microsoft.com/fabric/onelake/security/troubleshoot-onelake-security-for-sql-analytics-endpoints),
   *the troubleshooting page*, says "Security sync doesn't work when the
   lakehouse owner is a service principal" and, of delegated mode's
   shortcuts, "The owner can't be a service principal" (read
   2026-12-15); the identity article offers a principal as the owner,
   and one scratch run settled neither (`security`'s gotcha), so the
   gate takes the side no page faults. No page read bars a principal
   owning an Eventstream (2026-12-15), but a managed identity owner "may
   require the identity to be re-associated" once its credentials change
   (the identity article).
4. **The caller holds what the owner needs**: read and write on the
   item ([Associate Identity
   reference](https://learn.microsoft.com/rest/api/fabric/core/items/associate-identity(beta)),
   read 2026-12-15) and Write on every child (the identity article),
   and Admin, Member or Contributor on the workspace, which a Write
   share leaves out: on a Lakehouse, "otherwise, security isn't applied
   to the SQL analytics endpoint" (the troubleshooting page), and on an
   Eventstream as this gate's margin, since adding a destination needs
   Contributor there (the topology row, `references/endpoints.md`).
5. **The caller reaches what the item reads.** In delegated mode the
   owner needs Fabric Read on each shortcut's source and destination
   items (the troubleshooting page): check the caller's Read on each
   OneLake target List Shortcuts names, every page of it, and its access
   to each connection an external target or an Eventstream source
   names, and its Read on each item a source names by `itemId`, a need
   no page read states (2026-12-15). For each destination item an
   Eventstream's Get Eventstream Topology names, check the role its
   type's page states (`references/endpoints.md`); report one with none
   stated, and a shortcut target naming neither, as unchecked.
6. **Name the schedules that stay put.** Schedule ownership "is tracked
   separately from ownership of the Fabric item" ([job
   scheduler](https://learn.microsoft.com/fabric/fundamentals/job-scheduler#schedule-ownership-and-item-takeover),
   read 2026-12-15); the page says a Take over leaves them with their
   old owner and is silent on this call, so list them, by List Item
   Schedules per job type, in the confirmation as keeping their owner.
7. **Poll, then read every entry.** Poll a `202`'s `Location` to a
   terminal state, then read its `/result`, which a direct `200`
   returns as its body (the reference lists both); with no result,
   report the operation state's `status` and `error`, run step 9, call
   each child's owner unresolved, and stop. Each `assignmentStatus`
   entry has its own `status`; the reference's sample shows a `Failed`
   child beside a `Succeeded` parent. The call stops at the first child
   that fails, so a child missing from the list was never tried:
   compare with the children expected, its endpoint by Get Lakehouse.
8. **Fix a failure before calling again.** The one documented
   `errorInfo` code, `AssignmentFailed`, is "due to insufficient
   permissions" (the reference), which a bare retry repeats. Fix the
   caller's permission on that child, call once more on the parent, then
   report each item's owner as it stands, a split included.
9. **Verify on the parent** by Core Get Item `?include=defaultIdentity`,
   which names the caller once it moved; the endpoint's own Get Item
   carries no `defaultIdentity`.

## 7. When there is no write API, route it to a person

Do not promise a remediation that has no API, and do not invent one.
Produce a named route instead.

- **Endorsement** — promoted, certified, master data — has **no REST
  write**. `UpdateItemRequest` accepts only `displayName` and
  `description`. Anyone with write permission on an item can promote it
  in the portal; only users a Fabric admin has specified can certify,
  and that field "accepts security groups only. You can't enter named
  users". Certification and master data must be enabled tenant-wide
  first, and enablement can be delegated per domain. So the route is:
  the certifier security group for that domain.
- **DLP policies** are defined in the Microsoft Purview portal. Route to
  the Purview compliance owner.
- **Item ownership** — "Currently, there's no API support for changing
  ownership of Fabric items", bar a Lakehouse and an Eventstream with
  no Azure or Fabric Events source (below). Takeover is a portal
  action by someone
  with read and write permission, it cascades to child items and cannot
  be done on a child directly. It leaves existing schedules with their
  old owner and authentication context, and a successful on-demand run
  does not show a schedule will run, so review schedules separately
  ([Schedule ownership and item
  takeover](https://learn.microsoft.com/fabric/fundamentals/job-scheduler#schedule-ownership-and-item-takeover)).
  Mirrored databases cannot change ownership at all — a broken one must
  be recreated. Semantic models, reports, dataflows and warehouses keep
  their own separate mechanisms. Route to the item's `creatorPrincipal`,
  or to a workspace admin, but never to a `creatorPrincipal` that is a
  service principal, as takeover does not cover one (§1): on the
  Lakehouse measured, one read as `type` `User` with a null
  `userPrincipalName` (`references/endpoints.md`, Get Item), so treat
  such a `creatorPrincipal` as unconfirmed, not as a person.
  **A Lakehouse, and an Eventstream with no Azure or Fabric Events
  source, have an API**: Associate Identity (§6) makes its caller the
  owner. Route their change to a holder of the workspace's Admin, Member
  or Contributor role who can pass §6's gate, as a user for a Lakehouse,
  and name the current owner from `defaultIdentity`, not
  `creatorPrincipal` (§3, *Who owns an item*).
- **A domain's default sensitivity label** can be set by a domain admin
  only through the portal, behind the "Domain admins can set default
  sensitivity labels for their domains (preview)" tenant setting; the
  `defaultLabelId` write on the domain object needs a Fabric admin. And
  it is **not retroactive**: it applies when a new item is created and
  saved, or when an existing *unlabeled* item is updated and saved. It
  never overrides a manually applied label, and it does not work with
  deployment pipelines or Git integration. A default label therefore
  stops the backlog growing; it does not clear it.

## 8. Constraints and false negatives

- **Admin List Items' silence is not evidence** (§3). This is the most
  likely way this skill produces a confidently wrong number.
- **A sensitivity label comes back as a GUID only.** Resolve names
  separately — `security`.
- **Refresh history needs Write on the semantic model**, so a Viewer's
  403 means "cannot see", not "never refreshed". OneDrive refresh
  history is never returned. Shared capacity allows eight scheduled or
  API-triggered refreshes a day; manual portal refreshes don't count
  toward it.
- **Job history caps at 100 recently completed runs per item**, so
  "inactive" derived from it is bounded by that ceiling.
- **A newly applied tag takes hours to appear** in the icon and in
  search, so an immediate read-back that shows nothing is not a failed
  write. Tags cap at 10 per item and 10 per workspace, counted
  independently, and 10,000 per tenant. Moving a workspace to another
  domain keeps its domain-level tags applied, but they may not be
  re-appliable there once removed.
- **A Catalog Search item entry carries no label, endorsement or
  refresh state.** It has `id`, `type`, `displayName`, `description`,
  `catalogEntryType` and a `hierarchy` of `workspace`, plus
  `workspaceApp` on a report or dashboard distributed through an app,
  and a search mixes `Workspace`, workspace-app and `Object` (table)
  entries in with items. It returns only what the caller can read, so it
  gives no coverage statistic and no inventory count: take item counts
  from Admin List Items or List Items. Its reference no longer lists
  excluded item types, and its `ItemType` enum lists `Dashboard` and
  `Dataflow`, but no call here has shown a search returning either
  (Catalog Search reference, read 2026-12-15).
  The workspace-app entries are documented only in Learn's catalog
  overview, as is `hierarchy.workspaceApp`; the reference's
  `CatalogEntryType` has no app value
  ([overview](https://learn.microsoft.com/rest/api/fabric/articles/onelakecatalog/overview), read 2026-12-15).
  Table entries come from `Lakehouse`, `SemanticModel` and
  `MirroredDatabase` items, and one "is also returned when the search
  text matches one of its column names or descriptions". They "carry no
  endorsement or sensitivity label; governance metadata belongs to the
  owning item" (Catalog Search reference, read 2026-12-15).
- **Domain assignment is not access.** Assigning a workspace to a domain
  "doesn't affect item visibility or accessibility"; access is workspace
  role plus item permissions. All tenant users can see all domains.
- **Nothing here was measured against a tenant** (2026-09-11), bar the
  calls `references/endpoints.md` dates, 2026-12-15 to 2026-12-23. Where a
  behaviour matters and Learn is silent — what a deleted domain does to
  its workspaces, for one — say it is undocumented rather than
  predicting it.
