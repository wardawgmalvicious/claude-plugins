---
name: capacity
description: "Decides how to size, pay for, protect and rescue a Microsoft Fabric capacity (an F SKU, F2 to F8192, or F0), and does the arithmetic: why the Fabric bill went up, which team, workspace or item uses the capacity units (CUs), how long a throttled or overloaded capacity takes to recover, and whether to wait, turn on capacity overage or on-demand billing, scale up, move a workspace, or pause and resume. Covers SKU choice and the F64 licence line, reservations against pay-as-you-go, pausing overnight, surge protection, smoothing, carryforward and burndown, the Capacity Metrics and Chargeback apps, alerts before throttling, capacity admin roles, and one capacity against several. Asks for the capacity owner's yes to bill or stop work, or for a move the workspace's and receiving capacity's owners'; names where Learn's pages disagree. Calling the Fabric REST API, its own 429 rate limit and assigning a workspace by script are rest-api's; which workspaces sit on which capacity across a tenant is catalog-governance's."
when_to_use: "Use when asked what size capacity to buy or what one costs, why a Fabric bill rose, who is using up an F64, whether to turn on overage or surge protection, whether to pause or scale a capacity, how to split its cost between teams, or who may change it; when users see 'Your organization's Fabric compute capacity has exceeded its limits', CapacityLimitExceeded, or reports delayed or rejected; or before a capacity is created, resized, paused or deleted."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Running a Fabric capacity

A capacity is what every Fabric item runs on and what the bill is for. This
skill is for whoever runs it or pays for it: it picks the fix or the
setting, does the arithmetic and names the traps. Where Learn already
answers a question whole, it gives the link.

Past it, its `references/`, then the REST spec's folder,
`curl -s https://raw.githubusercontent.com/microsoft/fabric-rest-api-specs/main/platform/swagger.json`,
then Learn, by `microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read 2026-11-07).
A live page that contradicts a line here wins: say so, act on the page, and
route the fix by `capture-learning`, bar a dated measured line that names
the page it overrules and the call that measured it, which a page changed
since its date sends back to re-measure. An observed claim is cited or
marked pending a doc check, and stands, marked observed, only where no page
covers it.

**Only the lines marked observed were seen at work**: on one F16, or in
Azure's price list, on 2026-12-22. The rest is Learn's, read that day, or
marked derived: worked out from its definitions, and to be checked against
a real figure before money rides on it.

## 1. Get the capacity owner's yes first

Each of these bills someone or stops someone's work. Say what it will do to
both, then wait for a yes from whoever owns the capacity. A move needs two:
the workspace's owner's, for its jobs, and the receiving capacity's
owner's, for the load it takes on.

| Action | What it does at once |
| --- | --- |
| Turn on overage, or raise its threshold | Bills at three times the rate; during throttling, the debt already built up too |
| Lower or turn off overage | Can start throttling |
| Turn on surge protection for the capacity | Refuses refreshes, notebooks and warehouse queries |
| Block a workspace, by hand or by a rule | Refuses its background operations; interactive ones too by Learn's page, not by the REST spec ([surge-protection.md](references/surge-protection.md) §§ 2 and 4) |
| Turn on on-demand billing | Bills the category outside the capacity, up to a quota-sized limit unless one is set |
| Scale | Changes the hourly bill; across F256 and F512, can cancel running jobs |
| Pause | Takes all content offline, and bills the debt and the use still spread ahead |
| Move a workspace to another capacity | Cancels all jobs related to its items, and puts its load on the receiving capacity |
| Delete | Leaves its non-Power BI items unusable, recoverable for days only |

Reading any of them needs no yes.

## 2. The job, and what to read first

| The job | Read first |
| --- | --- |
| It is full, slow or refusing work: how long until it recovers, and which fix | [full-capacity.md](references/full-capacity.md) |
| Overage: whether to have it, its threshold, its price, setting it | [overage.md](references/overage.md) |
| Keep refreshes from slowing reports, or one workspace from starving the rest | [surge-protection.md](references/surge-protection.md) |
| Scale it, pause it, or pause it every night; what mirroring needs after | [scale-and-pause.md](references/scale-and-pause.md) |
| What size to buy; reservations; on-demand billing and F0; one capacity or several; quota | [size-and-price.md](references/size-and-price.md) |
| Who or what uses it; why the bill rose; charging teams; alerts; where a number is read | [usage-and-alerts.md](references/usage-and-alerts.md) |
| Who may change it; moving a workspace; creating, renaming or deleting one | [roles-and-moves.md](references/roles-and-moves.md) |

## 3. The arithmetic everything rests on

- **An SKU's number is its CUs.** An F64 gives 64 CU-seconds a second, 1,920
  in each 30-second *timepoint* and 1,536 CU-hours a day.
- **Work is charged to the future, not to the moment it runs.** Background
  work, which is refreshes, Spark and nearly all warehouse queries, is
  spread over the next 24 hours; interactive work over 5 to 64 minutes. So
  running more than 100% for a while is normal and slows nothing.
- **Throttling is about use already committed ahead**: past 10 minutes of
  it, interactive work waits 20 seconds; past 60 minutes it is refused;
  past 24 hours everything new is
  ([throttling](https://learn.microsoft.com/fabric/enterprise/throttling)).
- **Two consequences decide most answers.** A heavy job weighs on the
  capacity for a day after it ends, so stopping it now clears nothing. And
  a pause must settle whatever is still ahead.

**First check that it is the capacity.** Learn's own note: "Only sometimes
is slow performance due to capacity throttling." The app's *Throttling*
charts over 100%, or an *Overloaded* row in *System events*, at the time of
the complaint say it is. With neither, look at the item's design instead.

## 4. First answers

Give the answer, then the figure that would change it.

- **"Why is our Fabric bill up?"** Not from more use of the same SKU: its
  meters add up to one price. Look for overage, on by default on a new
  capacity, on-demand billing, a pause, more hours or a larger SKU, a
  reservation that ended, and storage
  ([usage-and-alerts.md](references/usage-and-alerts.md) § 2).
- **"Should we turn on overage?"** Yes, with a threshold you would accept as
  a day's bill, if uptime matters and overloads are rare. No if it is full
  most days: scale up or tune. During an overload, price the debt first
  ([overage.md](references/overage.md)).
- **"Can we pause it overnight?"** It saves only for hours beyond
  *Background rejection %* times 24, and nothing on a reservation. Mirrored
  databases then stay stopped until someone resumes them by hand
  ([scale-and-pause.md](references/scale-and-pause.md) §§ 1 and 3).
- **"Which team is using up our F64?"** The Capacity Metrics app's *Compute*
  page, *Items* matrix sorted by *CU (s)*; the Chargeback app for a
  monthly split ([usage-and-alerts.md](references/usage-and-alerts.md)
  §§ 1 and 4).
- **"What size do we need?"** Measure a day of the real work on a trial or a
  pay-as-you-go SKU, then take the SKU on which the peak sits near 80%.
  Many viewers without Pro can make an F64 the cheaper choice whatever the
  load ([size-and-price.md](references/size-and-price.md) §§ 1 and 2).

## 5. Where Learn disagrees with itself

A reader who opens one page meets one side. Say which page said it:

- **Interactive smoothing** is 5 to 64 minutes on the throttling page, and
  10 on Azure's reservation page. Use the throttling page's.
- **At 75%, "you have 15 minutes remaining"**, says the app's Compute page
  of interactive and background rejection alike. It fits the 60-minute
  window only: at 75% of 24 hours, 6 hours are left.
- **A reservation's line on the bill** is `Fabric Capacity`, says the Fabric
  billing page. Azure's reservation page says its purchase shows as
  `Dataflows Standard Compute Capacity Usage CU`, charge type *Purchase*:
  search for both before calling a dataflow expensive.
- **Spark's on-demand meter** is `On-demand for Spark Capacity Usage CU` in
  the Spark page, and was still `autoscale for Spark Capacity Usage CU` in
  the price list (observed 2026-12-22, one region).
- **Overage's status**: [overage.md](references/overage.md) § 3.
  **Mission-critical and blocked workspaces**:
  [surge-protection.md](references/surge-protection.md) § 4. **Who may
  create, scale or rename**:
  [roles-and-moves.md](references/roles-and-moves.md) § 4. **When throttling
  ends**: [full-capacity.md](references/full-capacity.md) § 2.

## 6. What other skills own

| Question | Skill |
| --- | --- |
| `assignToCapacity` and its progress, `fab` commands, a `429` with `RequestBlocked` | `rest-api` |
| Which warehouse queries sit behind a billing interval; the metrics app's time zone; Spark tuning | `data-items` |
| Which workspaces sit on which capacity, or on none, across a tenant | `catalog-governance` |
| An eventhouse's `429` and its stages; Activator rules a full capacity paused | `rti-items` |

## 7. Constraints

- **No write without the owner's yes** (§ 1), and note the old value of a
  setting before changing it.
- **No query on the Capacity Metrics or Chargeback model**, by DAX or
  otherwise: Learn supports each only for its app's own reports. Use the
  app's pages or Real-Time hub's capacity events.
- **Quote no price from this skill as current.** Run the retail prices query
  in [size-and-price.md](references/size-and-price.md) § 3 for the region,
  and say that an agreement's own price may differ.
- **Say which figures are estimates**, and the derived ones here above all.
- Name the capacity by what its owner calls it, and keep its ID, usage and
  users' names out of anything sent outside their organization.
