# Which App Service habits hold on a Flex Consumption plan

Read from `SKILL.md` § 9. `app-service` keeps a web app up with a
health check, a second instance, a free certificate and Key Vault
references. This file says, habit by habit, what a Function app on a
Flex Consumption plan does with each: three do not carry, one carries
in another shape, one carries unproven.

Pages behind the cited lines, read 2026-12-15:
[flex-consumption-plan](https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan),
[flex-consumption-how-to](https://learn.microsoft.com/azure/azure-functions/flex-consumption-how-to),
[configure-monitoring](https://learn.microsoft.com/azure/azure-functions/configure-monitoring),
[reliability-functions](https://learn.microsoft.com/azure/reliability/reliability-functions?pivots=flex-consumption-plan),
[functions-infrastructure-as-code](https://learn.microsoft.com/azure/azure-functions/functions-infrastructure-as-code?pivots=flex-consumption-plan),
[functions-rollback-deployments](https://learn.microsoft.com/azure/azure-functions/functions-rollback-deployments)
and
[app-service-key-vault-references](https://learn.microsoft.com/azure/app-service/app-service-key-vault-references).

## No health check

"You can use the Health Check feature to monitor function apps on the
Premium (Elastic Premium) and Dedicated (App Service) plans. Health
check isn't an option for the Flex Consumption and Consumption plans."

So `healthCheckPath` and the `HealthCheckStatus` alert `app-service`
builds on it have nothing to read here. What stands in:

- **The deploy's own smoke test**, retried, which
  `package-and-deploy.md` has.
- **A probe from outside the app**, for an outage between deploys: no
  page read names one for Flex, and none was built in this drill.

## Always-ready instances, not a second instance

**A Flex app runs on no instance until a request comes.** "Flex
Consumption includes an *always ready* feature that you can use to
choose instances that are always running and assigned to each of your
per-function scale groups or functions", and "The default is 0
(zero)." At zero, the first request after an idle spell waits for an
instance to start: always ready "reduces your application's cold start
latency".

```bash
az functionapp scale config always-ready set --resource-group <resource-group> --name <app> --settings http=<n>
```

Learn's command, a write that starts a charge, not run in this drill: its
flags are from `-h` (observed 2026-12-15, azure-cli 2.90.0). `http` is
the group every HTTP function shares; one function alone is
`function:<name>`. In a template it is `scaleAndConcurrency.alwaysReady`,
a list of `name` and `instanceCount`.

- **It is billed while idle**: "you're billed for" the "total amount of
  memory provisioned across all of your always ready instances, known
  as the *baseline*", and "In always ready billing, there are no free
  grants."
- **It does not count toward the maximum**: "the maximum instance
  count limits only on-demand instances and doesn't apply to always
  ready instances."
- **It counts toward the quota** below.
- **It is not `app-service`'s second instance.** That one answers a
  host move on a plan that never scales in. Here the platform already
  runs as many instances as the load asks, and always-ready buys the
  first request's latency. Of `RollingUpdate` Learn says only that
  "Apps running on one instance experience brief downtime similar to
  recreate"; whether two always-ready instances are enough there, and
  how a platform move treats a lone one, was neither read nor watched.

**Zone redundancy sets two itself.** The plan page reads as a floor to
configure: "You can configure no fewer than two always-ready instances
per function or function group while zone redundancy is enabled." The
reliability page says the platform does it: "the platform
automatically maintains at least two always-ready instances for each
per-function scaling function or group, regardless of the always-ready
configuration for the app. Instances that the platform creates are
platform managed, billed as always-ready instances, and don't change
the always-ready configuration settings." So "a zone-redundant Flex
Consumption app doesn't scale to zero", and it costs from the day it is
switched on. Zone redundancy was otherwise not drilled.

**A slow start has a hard edge**: "The app initialization times out
after 30 seconds. When your function app takes longer than 30 seconds
to start, you might see gRPC-related `System.TimeoutException` entries
logged. You can't currently configure this timeout."

## A regional memory quota, not a SKU quota

`app-service`'s `SubscriptionIsOverQuotaForSku` is a count of instances
of one SKU. Flex has one bucket for a region:

- **Who shares it**: "All Flex Consumption apps in a subscription and
  region share a compute quota". "This quota applies only to Flex
  Consumption apps."
- **How big**: "The default regional quota for all Flex Consumption
  app instances combined is **250 cores** (equivalent to **512,000
  MB**). Azure Free Trial and Azure for Students subscriptions have a
  default regional quota of **15 cores** (equivalent to **30,720
  MB**)."
- **What an instance costs it**: 0.25 cores at 512 MB, 1 at 2,048 and
  2 at 4,096, times the instances running. "Always ready instances
  count against quota", and apps scaled to zero do not.
- **What running out looks like**: "If your apps try to exceed the
  quota, some executions and deployments might be delayed or fail, and
  scaling is throttled. However, you can still create new apps." No
  page read gives an error's text, and none was seen: a deploy that
  stalls or a scale-out that stops, in a subscription with other Flex
  apps in the region, is the cue to look.
- **Where to look**: "The Azure portal provides a **Flex Consumption
  Quota tool**. Open any Flex Consumption app in your subscription,
  select **Diagnose and solve problems**, search for `Flex Consumption
  Quota`, and then choose a region."
- **How to raise it**: "create a support ticket or contact your
  Microsoft account team", a request the user makes.

An app's own ceiling is separate: "The lowest maximum scale is
currently `1`. The highest currently supported value is `1000`."

## Site-scoped certificates, not `Microsoft.Web/certificates`

**`app-service`'s `issue` and `keep` Bicep does not carry.** It
declares a `Microsoft.Web/certificates` resource, and Flex uses another
type: "Site-scoped certificates use the `Microsoft.Web/sites/certificates`
resource type, which is a child resource of the function app site.
This is different from the webspace-level `Microsoft.Web/certificates`
resource used by other hosting plans."

- **The feature is switched on in the site**: "you must first enable
  the feature on your function app by setting
  `siteScopedCertificatesEnabled` to `true` in the site `properties`".
- **The free managed certificate exists, by the portal**: "Managed
  certificates and App Service certificates are supported", the first
  "Created in the portal for a custom domain", and "Free managed
  certificates are automatically renewed by the platform." Learn's
  Bicep samples add an uploaded PFX and a Key Vault certificate; none
  issues a managed one.
- **No CLI yet**: "Azure CLI support for managing site-scoped
  certificates isn't yet available."
- **An older app may be shut out**: "Existing apps created before this
  feature became available don't currently have a migration path for
  certificates. To use site-scoped certificates, create a new Flex
  Consumption function app."
- **Three of each**: "Each app supports a maximum of three private
  certificates and three public certificates."

Whether a managed certificate can be issued from a template on Flex,
and kept across deploys as `app-service` keeps one, was neither read
nor tried. `app-service` still holds what does not change with the
plan: the DNS records a custom domain needs.

## Key Vault references carry, unproven here

The page `app-service` reads covers "apps created with Azure App
Service, Azure Functions, or Azure Logic Apps (Standard)", and Learn's
own Flex rollback sample sets a `@Microsoft.KeyVault(SecretUri=...)`
value in a Flex app's `siteConfig.appSettings`. It names Flex once, for
routing: "When running in a Flex Consumption plan, this routing is
done automatically, and additional configuration isn't required."

**Neither the client's app nor this drill has run one on Flex.** Take
`app-service`'s reading as the starting point, the user-assigned
identity named in `keyVaultReferenceIdentity`, the reference that
arrives as its own `@Microsoft.KeyVault(` text, the 24-hour cache, and
check each on the first app that uses one. Two lines differ:

- **Where the settings sit**: with that identity granted beforehand, in
  the site, as `package-and-deploy.md` argues, where `app-service` gives
  them a resource of their own. With a system-assigned identity, they
  keep a resource of their own here too.
- **Where the detector is**: under **Diagnose and solve problems**,
  **Availability and Performance**, then **Function app down or
  reporting errors**, then Key Vault Application Settings Diagnostics.

The Application Insights connection string need not be one: those
values "aren't considered secrets".

## The deploy baseline, line by line

| `app-service`'s line | On Flex Consumption |
| --- | --- |
| Basic publishing credentials off | not read for Flex as a site child; the deploy does not use them (`package-and-deploy.md`) |
| `httpsOnly` | the scratch template compiled with it; not read on a Flex page |
| `ftpsState: 'Disabled'` | deprecated: "FTPS not supported" |
| `alwaysOn` | deprecated: "Not valid"; always-ready instances are the nearest thing |
| A `healthCheckPath` | not an option |
| `linuxFxVersion` | replaced by `functionAppConfig.runtime` |
| A prebuilt zip, `SCM_DO_BUILD_DURING_DEPLOYMENT` false | a prebuilt zip with no `--build-remote`; the setting is deprecated |
| `az webapp deploy` over OIDC | `az functionapp deployment source config-zip` over OIDC |
| B1 as the floor, two instances | no SKU to pick: instance memory, a maximum, always-ready counts |
| App settings as their own resource | in the site's `siteConfig`; their own resource only where a Key Vault reference resolves by a system-assigned identity |
| Deployment slots (not drilled there) | "Deployment slots aren't currently supported." |

Two more of the plan's own: "You can only have one app per Flex
Consumption plan", and an app cannot be moved in place, in or out: "you
must create a new function app in a Flex Consumption plan and redeploy
your code."
