# Two instances, the health check and its alert

Read from `SKILL.md` §§ 3 and 4. Why a one-instance plan goes down
with no deploy, what running two asks of the app, what the health
check counts as healthy, and a metric alert on it with what that alert
cannot see.

Pages behind the cited lines, read 2026-12-15:
[monitor-instances-health-check](https://learn.microsoft.com/azure/app-service/monitor-instances-health-check),
[microsoft-web-sites-metrics](https://learn.microsoft.com/azure/azure-monitor/reference/supported-metrics/microsoft-web-sites-metrics),
[manage-scale-up](https://learn.microsoft.com/azure/app-service/manage-scale-up),
[manage-automatic-scaling](https://learn.microsoft.com/azure/app-service/manage-automatic-scaling),
[routine-maintenance-downtime](https://learn.microsoft.com/azure/app-service/routine-maintenance-downtime),
[reliability-app-service](https://learn.microsoft.com/azure/reliability/reliability-app-service),
[azure-subscription-service-limits](https://learn.microsoft.com/azure/azure-resource-manager/management/azure-subscription-service-limits),
[alerts-troubleshoot-metric](https://learn.microsoft.com/azure/azure-monitor/alerts/alerts-troubleshoot-metric),
[alerts-create-metric-alert-rule](https://learn.microsoft.com/azure/azure-monitor/alerts/alerts-create-metric-alert-rule)
and
[metrics-aggregation-explained](https://learn.microsoft.com/azure/azure-monitor/metrics/metrics-aggregation-explained).

## One instance goes down with every host move

**A one-instance Basic plan was down 2 to 4 minutes at each of five
host moves in 14 days**, none of them a deploy (observed 2026-12-03, one client's Basic plan).
It was read in `AppServicePlatformLogs` and `AppServiceHTTPLogs`:
`log-analytics`' App Service reference has the queries and the signs
that tell a platform move from a deploy.

Learn puts it more gently. Maintenance restarts the app, and "The
overlapped restart mechanism results in zero downtime for most
applications and planned maintenance isn't even noticed. If the
application takes some time to start, the application can experience
some minimal downtime" (routine-maintenance-downtime, read
2026-12-15). Its answer is the same either way: "During the
replacement process, there can be a short period when the previous
instance is unavailable and a new instance isn't ready to serve
traffic. To mitigate these effects, deploy multiple instances of your
App Service plan" (reliability-app-service, read 2026-12-15).

- **`sku.capacity: 2` on the plan.** Basic scales by hand only, to
  three: "Basic, Standard, and Premium service plans scale out to as
  many as 3, 10, and 30 instances" (manage-scale-up, read 2026-12-15),
  and the limits table leaves Autoscale blank for Basic
  (azure-subscription-service-limits, read 2026-12-15).
- **The app must have two copies, not only the plan**: "Scaling the
  plan to two or more instances isn't enough when per-app scaling caps
  the app at one instance" (monitor-instances-health-check, read
  2026-12-15).
- **`clientAffinityEnabled: false` for a stateless app.** "ARR
  Affinity cookies are enabled by default on App Service", and they
  "send requests only to servers associated with the cookie, rather
  than any available instance" (manage-automatic-scaling, read
  2026-12-15): left on, a client stays pinned to the instance that is
  moving.
- **Whatever the process keeps to itself now exists twice**: a session
  held in memory is on one instance and the next request may reach the
  other, and a timer or a start-up job runs on both. Move the state
  out, or make the job safe to run twice, before the second instance.

Whether two instances carried that app through a later move was not
measured.

## What the health check counts as healthy

All from monitor-instances-health-check, read 2026-12-15.

- **It "pings the path on all instances of your App Service app at
  1-minute intervals"**, and an instance that "doesn't respond with a
  status code between 200 and 299 (inclusive) after 10 requests" is
  unhealthy and leaves the load balancer.
  `WEBSITE_HEALTHCHECK_MAXPINGFAILURES` sets that count, 2 to 10,
  "The default value is `10`".
- **A redirect is a failure.** "Health check doesn't follow 302
  redirects"; a redirect from the default domain to a custom one
  "marks the worker unhealthy"; and `Waiting for health check
  response` "is probably failing due to an HTTP status code of 307",
  which "can occur if you have HTTPS redirect enabled but have `HTTPS
  Only` disabled". So the path answers on the default hostname, and
  HTTPS Only is on.
- **A slow answer is a failure**: "if the path doesn't return a
  response within one minute, the health check ping is considered
  unhealthy".
- **An app with its own sign-in leaves the path open**: "If you use
  your own authentication system, the Health check path must allow
  anonymous access".
- **One instance is never rerouted**: "the load balancer doesn't
  remove it because that action would take down your application
  entirely. However, after one hour of continuous unhealthy pings, the
  instance is replaced". With every instance unhealthy none is
  removed, and by default "no more than half of the app's active
  instances are excluded from the load balancer at a time"
  (`WEBSITE_HEALTHCHECK_MAXUNHEALTHYWORKERPERCENT`, default `50`).
- **Replacement is slow and rationed**: an instance unhealthy for an
  hour is replaced, "At most, one instance is replaced per hour, and
  there's a maximum of three instances per day per App Service plan".

## The alert

**The `HealthCheckStatus` metric lags an outage by ten minutes before
any rule sees it.** It "aggregates the successful pings and displays
failures only when the instance is deemed unhealthy … By default, this
value is set to 10 minutes, so it takes 10 consecutive pings (1 per
minute) for a given instance to be deemed unhealthy, and only then
will it be reflected on the metric" (monitor-instances-health-check
§ Monitoring, read 2026-12-15). Its row: unit Count, aggregation
Average, one dimension `Instance`, time grains `PT5M`, `PT1H` and
`P1D` (microsoft-web-sites-metrics, read 2026-12-15). A rule that
looks at five minutes every five minutes therefore fires no sooner than
about 12 minutes in, later by where the metric's five-minute buckets
fall and the rule's evaluation: arithmetic, never seen.

```bicep
param siteName string

@description('An action group made by hand, in this resource group: named here, declared nowhere.')
param actionGroupName string

resource site 'Microsoft.Web/sites@2024-04-01' existing = {
  name: siteName
}

resource healthAlert 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: 'alert-${siteName}-health'
  location: 'global'
  properties: {
    description: 'Every instance of ${siteName} is failing its health check.'
    severity: 1
    enabled: true
    scopes: [
      site.id
    ]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT5M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'health-check-status'
          criterionType: 'StaticThresholdCriterion'
          metricNamespace: 'Microsoft.Web/sites'
          metricName: 'HealthCheckStatus'
          operator: 'LessThan'
          threshold: 50
          timeAggregation: 'Average'
        }
      ]
    }
    autoMitigate: true
    actions: [
      {
        actionGroupId: resourceId('Microsoft.Insights/actionGroups', actionGroupName)
      }
    ]
  }
}
```

The rule is one client's: every 5 minutes over 5, Average under 50.
This spelling of it compiled and linted clean and has deployed nowhere
(observed 2026-12-15, Bicep CLI 0.49.2).

- **It has never been seen to fire.** On a healthy two-instance app
  the metric read 100 for 24 hours and the rule stayed quiet (observed 2026-12-04, one client's app).
  "Under 50 means every instance of two is unhealthy" rests on an
  unhealthy instance reading 0, which is assumed, not seen: no page
  read gives the metric's range. Prove the rule on a site that can be
  broken on purpose before relying on it.
- **Nothing read says it fires when the metric stops arriving.** The
  rule's alert logic is a threshold, an operator and an aggregation,
  with no setting for an empty window (alerts-create-metric-alert-rule,
  read 2026-12-15), and "NULL values aren't counted as valid
  measurements" (metrics-aggregation-explained, read 2026-12-15).
  Whether the metric keeps reporting with every instance down was not
  seen either. So an outage that also silences the metric can pass
  unalerted: a check from outside the app covers that, and is not
  this skill's.
- **It clears 15 minutes after recovery**: "The alert is resolved
  automatically when the alert condition isn't met for three
  consecutive evaluations" (alerts-troubleshoot-metric, read
  2026-12-15).
- **It watches the app as a whole.** With no dimension chosen the rule
  reads the aggregate; choosing `Instance` values makes it monitor
  "each individual metric time series" (alerts-troubleshoot-metric,
  read 2026-12-15), which hears of one bad instance.
- **The action group is made by hand and named by parameter.** One
  declared in the template without its receivers is reset to none at
  each deploy; named only by ID, what-if lists it as `Ignore` and no
  deploy writes it (observed 2026-12-04, azure-cli 2.90.0). `access`
  lists who may write an alert rule and a group.
- **The schedule's allowed values are on no Learn page read**; the
  template reference gives both as ISO 8601 durations. Microsoft's
  Verified Module lists `PT1M` to `PT1H` for the frequency and up to
  `P1D` for the window (reported: github.com/Azure/bicep-registry-modules avm/res/insights/metric-alert, 2026-12-15).
