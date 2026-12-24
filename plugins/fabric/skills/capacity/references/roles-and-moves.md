# Roles, moving a workspace, creating and deleting a capacity

Links were read 2026-12-22, and nothing here was run in a tenant.

## 1. Who can do what

**Fabric roles and Azure roles are independent, and an F SKU often needs
one of each**
([capacities in the OneLake catalog](https://learn.microsoft.com/fabric/governance/onelake-catalog-capacities)):
being a capacity admin does not let someone pause, and Contributor on the
Azure resource does not let them set overage.

| To do this to an F SKU | Fabric role | Azure permission on it |
| --- | --- | --- |
| Overage, surge protection, on-demand billing, notifications, add admins or contributors | Capacity admin | None |
| Assign a workspace | Capacity contributor or admin, and Admin of the workspace; or Fabric administrator | None |
| Pause, resume | None named | `Microsoft.Fabric/capacities/` `read`, `write`, `suspend/action`, `resume/action` |
| Scale | Capacity admin | The same four |
| Create | Fabric administrator, by two pages of three (§ 4) | Permission to create the resource, and CU quota |
| Delete | Fabric administrator | `Microsoft.Fabric/capacities/delete` |
| See usage | Capacity admin installs the metrics app, then shares it | None |

- **Contributor on a capacity is not a small grant**: any workspace admin
  holding it can bring their load. *Contributor permissions* takes the
  whole organization or named users and groups: name them. On a trial,
  everyone in the tenant has it until someone narrows it.
- A guest (B2B) user cannot be a capacity admin. Name at least two who can,
  and give one of them the Azure actions, or nobody can pause it in an
  incident.
- To bill one group's Copilot use to one capacity, make it a Copilot
  capacity: F2 or larger, in the tenant's home region
  ([Copilot capacity](https://learn.microsoft.com/fabric/enterprise/fabric-copilot-capacity)).

## 2. Move a workspace to another capacity

**A move cancels all jobs related to the workspace's items**
([reassignment](https://learn.microsoft.com/fabric/admin/portal-workspace-capacity-reassignment)),
so pick a quiet hour, and first get two yeses: the workspace's owner's, for
its jobs, and the receiving capacity's owner's, for the load it takes on.
The call, `assignToCapacity`, and its progress check are `rest-api`'s;
which workspaces sit where, across a tenant, is `catalog-governance`'s.

1. **Same region?** Most Fabric item types cannot change region: they must
   be deleted first, and only a short list of Power BI types move. Dataflow
   Gen2 leaves hidden staging items that block it too.
2. **Room on the target?** Its own limits by SKU apply on arrival, such as
   the largest semantic model.
3. **Who?** An F capacity's admin must also be Admin of the workspace. A
   Fabric administrator can move any.
4. **Leave both capacities running, unpaused and unscaled, throughout.**
5. **Check that every item followed.** The workspace can read as moved with
   items still on the old capacity, behind a warning banner whose *View
   details* names them. Retry the move, and until none is left, neither
   pause nor delete the old one: those items go offline with it.

A workspace with Private Link or customer-managed keys can fail to move:
the page has the steps for each.

## 3. Delete a capacity

**Move its workspaces off first.** Deleting soft-deletes every item in them
that is not Power BI's: still listed, but not to be opened. Assigning the
workspace to another capacity in the **same region** restores them, for
7 days, or 14 for a trial capacity
([capacity settings](https://learn.microsoft.com/fabric/admin/capacity-settings)).
A trial that runs out does the same to its items after 60 days, so move its
workspaces to a paid capacity before then
([trial](https://learn.microsoft.com/fabric/fundamentals/fabric-trial)).

A reservation outlives the capacity it was bought for: use it on another in
the region, or ask for a refund.

## 4. Where the pages disagree

- **Creating**: the capacity settings page and the OneLake catalog's ask
  for a Fabric administrator. The
  [buying page](https://learn.microsoft.com/fabric/enterprise/buy-capacity)
  lists Azure permissions, and no Fabric admin role.
- **Scaling**: the scale page asks for a capacity admin with the four Azure
  actions. The Monitor hub page says "Azure subscription owner
  permissions", and the Spark one "Only Azure administrators". Try the four
  actions first: they are the narrowest, on the page about scaling.
- **Renaming**: an F SKU cannot be renamed, says the OneLake catalog page.
  The capacity events page says "The capacity name can be changed without
  impacting the capacity ID", naming no kind. Choose the name with care.
