# Platform: region, recovery, network, workspaces, capacities, logs

Questions 1 to 5 and 11 of the skill's list. Learn's pages, read on
2026-12-23. Derived lines are marked.

## 1. Region

**Settle it before the first capacity.** Two regions are in play:

- **The home region**, where the tenant was created: the first user's
  billing address. Some metadata stays there wherever the capacities are:
  permissions, model credentials, report tile queries
  ([Multi-Geo](https://learn.microsoft.com/fabric/admin/service-admin-premium-multi-geo)).
  Anyone can read it in the portal: **?**, **About Microsoft Fabric**,
  *Your data is stored in*.
- **Each capacity's region**, chosen when it is created and fixed after.
  Its workspaces' data and compute sit there.

| Undoing | What it takes |
| --- | --- |
| The home region | A support request. The remap deletes all data and metadata in the tenant; the customer backs up and restores ([tenant move](https://learn.microsoft.com/power-bi/support/service-admin-region-move)) |
| A workspace's region | Delete every item outside a short Power BI list, move, recreate them ([reassignment](https://learn.microsoft.com/fabric/admin/portal-workspace-capacity-reassignment)). A large-format model does not survive the move |

**Pick**: the region nearest the sources and readers that residency allows,
the home region where it qualifies. Check three things first:

- It has a paired region that supports Fabric, or § 2's switch is absent.
  Check the home region's pair as well: § 2 says what lacking one costs.
- The items planned are available there
  ([regions](https://learn.microsoft.com/fabric/admin/region-availability)).
- One region holds a model and its source: a Direct Lake model cannot be
  created in another region than its lakehouse's
  ([Direct Lake](https://learn.microsoft.com/fabric/fundamentals/direct-lake-overview)).

## 2. Recovery

**Ask for the two numbers first**, the data that may be lost and the time
it may be out. Without them there is nothing to design to, and the finding
is that nobody has decided.

What happens by default, and with the capacity's disaster recovery switch
on ([reliability](https://learn.microsoft.com/azure/reliability/reliability-fabric),
[per item](https://learn.microsoft.com/fabric/security/experience-specific-guidance)):

| What | Switch off | Switch on |
| --- | --- | --- |
| Zone failure, in a region with zones | Fabric rebalances; some jobs need a rerun | The same |
| Lakehouse and warehouse data | No copy in another region | Copied to the paired region, asynchronously: recent writes can be lost |
| Reports and models | Readable, not refreshable, where the region is paired | The same |
| KQL database data | Not covered | **Not covered**: the switch reaches OneLake data only |
| Notebooks, Activator rules | From git, or gone | The same |

- **The switch** is per capacity, a capacity admin's, and cannot be changed
  again for 30 days. It bills extra storage and operations.
- **After a failover the items don't open.** The data is reachable through
  OneLake's APIs, and the customer creates a capacity, workspaces and items
  elsewhere and copies it in. So the switch protects data, not uptime.
- **A home region with no paired region weakens recovery everywhere**: in
  a disaster there, using any capacity "might be compromised, even if the
  data within those capacities is replicated", since the core service is
  tied to the home region (reliability, read 2026-12-23).
- **An eventhouse needs a second one in another region**, on its own
  capacity, with the same tables, mappings and policies, fed at the same
  time. If the source can be replayed, or the events are also landed in a
  lakehouse the switch covers, rebuilding may be enough (derived): ask how
  long the source keeps its data.
- **The switch carries data, not definitions.** Outside Power BI, an item
  whose definition is not in git is rebuilt by hand, so git for each
  production workspace's items is the first recovery step to take
  (derived).

**Pick**: git for everything; the switch where losing OneLake data would
cost more than its storage; a second eventhouse only against a stated
recovery time.

## 3. Network

Five controls, in two scopes. Each needs a requirement, not a mood:

| Control | What it does | Before turning it on |
| --- | --- | --- |
| Conditional Access | Limits who signs in, from where and on what | Tenant-wide. Needs Entra ID P1. Covers Fabric and its related Azure services together |
| Workspace IP firewall rules (preview) | Lets one workspace be reached only from listed public IP addresses | Any capacity, a trial too. The rules act only once public access is blocked, below. Power BI, Copilot and OneLake security are not supported |
| Workspace outbound access protection | Blocks a workspace from reaching anything not allowed | Needs an F SKU, no trial. **Cannot be turned on while the workspace holds an unsupported item type**, and then none can be added |
| Workspace private link with public access blocked | Takes one workspace off the public internet and leaves the rest open | Needs an F SKU, no trial. **Refused while the workspace holds a semantic model or another unsupported item, or sits in a deployment pipeline**. Its effect on workspace monitoring is unsettled, below |
| Tenant private links with public access blocked | Takes all of Fabric off the public internet | Tenant-wide, on-premises data gateways no longer register, and several features stop |

Pages: [inbound](https://learn.microsoft.com/fabric/security/protect-inbound-traffic),
[outbound](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview),
[IP firewall](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-overview),
[workspace private links](https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-support),
[tenant private links](https://learn.microsoft.com/fabric/security/security-private-links-overview)
(the two workspace-level inbound pages read 2026-12-23).

- **Ask before the item types are chosen**: each workspace-level control
  has its own list of supported items, a constraint on questions 6 to 10.
  Blocking public access to a workspace puts its reports' models in
  another one.
- **IP rules rest on the same block as a workspace private link.** They
  "are only enforced if" inbound `defaultAction` is `Deny`
  ([Set Firewall Rules](https://learn.microsoft.com/rest/api/fabric/core/workspaces/set-firewall-rules)),
  and a workspace holding a semantic model or sitting in a deployment
  pipeline can't be set to `Deny`: so expect the rules to be out of reach
  there too (derived from the two pages, not run). That page and the
  [admin portal's](https://learn.microsoft.com/fabric/admin/service-admin-portal-advanced-networking)
  call the rules a preview, which their overview does not (all read
  2026-12-23).
- **Learn disagrees with itself on monitoring behind a workspace private
  link**: the private link page says workspace monitoring "isn't
  currently supported", and the newer monitoring page (§ 6) that it
  "supports Private Links", all but the legacy version. Try it on a test
  workspace before a design counts on both (both read 2026-12-23).
- **A workspace admin may be barred from all three workspace-level
  controls**: a tenant setting allows each. The ones for blocking public
  access ([inbound settings](https://learn.microsoft.com/fabric/security/security-workspace-enable-inbound-access-protection))
  and for outbound protection
  ([outbound setting](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-tenant-setting))
  are off by default. The IP rules' own is on, though the block they rest
  on may need the first (derived; all read 2026-12-23).
- **The API call that sets either block overwrites the whole policy**, and
  a direction left out goes back to `Allow`: read the policy first and
  send both ([Set Network Communication Policy](https://learn.microsoft.com/rest/api/fabric/core/workspaces/set-network-communication-policy)).
  A private link's block and outbound protection on one workspace take
  that call, since the portal can't turn on both (the private link page;
  both read 2026-12-23).
- **A private source is a different question** from a closed Fabric. For a
  source behind a firewall, a gateway or a managed private endpoint is
  enough; the
  [security scenario page](https://learn.microsoft.com/fabric/security/security-scenario)
  maps each case to its tool.
- **Customer-managed keys** are a workspace setting. Ask only where a
  policy asks for them.

**Pick**: Conditional Access, unless a written policy asks for more. Where
the policy covers some workspaces only, take a workspace-level control
before a tenant-wide one: for who may reach in, the private link, as the IP
rules are a preview; for what may leave, outbound access protection.

## 4. Workspaces

A workspace is where roles, git connection, capacity and release are set,
so it is the unit of all four
([patterns](https://learn.microsoft.com/azure/architecture/data-guide/technology-choices/fabric-deployment-patterns)).
It holds at most 1,000 items.

**Start with one per stage**: development, test, production. Two can do
for "simpler content that's not critical for the organization"
([planning](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-content-lifecycle-management-develop-manage));
a single workspace for everything has no stage before production. Add
another only for one of these:

- **Readers** who may not see the rest, and an item permission or a
  security rule would not do.
- **Builders** of another team, with their own releases.
- **Data of its own**: a domain with its own sources and its own owner.
- **A capacity or region** of its own, from § 1 or § 5.
- **A network rule** only part of the estate can live under, from § 3.

What does not earn one: an item type, a medallion layer by itself, or a
project with an end date. Each extra workspace is multiplied by the number
of stages, and every reference that crosses it needs a value per stage
(derived).

**Folding two together is as costly as splitting** (derived): items
redeployed, data reloaded, shortcuts and report bindings re-pointed. So a
split made in doubt is not cheaply taken back: when unsure, start with
fewer.

Domains group workspaces for finding and governing them, and assigning one
[changes no access](https://learn.microsoft.com/fabric/governance/domains):
`catalog-governance`.

## 5. Capacities

**The question is whose load may slow whose.** What size and at what cost
is the `capacity` skill's, which also weighs one capacity against several.

| Layout | Fits | Gives up |
| --- | --- | --- |
| All stages share one | A small team, production with no deadline and no readers who notice | A heavy test slows production; a test shows that a change works, not how fast or how it recovers |
| Development and test share, production alone | Production has a time to finish by, or readers who notice | A second bill |
| One per team or domain | Each pays its own way, or a region differs | Idle hours are not shared |

One Learn page recommends a capacity for each stage and another offers the
first two rows: the skill's § 5 says what decides.

**Sharing is sound when it is decided, with its trigger.** Record what
would end it, such as readers' queries throttled, and where that would be
seen. This is the cheapest of the early choices to change: within a
region, moving a workspace cancels its running jobs and keeps its items.

A real-time or orchestration loop that never stops is a constant load
beside everyone's peaks (derived): count it before sharing.

## 6. What is logged, and for how long

**Nothing is kept for long by default**, so the question is how far back
someone will need to look:

| Record | Kept | Page |
| --- | --- | --- |
| Activity log | 30 days | [operations](https://learn.microsoft.com/azure/well-architected/microsoft-fabric/operational-excellence) |
| Capacity Metrics app | 14 days | the same |
| Workspace monitoring (preview) | 30 days, and can be changed | [monitoring](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview) |

- Workspace monitoring runs on the capacity and is set per workspace. Its
  logs can hold values passed to items, so decide who reads them.
- **Decide who hears of a failed load**, and how, before the first
  production run. A log nobody is told about is found by a reader of a
  stale report.
- Turning it on, its tables and its access: `rti-items`, with the calls in
  `rest-api`.

**Pick**: a named person told of each failed production load, and nothing
kept past these defaults until someone says how far back they will need to
look.
