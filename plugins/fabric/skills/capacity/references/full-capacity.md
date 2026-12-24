# A full capacity: pick a fix, and the time to recover

Learn owns how throttling works
([throttling](https://learn.microsoft.com/fabric/enterprise/throttling)).
This file holds which fix to pick, the arithmetic and the traps. **Read how
deep the debt is first (§ 2), then pick (§ 1).** *Debt* here is Learn's
*carryforward*: use past the SKU that idle capacity has still to pay off.

Links were read 2026-12-22. Only the lines marked observed were seen on a
capacity.

## 1. Pick a fix

A retry does not help: new operations are delayed or refused, by the stage
in § 2. **What is already running generally finishes**: "All operations,
including long-running ones that you submitted before throttling began, can
run to completion"
([throttling](https://learn.microsoft.com/fabric/enterprise/throttling)).
Some long-lived work stops or slows all the same (not a complete list: see
the workload's page):

- **Activator pauses rule evaluation at the background rejection stage**,
  24 hours of *future* use (§ 2). Its
  [throttling page](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-throttling-effects)
  words that as "Capacity overloads lasting over 24 hours", which reads as
  time already passed, and says you can wait for it to recover on its own;
  its
  [troubleshooting page](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-troubleshooting)
  says to reactivate the rules once the capacity is fixed. So after a
  background rejection, check its rules and reactivate any still paused.
- **An operations agent halts** at the same stage
  ([billing](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent-billing)).
- **A running eventstream has its CUs cut** until the capacity is in good
  standing again
  ([throttling](https://learn.microsoft.com/fabric/enterprise/throttling)).
- **An eventhouse can lose data in a deep overload.** Its queries are
  throttled past 60 minutes of future use, and all its operations past 24
  hours
  ([throttling logs](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-logs-capacity-throttling)).
  The
  [consumption page](https://learn.microsoft.com/fabric/real-time-intelligence/real-time-intelligence-consumption)
  names three levels and ties none to those stages: *Proactive* throttles
  queries alone, *Reactive* pauses ingestion too with nothing lost, and at
  *Extreme reactive* the held data might be lost after a certain period.
- **Mirroring waits**, and goes on once the capacity has recovered
  ([troubleshooting](https://learn.microsoft.com/fabric/mirroring/troubleshooting),
  [PostgreSQL](https://learn.microsoft.com/fabric/mirroring/azure-database-postgresql-troubleshoot)).

**These are an F SKU's fixes.** For a P SKU the throttling page gives
Autoscale alone. Every row but the first bills or stops work, so get the
capacity owner's yes; a move needs the workspace's owner's and the
receiving capacity's owner's
([roles-and-moves.md](roles-and-moves.md) § 2).

| Choice | What it costs | When |
| --- | --- | --- |
| Wait | No charge; new work stays delayed or refused, by the stage in § 2, and some running work stops or slows, as above | The debt is small, or a heavy run is about to age out (§ 2) |
| Capacity overage ([overage.md](overage.md)) | Three times the pay-as-you-go rate, on the debt only | Rare spikes, or small regular ones |
| On-demand billing, preview, for the heavy category ([size-and-price.md](size-and-price.md) § 4) | All that category's new use, at one to three times the pay-as-you-go rate | One category, such as warehouse queries, fills the capacity |
| Scale up ([scale-and-pause.md](scale-and-pause.md)) | The larger SKU while it runs | Regular overload, or background rejection |
| Move a workspace ([roles-and-moves.md](roles-and-moves.md) § 2) | The other capacity's headroom, and all jobs related to the workspace's items, which the move cancels | One workspace fills the capacity |
| Pause and resume ([scale-and-pause.md](scale-and-pause.md)) | A bill for the debt and all use still spread ahead, and the content offline meanwhile | Nothing else is quick enough |

- **On-demand billing takes new work only**: its operations run "without
  triggering capacity-wide throttling", but "Consumption already in
  smoothing continues to bill to the capacity"
  ([on-demand billing](https://learn.microsoft.com/fabric/enterprise/on-demand-billing)).
  It prevents the next overload and does not clear this one.
- **Moving is quickest to a standby capacity kept paused.** Resume it, move
  the urgent team's workspace to it for the peak, then move it back and
  pause: "the main capacity instantly frees up for others"
  ([rescue capacity](https://learn.microsoft.com/fabric/enterprise/capacity-planning-scale-self-service-analytics)).
  Neither that page, the throttling one nor the
  [reassignment](https://learn.microsoft.com/fabric/admin/portal-workspace-capacity-reassignment)
  one says whether use already spread ahead moves too, so count on it for
  new work only.
- **Pausing ends throttling at once**, and adds the debt and every smoothed
  operation still ahead to the Azure bill
  ([pause and resume](https://learn.microsoft.com/fabric/enterprise/pause-resume)).
- **Capping a workspace instead**: workspace-level surge protection blocks
  one past a set share of the SKU's CU-hours
  ([surge-protection.md](surge-protection.md) § 2).

Afterwards, find what filled it
([usage-and-alerts.md](usage-and-alerts.md) § 1): the same overload returns
until that item is tuned, moved or paid for.

## 2. The stage and the time to recover

Each percentage is the average use already committed over the time it looks
ahead, and its stage starts past 100:

| Percentage | Looks ahead | New work past 100 |
| --- | --- | --- |
| *Interactive delay %* | 10 minutes | Interactive waits 20 seconds |
| *Interactive rejection %* | 60 minutes | Interactive refused |
| *Background rejection %* | 24 hours | Everything refused |

Read them on the **consuming** capacity: its state, not that of the
capacity holding the data, decides whether a call is throttled. Only
billable operations count
([throttling](https://learn.microsoft.com/fabric/enterprise/throttling)).

**Take the debt from what reports it**, in this order:

1. **A stream already running**: `overageTotalCapacityUnitMs`
   ([usage-and-alerts.md](usage-and-alerts.md) § 3), divided by 3,600,000
   for CU-hours.
2. **The Capacity Metrics app**: *Minutes to burndown*, in the
   [timepoint page](https://learn.microsoft.com/fabric/enterprise/metrics-app-timepoint-page)'s
   burndown table. It assumes "no further consumption or smoothing", so
   those are minutes of the whole SKU: times its CUs, over 60, for
   CU-hours (derived). The table has a row per experience, and Learn does
   not say how it totals them, so check it against *Cumulative %*, the red
   line on the
   [Compute page](https://learn.microsoft.com/fabric/enterprise/metrics-app-compute-page)'s
   *Overages* tab, *Overage (Carryforward)*: a share of a 30-second window,
   so 100% is half a minute of the SKU (derived). The tab's scale can be
   set to 10 minutes, 60 minutes or 24 hours
   ([throttling](https://learn.microsoft.com/fabric/enterprise/throttling)),
   and Learn does not say whether that changes what 100% means.
3. **Neither to hand: start a stream now.** The events do not backfill, but
   by their schema each one carries the whole debt at that moment, so the
   first to arrive answers (not run in a tenant).

Failing all three, estimate it where use is mostly background, with
percentages as fractions (111.8% is 1.118), and use staying level:

```text
debt, in minutes of the SKU = (delay - current use) x 10   (an estimate)
debt, in CU-hours           = those minutes x the SKU's CUs / 60
minutes until delays end    = (delay - 1) x 10 / (1 - current use)
```

**The estimate reads low with interactive use in the mix.** Only use
already committed over the next 10 minutes should come off the delay %.
Background use is, being spread over the 24 hours after it runs, but
interactive use can be spread over as little as five minutes. So on a
mostly interactive capacity, take a reported figure, not this one.

**The last line times the end of delays, not of the debt.** Delays end when
the percentage is back at 100: "Throttling continues until the capacity
usage is lower than 100%"
([calculations](https://learn.microsoft.com/fabric/enterprise/metrics-app-calculations)).
The throttling page's end is later: "Throttling enforcement continues until
unused capacity pays off all carryforward CUs". By the same arithmetic,
that is 10 minutes more.

The last line starts from the calculations page's formula for all three
stages, (% - 100) / 100 x the window, "assuming no additional compute is
used". Dividing it by the idle share is derived, as are the debt lines, and
one reading confirms the rate of fall alone, which is the last line, not
the debt: at 93.8% use the delay %
should fall 0.0031 a 30-second timepoint, and fell from 1.11838 to 1.11528
(observed 2026-12-22, one F16). By the last line, delays there had about 19
minutes to go; the debt was an estimated 1.8 minutes of the SKU, 0.48
CU-hours, or more with interactive use in the mix.

- **At 100% use or more the debt never shrinks**, so waiting works only
  once use falls.
- **A background run leaves the total 24 hours after it ran**, so the last
  day's heavy runs say when the capacity frees up: the app's timepoint page
  lists each one's *Smoothing end*. Stopping work now only stops adding to
  the total.
- **The app's *Minutes to burndown* measures the debt at the timepoint
  opened, not the time to recover.** Open the latest, which is still 10 to
  15 minutes old
  ([metrics app](https://learn.microsoft.com/fabric/enterprise/metrics-app)).
  As a wait it is only a floor: if even that is too long, pick
  another fix. It is the time to clear the whole debt "assuming no further
  consumption or smoothing takes place". Background use stays spread for up
  to 24 hours after work stops, so it is the best case whether or not work
  has stopped, and can be far too low.
