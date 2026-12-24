# Surge protection: refuse background work early, or cap one workspace

Learn walks both levels through the portal
([surge protection](https://learn.microsoft.com/fabric/enterprise/surge-protection)).
This file holds which to use, how to pick the numbers, the traps and the
REST calls. Links were read 2026-12-22, and nothing here was run in a
tenant.

**Both stop someone's jobs, so get the capacity owner's yes**, and tell the
owners of the refreshes and notebooks it will refuse.

## 1. For the whole capacity

**Use it where refreshes and jobs slow the reports down.** It refuses new
background work once the 24-hour background percentage reaches the
*rejection* threshold, until it falls below the *recovery* one. F SKUs
only, not F0.

- **It does not help where 80 to 90% of use is background already**: there
  is little interactive work to protect. Tune, split or scale instead.
- **Pick the thresholds from the app's *Background rejection* chart.**
  Rejection goes above the usual peaks and below the peak at which
  *Interactive rejection* passed 100; recovery goes near the usual level.
  Learn's page works two examples.
- **Warehouse queries count as background**, so analysts' SQL is refused
  with the refreshes. So are some requests made in the portal, which run
  or depend on background operations.
- Running operations finish, so the percentage can pass the threshold.
  OneLake activity and work billed by autoscale are not refused.
- It promises nothing for interactive work: delays and rejections still
  come at the capacity's own limits. Work that must run belongs on a
  capacity of its own.
- **Overage does not override it.** A capacity paying for overage still
  refuses background work past the threshold.

## 2. For one workspace

**Use it where one workspace starves the rest.** A rule blocks a workspace
once its use over a rolling 24 hours reaches a share of the SKU's CU-hours:
5% of an F2's 48 is 2.4. Blocked, it refuses background work; whether
interactive work too is disputed (§ 4).

- Each workspace is *Available*, *Mission critical* (never blocked by the
  rule) or *Blocked*, by hand or by the rule.
- The rule is checked every five minutes, so a heavy run can pass it first.
- **Raising the threshold or deleting the rule unblocks nothing.** Change
  the threshold, then unblock the workspace.
- **A block that ends can return at once**: the 24-hour window does not
  reset. Unblocking by hand can also forgive the use recorded so far.
- Autoscale compute is left out of the sum, and some items are never
  blocked: Dataflow Gen1, paginated reports, scorecards, the graph model,
  existing Activator items and Dataflow Gen2 editing.

## 3. By REST

As a capacity admin, user or service principal, with
`Capacity.ReadWrite.All` (REST spec `13c6764`, read 2026-12-22):

```http
PATCH https://api.fabric.microsoft.com/v1/capacities/{capacityId}/surgeProtection

{ "state": "Enabled", "rejectionThreshold": 70, "recoveryThreshold": 50 }
```

- `rejectionThreshold` is 15 to 100. `recoveryThreshold` is above 5 and
  **strictly below the rejection one**.
- A property left out is unchanged. **Both thresholds are required when
  none is configured, and `Disabled` clears both**, so send both on every
  turn-on, not only the first. Note the old values before turning it off.
- Workspaces are `blockedActors`, `missionCriticalActors` and
  `actorAutoDetectionRules` under the same path, at most 1,000 together.
  Deleting a rule leaves its blocks in place.

## 4. Where the pages disagree

Test these before relying on either side:

- **Does *Mission critical* escape the capacity's own threshold?** The
  page's state table says it is exempt from capacity-level rules, and the
  spec that its operations are "shielded from surge-protection rejection".
  The same page's limitations say it "doesn't override capacity-level surge
  protection".
- **Does *Blocked* stop interactive work?** The page says it "rejects all
  interactive and background operations"; the spec's `blockedActors` names
  background operations alone.
