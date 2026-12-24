# Usage and alerts: who uses it, the bill, the numbers, the warnings

Links were read 2026-12-22. The event streams, the alerts, the Monitor hub
page and the Chargeback app come from Learn alone: none has been run.

**Not by DAX on the Capacity Metrics model**: Learn supports that model
only for the app's own reports
([metrics app](https://learn.microsoft.com/fabric/enterprise/metrics-app)),
and the Chargeback app's likewise. Read the pages, or stream the events.

## 1. Who or what is using it

In the Capacity Metrics app, on the *Compute* page
([walkthrough](https://learn.microsoft.com/fabric/enterprise/capacity-planning-troubleshoot-consumption)):

1. Sort the *Items* matrix, 14 days, by *CU (s)*. Its rows carry the
   workspace, so the top ten usually name the team.
2. Hover over a row for its split by operation: refresh against query says
   whether to move a schedule or tune a report.
3. For a spike, select the day in the ribbon chart, drill to the hour, and
   read the matrix again: the item behind a spike is often not the top one
   over 14 days.
4. Compare the ribbon's *Users* and *Operations* with *CU*. Use that rose
   without them is one heavy job.

- **For a moment of throttling, drill to the timepoint**, where background
  runs of the last 24 hours are listed, each with its share. The heaviest
  there may have finished yesterday.
- **Look at the other capacity too** where a report reads a model that
  lives on another.
- A new or moved workspace appears after the app's midnight refresh, and an
  item's *CU (s)* includes its use from the workspace it was in before.
- For one row per operation with who ran it, stream the operation events
  (§ 3). For the warehouse queries behind an interval, see `data-items`'
  `references/warehouse/references/monitoring.md`.

Then tune, move, cap or pay for it: [full-capacity.md](full-capacity.md)
§ 1 has the choices.

## 2. Why the bill moved

**More use of the same SKU does not raise its price.** "The total usage
from all consumption meters adds up to the cost of the provisioned Fabric
capacity"
([billing](https://learn.microsoft.com/fabric/enterprise/azure-billing)):
the workload meters divide one fixed amount, so a bigger `Data Warehouse`
line means a smaller share for the rest. A total that rose has one of these
behind it (derived from that page and each feature's own):

| Look for | In Azure Cost Management, by meter |
| --- | --- |
| More hours, a larger SKU, or another capacity | The sum of the `… Capacity Usage CU` meters, by resource and day |
| Overage, on by default on a new capacity | `Capacity Overage Capacity Usage CU` |
| On-demand billing | `… OD On-Demand Usage CU` |
| Spark billed on demand | `autoscale for Spark Capacity Usage CU`, or `On-demand for Spark Capacity Usage CU` (§ 5 of the skill) |
| A pause | One day's spike, as the use still ahead was settled |
| A reservation that ended, or was bought | Usage back at the pay-as-you-go rate; a charge type of *Purchase* |
| Storage | `OneLake Storage` and the other per-GB meters, billed while paused too |

Group the cost by meter and by day, find the day it changed, then match
that day in the app's *System events*, which lists pauses and overloads.
An item costs its *CU (s)* divided by 3,600, times the price of a CU-hour
([size-and-price.md](size-and-price.md) § 3): a share of a fixed bill, not
what deleting it would save.

## 3. Where to read the numbers

- **The app's Compute page**, which trails by 10 to 15 minutes. What
  overage has billed is its *Overages* tab, *Overage (Billed)*, or the
  meter in Azure Cost Management. Which time zone the app shows is in
  `data-items`' `references/warehouse/references/monitoring.md`. On-demand
  use is on its own tab, *On-demand Compute*, and in no throttling chart.
- **The app's peaks need care**
  ([compute page](https://learn.microsoft.com/fabric/enterprise/metrics-app-compute-page)):
  unfiltered, a column is the highest timepoint in six minutes, so filter
  to a day before quoting one, and *Peak utilization %* counts a pause's
  settlement until *Filter paused events* is set.
- **Monitor hub, *Capacities*** (preview), for a Fabric or capacity admin:
  a capacity's page shows the three percentages and *Carry forward CUs*, a
  figure in CUs with no time attached, so it cannot be priced
  ([Monitor hub](https://learn.microsoft.com/fabric/admin/monitoring-hub-capacity)).
  It leaves on-demand use out.
- **Real-Time hub's
  [capacity overview events](https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-capacity-overview-events)**:
  `Microsoft.Fabric.Capacity.Summary` every 30 seconds, with the three
  percentages, `capacityUnitMs`, `baseCapacityUnits` and
  `overageTotalCapacityUnitMs`, the debt itself: divide it by 3,600,000
  for CU-hours. Use is `capacityUnitMs / (baseCapacityUnits x 30000)`. Its
  two overage billing fields read 0, says Learn. For an alert, take
  `Microsoft.Fabric.Capacity.State`, sent on each change.
- **[Capacity operation events](https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-capacity-operation-events)**:
  one per operation, with its workspace, item, `capacityUnitMs`,
  `utilizationType` and the identity that ran it, so use by item or by
  person. The eventstream or Activator that takes them must sit in the
  capacity's region. `billingMode` tells `Capacity` from `OnDemand`; read
  a missing one as unknown.

**Have the stream before the incident**: the overview events do not
backfill, and Learn does not say of the operation events. Delivery is best
effort, and the overview page gives the KQL that drops duplicates.

## 4. Split the cost between teams

**One workspace per team, then the
[Chargeback app](https://learn.microsoft.com/fabric/enterprise/chargeback-app)**,
which splits a capacity's use by workspace, item, domain, user and
workspace tag. A capacity admin installs it, in a Pro workspace so that it
does not draw on what it measures.

- It gives shares of use, not money: multiply each by the month's bill, and
  decide first who pays for the idle part. Splitting the bill by share of
  use spreads it over everyone; charging each CU-hour at its price leaves
  it with the owner.
- It refreshes daily. **Tags do not add up** where a workspace has two, so
  charge by workspace or domain.
- **It loads 14 or 30 days of history**, chosen at install as *Days Ago
  to Start*
  ([install](https://learn.microsoft.com/fabric/enterprise/chargeback-app-install)).
  Take 30, and export mid-month too: one export at the end of a 31-day
  month can miss a day (derived; Learn does not say older days are kept).
- Use by a service principal shows as "Power BI Service", so a shared
  identity hides the team: workspaces do not.

A capacity for each team makes Azure split the bill itself, at the price of
sharing no idle hours ([size-and-price.md](size-and-price.md) § 5).

## 5. Warn before it is full

**Set two alerts in Real-Time hub**, *Set capacity alert*
([templates](https://learn.microsoft.com/fabric/real-time-hub/set-alerts-fabric-capacity-overview-events)):

1. `interactiveDelayThresholdPercentage` over 80, its default: delays are
   near.
2. `backgroundRejectionThresholdPercentage` over a level above your usual
   peak. It moves slowly and takes up to a day to fall, so it is the early
   sign of the overload that lasts.

- **Save the Activator item to a workspace on another capacity**, in the
  same region: on the one it watches, its rules pause at background
  rejection with everything else (derived).
- An alert fires once a crossing, not all the while above it.

**The capacity's own
[notification emails](https://learn.microsoft.com/fabric/admin/service-admin-premium-capacity-notifications)
are the fallback**, simpler to turn on and easy to miss things by: checked
every 15 minutes, then silent for three hours after each, with no time and
no amount in them. A pause can set one off. Overage and surge protection
have their own boxes in the same settings.
