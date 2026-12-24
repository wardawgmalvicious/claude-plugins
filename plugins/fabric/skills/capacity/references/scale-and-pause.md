# Scale, pause and resume: what each bills and stops

Learn has the portal steps ([scale](https://learn.microsoft.com/fabric/enterprise/scale-capacity),
[pause and resume](https://learn.microsoft.com/fabric/enterprise/pause-resume)).
This file holds what each does to the bill, to running work and to
mirroring, whether a nightly pause pays, and the calls. Links were read
2026-12-22, and nothing here was run on a capacity.

**Each one bills or stops someone's work: get the capacity owner's yes
first**, and name what it will do from this table.

| Action | The bill | Work |
| --- | --- | --- |
| Scale up | The larger SKU, by the second | Can be delayed; Learn names no cancelled job unless the resize crosses the line below |
| Scale down | The smaller SKU, but nothing off a reservation above it; overage, where on, can charge | Can start throttling, if the use already spread ahead does not fit |
| Scale across F256 and F512, either way | As above | Can interrupt the capacity and cancel running jobs: rerun them |
| Pause | Compute stops; the debt and all use still spread ahead are billed at once; storage goes on | All content goes offline, on-demand categories included |
| Resume | Compute starts again | Starts with no use ahead; some mirroring stays stopped (§ 3) |

Resizing often is Learn's own warning: "operations already in progress
might be delayed or otherwise affected".

## 1. Does pausing overnight pay?

**Only where the hours paused outlast the background use already
committed, and nobody needs the content.** A pause bills that use at once,
where a running capacity would have paid it off from its idle hours:

```text
saved, in CU-hours  = hours paused x the SKU's CUs
billed, in CU-hours = Background rejection % x 24 x the SKU's CUs
break-even, hours   = Background rejection % x 24
```

Take *Background rejection %* at the moment of the pause, as a fraction. At
25%, the first six hours of a pause save nothing. This is derived from what
the percentage means, not on Learn, and takes both sides at one rate: the
pause page names none for the settlement, and the growth guide says it
goes "through pay-as-you-go charges"
([growth guide](https://learn.microsoft.com/fabric/enterprise/capacity-planning-manage-capacity-growth-governance)).

- **A reserved capacity saves nothing on its reserved CUs**: an unused
  reservation hour is lost
  ([reservations](https://learn.microsoft.com/azure/cost-management-billing/reservations/fabric-capacity)).
- **Run the nightly jobs early in the paid hours, not just before the
  pause.** A background run is spread over the 24 hours after it, so one
  that ends at the pause is billed almost whole, on top of the SKU.
- **What stops is everything on the capacity**: reports, scheduled
  refreshes and pipelines, streams and alert rules, and mirroring. Ask who
  reads in another time zone, and what runs at night.
- Mirrored storage loses its free allowance while paused
  ([mirroring](https://learn.microsoft.com/fabric/mirroring/overview)).

A smaller SKU overnight is the gentler choice where something must stay
online, though Learn advises against frequent resizes.

## 2. Before a scale down

- **Does the use already spread ahead fit?** Multiply *Background rejection
  %* by the old size over the new: an F128 under 40% is under 80% on an F64
  ([growth guide](https://learn.microsoft.com/fabric/enterprise/capacity-planning-manage-capacity-growth-governance)).
- **Going below F64 costs licences**: each person who views Power BI
  content then needs Pro or Premium Per User
  ([size-and-price.md](size-and-price.md) § 2).
- **Is overage on?** The shrink can turn use already committed into a
  charge ([overage.md](overage.md)).
- After turning on on-demand billing for Spark, Learn's order is pause,
  wait about five minutes, resume, then resize
  ([configure](https://learn.microsoft.com/fabric/data-engineering/configure-autoscale-billing)).

After a scale **up** from below F64, the licence can take up to a day to
follow, and free users may still be asked for a Pro licence meanwhile.

## 3. After a resume, check mirroring by hand

| Item | After a pause and resume |
| --- | --- |
| A mirrored database | Its status reads **Paused** and nothing replicates until someone selects **Resume replication**; after a long pause it may reseed from the start ([troubleshooting](https://learn.microsoft.com/fabric/mirroring/troubleshooting)) |
| Azure Database for PostgreSQL | "Mirroring will not be resumed": select **Stop replication**, then **Mirror database** ([troubleshooting](https://learn.microsoft.com/fabric/mirroring/azure-database-postgresql-troubleshoot)) |

**A nightly pause therefore stops replication until someone acts each
morning**, and Learn gives no call that does it. The REST API has
[`startMirroring`](https://learn.microsoft.com/rest/api/fabric/mirroreddatabase/mirroring/start-mirroring),
but for Azure SQL Database "Starting mirroring reseeds all the tables"
([limitations](https://learn.microsoft.com/fabric/mirroring/azure-sql-database-limitations)),
and no page read says it resumes a **Paused** one instead. Try it on one
database before scheduling it (not run).

**The source pays for a long pause too.** Azure SQL Database cannot
truncate its transaction log past changes not yet replicated, and at the
log's maximum size "writes to the database fail". The reseed that frees
it comes when mirroring is resumed, so watch the log meanwhile
([automatic reseed](https://learn.microsoft.com/fabric/mirroring/azure-sql-database-automatic-reseed)).

**The metrics app looks wrong after a pause and is not**
([paused capacity](https://learn.microsoft.com/fabric/enterprise/monitor-paused-capacity)):
the settlement draws a spike in *Utilization*, can set off a false usage
alert, and an `Active NotOverloaded` event after `Suspended` still means
paused.

## 4. Who, and by which call

An F SKU takes the Azure actions `Microsoft.Fabric/capacities/read`,
`/write`, `/suspend/action` and `/resume/action` on the capacity resource,
and scaling takes the capacity admin role too. Learn advises a custom role
of those four over a privileged built-in one. Fabric administrator alone
is not enough.

By Azure Resource Manager
([Fabric Capacities](https://learn.microsoft.com/rest/api/microsoftfabric/fabric-capacities)),
with `az` signed in to the subscription's tenant:

```bash
base="https://management.azure.com/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.Fabric/capacities/<name>"
az rest --method get --url "$base?api-version=2023-11-01" --query "{state: properties.state, sku: sku.name, admins: properties.administration.members}"
```

**Then the one change the owner said yes to, never two together.** Each
block sets `base` again, since an agent's shell calls keep no variable
between them. To pause:

```bash
base="https://management.azure.com/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.Fabric/capacities/<name>"
az rest --method post --url "$base/suspend?api-version=2023-11-01"
```

To resume:

```bash
base="https://management.azure.com/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.Fabric/capacities/<name>"
az rest --method post --url "$base/resume?api-version=2023-11-01"
```

To scale, `<new-sku>` as `F8`:

```bash
base="https://management.azure.com/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.Fabric/capacities/<name>"
az rest --method patch --url "$base?api-version=2023-11-01" --body '{"sku": {"name": "<new-sku>", "tier": "Fabric"}}'
```

- A `202` is only accepted: repeat the `get` until it shows what the call
  asked for, since the first read can still show the state before it
  (reasoned, not run). After `suspend`, that is `Paused` or `Suspended`;
  after `resume`, `Active`; after a scale, `sku` the new size and `state`
  back to what it was before the call. On `Failed`, or no change after
  several minutes, stop and report it.
- `fab start` and `fab stop` do the same from the Fabric CLI: `rest-api`'s
  `references/cli.md`.
- **On a schedule**: an Azure Automation runbook: the pause page says to
  search the runbook gallery for *Fabric*. Have it read the state first,
  and tell someone when a resume fails.
