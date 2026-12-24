# Size and price: which SKU, how to pay, on-demand billing, how many

Links were read 2026-12-22 unless dated otherwise. The prices behind each
ratio were read that day for one region (East US 2): read your own by § 3's
query, and quote no price from here.

## 1. Pick the size

**Measure on something close to the real work, then buy the SKU on which
its peak sits near 80%.** Learn's routes, best evidence first:

1. **A capacity already running it.** Take the peak of the smoothed use in
   the metrics app, and work out the size below.
2. **A trial**, for 60 days, or a pay-as-you-go F SKU kept for a few days
   ([plan](https://learn.microsoft.com/fabric/enterprise/plan-capacity),
   [phases](https://learn.microsoft.com/fabric/enterprise/capacity-planning-plan-deployment)).
   A trial is 4 CUs or 64, so check which before reading a percentage
   ([trial](https://learn.microsoft.com/fabric/fundamentals/fabric-trial)).
   Create it in the region production will use: most Fabric items cannot
   move to another.
3. **The [SKU Estimator](https://learn.microsoft.com/fabric/enterprise/fabric-sku-estimator)**
   (preview), with nothing to measure: "a starting point, not an absolute
   answer"
   ([phases](https://learn.microsoft.com/fabric/enterprise/capacity-planning-plan-deployment)).
   It asks for data volumes and users, not for a workspace.

```text
CUs needed        = peak use, as a fraction x the SKU's CUs / 0.8
CU-seconds in 30 s = the SKU's CUs x 30      (F64: 1,920)
CU-hours in a day  = the SKU's CUs x 24      (F64: 1,536)
```

Round up to a SKU: each is twice the last, so a need of 70 CUs means an
F128 or two F64s (§ 5). The 0.8 is the growth guide's: above about 80% at
peak, consistently, plan to split or grow, and under 30%, to shrink
([growth guide](https://learn.microsoft.com/fabric/enterprise/capacity-planning-manage-capacity-growth-governance)).

- **Let a test run a whole day.** Background use is spread over the 24
  hours after it runs, so a morning's test shows only part of the load it
  has built up (derived).
- **Pilot users do not scale straight up**: Learn starts from linear and
  takes off what is not simultaneous.
- **Non-billable use counts for size, not for throttling.** A preview
  feature free today can start counting later.
- **Some limits come with the SKU, whatever the use**: Spark concurrency
  (1 CU is 2 Spark vCores), a semantic model's memory and Direct Lake
  limits, a warehouse's burst
  ([SKU considerations](https://learn.microsoft.com/fabric/enterprise/sku-considerations)).
  Check them for the largest model and the busiest hour of notebooks.

## 2. The F64 line

**From F64 up, someone who only views Power BI content needs no paid
licence**: a free one and the Viewer role on the workspace do. Below it,
each viewer needs Pro or Premium Per User
([licences](https://learn.microsoft.com/fabric/enterprise/licenses)). So a
capacity small enough for the work can still cost more than an F64:

```text
viewers at which F64 wins = (F64 a month - the smaller SKU a month) / one Pro licence a month
```

Count viewers without Pro already, and compare both SKUs on the same
terms, pay-as-you-go or reserved. Authors need Pro or Premium Per User at
any size.

## 3. Pay-as-you-go or a reservation

**Reserve what runs all month; pay by the hour for the rest.** The
[reservation](https://learn.microsoft.com/azure/cost-management-billing/reservations/fabric-capacity)
is a count of CUs in a region, for one or three years, not a SKU:

- It is used hour by hour and "doesn't carry over", so a paused or smaller
  capacity wastes it. On the prices read, one year cost about 60% of
  pay-as-you-go run all year, so it wins only for CUs running more than
  about 60% of the hours. Three years was three times one year, no
  cheaper.
- **Reserve below the size you run**, and pay by the hour above it: 64 CUs
  reserved with an F128 on Mondays. Learn's own line is four days a week:
  needed on more, reserve it
  ([growth guide](https://learn.microsoft.com/fabric/enterprise/capacity-planning-manage-capacity-growth-governance)).
- It covers neither storage nor networking, and does not renew by itself
  unless told to. Refunds are capped, at USD 50,000 of cancelled
  commitment in 12 months.
- Measure for a month or two first. A reservation is the one choice here
  that a resize does not undo.

**Read the prices**, per CU-hour, for your region:

```bash
curl -sG https://prices.azure.com/api/retail/prices --data-urlencode "\$filter=serviceName eq 'Microsoft Fabric' and armRegionName eq 'eastus2' and contains(meterName, 'CU')"
```

- Every `… Capacity Usage CU` meter was one price, the pay-as-you-go rate,
  bar `Capacity Overage`, at three times it. No row is a SKU: multiply by
  its CUs.
- **A `Reservation` row's price is the whole term's, per CU**, though its
  unit reads `1 Hour`: divide by 12 or 36 for a month (observed 2026-12-22,
  one region).
- An `… OD On-Demand Usage CU` price already holds its multiplier. Follow
  `NextPageLink` where the answer has one.

These are retail prices. An agreement's own are in Azure Cost Management.

## 4. On-demand billing and F0

- **On-demand billing, in preview, bills chosen work outside a
  capacity's CUs.** On a paid F2 or larger, a capacity admin turns a
  billing category on, making it a hybrid capacity, and that category's
  operations stop drawing on its shared CUs; an **F0** capacity
  provisions none, bills every supported category on demand and cannot
  turn it off. A category past its spend limit, CU-hours over a rolling
  24 hours, rejects new operations while running ones finish. Pausing a
  capacity pauses its categories, and a paused F0's stop accepting requests.
  ([On-demand billing in Microsoft Fabric](https://learn.microsoft.com/fabric/enterprise/on-demand-billing), read 2026-12-22; [Set up on-demand billing](https://learn.microsoft.com/fabric/enterprise/on-demand-billing-setup), read 2026-12-22)
- **An F0 capacity runs no Spark until On-demand Billing for Spark is
  turned on**, with its maximum CUs, in the capacity's settings: a
  workspace assigned to F0 has a capacity, yet its Spark workloads,
  notebook and Spark job definition runs among them, do not run. That
  setting, renamed from Autoscale Billing for Apache Spark and still
  `autoscale-billing` in its Learn URLs, stands apart from the billing
  categories and their spend limits.
  ([Configure on-demand billing for Spark](https://learn.microsoft.com/fabric/data-engineering/configure-autoscale-billing), read 2026-12-22; [Set up on-demand billing](https://learn.microsoft.com/fabric/enterprise/on-demand-billing-setup), read 2026-12-22; [On-demand billing meters and multipliers](https://learn.microsoft.com/fabric/enterprise/on-demand-billing-meters-multipliers), read 2026-12-22)

**Which work to put on it**: what comes in bursts and has a low
multiplier. The multiplier is on the pay-as-you-go rate, for every CU-hour,
and nothing is smoothed. On 2026-12-22 the meters page gave, in short:

| Multiplier | Work |
| --- | --- |
| 1 | Spark and notebooks, copy, pipeline activity, OneLake, Copilot and data agents |
| 1.2 to 1.36 | Dataflow Gen2 1.2, warehouse and SQL endpoint 1.3, Eventhouse 1.36 |
| 1.5 to 2 | Airflow and the VNet gateway 1.5; GraphQL, User Data Functions, Cosmos DB and SQL database 2 |
| 3 | Power BI, eventstreams, Activator and maps, graph |

- **Set each category's spend limit when turning it on.** The default is
  the whole quota: a category left alone has no useful limit. The limit is
  no hard cap: it is checked every five minutes, running work finishes,
  and the VNet gateway ignores it.
- It is set per capacity, not per workspace, and not on a trial.
- **Turning on, off or down the Spark setting cancels the Spark jobs
  running under it.** Its only ceiling is the maximum CUs, not a spend
  limit.
- **F0 back to a paid SKU turns every category off**, and paid to F0
  charges the use still spread ahead at once.
- **F0 beats an F2 left running while a day's CU-hours, each times its
  multiplier, stay under 48**: 48 at a multiplier of 1, 16 for Power BI at
  3 (derived). Learn suggests it for work too new to size.

## 5. One capacity or several

**Split when one team's load must not touch another's; share to use the
hours one team leaves idle.** At one rate per CU, two F64s cost what an
F128 does, so what differs is isolation against headroom
([sharing](https://learn.microsoft.com/fabric/enterprise/capacity-planning-scale-self-service-analytics)):

- **Split** work with a promise to keep from self-service work, production
  from development, and anything with its own region, admin or bill.
- **Share** small loads that peak at different hours. Several capacities
  below F64 give up its free viewers (§ 2), and each holds a smaller
  largest model.
- Two spare ones, kept paused, cost nothing but storage until used: one to
  try new work on, one to rescue an urgent team
  ([full-capacity.md](full-capacity.md) § 1).
- Tune first, then scale up, then split
  ([optimize](https://learn.microsoft.com/fabric/enterprise/optimize-capacity)).

## 6. Quota

A capacity that will not create, grow or take an overage threshold may be
out of quota: CUs per subscription and region, counting every capacity's
SKU and 1/24 of each overage threshold, used or not
([quotas](https://learn.microsoft.com/fabric/enterprise/fabric-quotas)).

- At a quota of 0, register the `Microsoft.Fabric` resource provider on the
  subscription before asking for more.
- On-demand billing has quotas of its own, per category, and 20 F0 or
  hybrid capacities per subscription and region by default. A raised quota
  does not raise the spend limit
  ([on-demand quotas](https://learn.microsoft.com/fabric/enterprise/fabric-on-demand-billing-quotas)).
