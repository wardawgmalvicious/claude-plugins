# Errors and limits: quota, and the request timeout

Read from `SKILL.md` § 8, whose table names the reference for every
other symptom. This file holds the two with no other home.

Pages behind the cited lines, read 2026-12-15:
[troubleshoot-non-zone-redundant-quota-requests](https://learn.microsoft.com/troubleshoot/azure/app-service/troubleshoot-non-zone-redundant-quota-requests)
and
[web-request-times-out-app-service](https://learn.microsoft.com/troubleshoot/azure/app-service/web-request-times-out-app-service).

## `SubscriptionIsOverQuotaForSku` while Quotas shows room

Creating or scaling a plan fails:

```text
Operation cannot be completed without additional quota. … Current Limit (Total VMs): 0 Current Usage: 0 Amount required for this deployment (Total VMs): 1 (Minimum) New Limit that you should request to enable this deployment: 1. … (Code: SubscriptionIsOverQuotaForSku)
```

That text is from a Microsoft Q&A question (reported: learn.microsoft.com/answers/a/12774752, 2026-12-15);
Learn's page lists the same parts: the code, the location, the current
limit and usage, and the minimum new limit.

**Two limits apply, and the lower one decides**: "App Service applies
both the SKU-level limit and the **Total Regional VM** limit. The
lower available limit determines whether the deployment can proceed."
So a SKU row that shows room proves nothing while Total Regional VMs
is 0 or used up.

1. **Read both rows**: in the portal, Quotas, then **App Service
   (Public Preview)**, filtered to the subscription and region; the
   SKU's own row and Total Regional VMs.
2. **Ask for the SKU, never the total**: "You can't request the
   **Total Regional VM** limit directly. It's updated through a
   SKU-level increase." Where the SKU has room and the total is 0,
   "request a small increase for the specific SKU".
3. **Ask for the new total, not the difference**: `New limit = Current
   limit + Additional instances required`, and "at least the minimum
   new limit shown in the deployment error". The request needs the
   Quota Request Operator role.
4. **Where self-service declines, open a support request**, with the
   subscription, region, exact SKU, usage and limit, the new total and
   the whole error. The same where a region shows Total Regional VMs
   as `0 of 0` with no SKU rows: "don't submit a quota request through
   the Quotas page. Try the deployment first. If it fails with a
   quota-related error, submit a support request". Q&A answers give
   the request's quota type as "Function or Web App (Windows and
   Linux)" (reported: learn.microsoft.com/answers/a/12672788, 2026-12-15);
   Learn's page does not name it.
5. **A free, trial or restricted subscription offer** can hold a limit
   of 0 that no request raises: the page's answer is a standard paid
   subscription.

**It happened so**: a preflight read 0 for B1, S1 and P0v3 in two
regions, self-service declined, and a support request fixed it; and a
`Microsoft.Quota` reading did not predict whether a create would pass,
twice (observed 2026-11-04, one client's subscription). So the proof
of quota is the create, not the reading.

**Quota is not capacity.** `No available instances to satisfy this
request` and `Not enough available reserved instance servers to
satisfy this request` mean the region lacks the SKU right now: "A
quota increase doesn't guarantee regional capacity". Retry later, ask
for fewer instances, or take another SKU or region.

## A request that takes longer than four minutes

**App Service times a web request out at about four minutes**: "Azure
Load Balancer has a default idle timeout setting of
four minutes … App Service returns a timeout to the client if your
application doesn't return a response within approximately 240 seconds
(230 seconds on a Windows app, 240 seconds on a Linux app)". The page
names no setting that changes it, and its fix is to move the work out
of the request: background processing, with the client told when it
ends.

This is the web request's limit. The platform's wait for a container
to start is a different 230 seconds, and settable (`baseline.md`).
