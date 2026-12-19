---
name: functions
description: "Runs HTTP functions on an Azure Functions Flex Consumption plan: the Node.js v4 model, a Bicep template, a zip pushed by az over OIDC. Carries the 230 seconds an HTTP answer has whatever functionTimeout says, and the 502 past them; per-instance HTTP concurrency that follows instance memory until perInstanceConcurrency is set; HTTP streams by app.setup enableHttpStream, and what still buffers; routes at the root by an empty routePrefix, where /admin and /runtime stay the host's; the package (host.json and package.json at the zip's root, production node_modules, no backslash in an entry name); az functionapp deployment source config-zip, the site update that takes the app down after each deploy, and RollingUpdate; what-if noise on an unchanged template; the settings Flex deprecates (alwaysOn, ftpsState, linuxFxVersion); and which App Service habits hold: no health check, always-ready instances, a regional memory quota, site-scoped certificates, Key Vault references. Writes to Azure only on the user's yes."
when_to_use: "Use when asked to build, deploy or debug an Azure Function app on Flex Consumption, write its Bicep or host.json, package or zip-deploy it, stream an HTTP response, serve /.well-known or root routes, or tune concurrency or always-ready instances; or when a request ends in a 502 near four minutes, a route answers 404, a smoke test fails right after a deploy, or what-if lists changes nobody made. Not for a web app on an App Service plan (app-service), a role grant (access) or log queries (log-analytics)."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Functions: HTTP on a Flex Consumption plan

Runs HTTP-triggered functions on an Azure Functions Flex Consumption
plan: what an HTTP answer is held to, the zip and its deploy, the site's
template, and which of `app-service`'s habits the plan keeps.

**Drilled from Microsoft Learn on 2026-12-15, and from one client's
Flex Consumption app** (Node 22 on the v4 programming model, HTTP
triggers only, Bicep, a zip pushed by `az` from GitHub Actions over
OIDC). The observed lines are that estate's, each dated, and say what
to look for, never what another app will show. **No command here was
run against an app in the drill, and its Bicep compiled and was
deployed nowhere** (observed 2026-12-15, azure-cli 2.90.0 and Bicep CLI 0.49.2):
read the first what-if of anything taken from it.

Detail lives in `references/`: `http.md` (the deadline, concurrency
and its commands, streams, routes), `package-and-deploy.md` (the zip
and its check, the deploy, the site update and rolling updates,
`host.json` sampling, the deprecated settings, `functionAppConfig`,
what-if noise) and `plan.md` (health check, always-ready instances,
the quota, certificates, Key Vault references, the baseline line by
line). Each cites the Learn page behind its claims. Past them, Learn,
by `microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no server,
`curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read
2026-11-07). A live page that contradicts a line here wins: say so, act
on the page, and route the fix by `capture-learning` where installed,
else tell the user, bar a dated measured line that names the page it
overrules and the call that measured it, which a page changed since its
date sends back to re-measure. An observed claim is cited or marked
pending a doc check, and stands, marked observed, only where no page
covers it.

**Not here.** A web app on an App Service plan, which is
`app-service`'s. Triggers other than HTTP, Durable Functions, virtual
network integration and private endpoints, container images, zone
redundancy past its always-ready rule, Python, .NET and Java, Core
Tools and azd, Terraform, the Consumption, Premium and Dedicated
plans: none was drilled. Choosing an identity, granting a role and the
settings of a Function app that holds no keys, which are `access`'.
KQL over the app's logs, which is `log-analytics`'.

## 1. Pin the tenant, then read the app's Flex configuration

**Pin the tenant before any `az` call**, as `access` says: set
`AZURE_CONFIG_DIR` to the directory kept for that tenant, then check
`az account show`.

**Read the site through Resource Manager**, which a Reader may:

```bash
az resource show -g <resource-group> -n <app> --resource-type Microsoft.Web/sites --query "properties.functionAppConfig"
```

It holds what the rest of this skill turns on: the runtime, the
deployment container, instance memory, the maximum instance count,
always-ready counts, a set HTTP concurrency and the site update
strategy. The query is this skill's spelling, not run against an app
in its drill.

**Every write waits for the user's yes**: a deployment, a zip push, an
app setting, a concurrency, memory or always-ready change, an update
strategy, a quota request. Before a template deploys, run
`az deployment group what-if` and read it, knowing two gaps: it lists
none of a site's app settings (observed 2026-10-25, azure-cli 2.90.0),
and on Flex it lists changes nobody made (§ 8).

## 2. An HTTP answer has 230 seconds

**`functionTimeout` is not the deadline.** On Flex it defaults to 30
minutes and may be unbounded, and Learn still says: "Regardless of the
function app timeout setting, 230 seconds is the maximum amount of
time that an HTTP triggered function can take to respond to a
request."

- **Past it the caller gets a 502 the function never sent, and the
  function runs on**, so the logs show a success and a retry can
  overlap the first run.
- **Answer first, with the app's own status.** One client's proxy ends
  a request at 220 seconds with a 504 and logs the elapsed time (observed 2026-12-15, one client's Flex Consumption app, Node 22).
- **Or take the work out of the request**: accept, return, and give
  the caller somewhere to ask for the result.
- **A stream is not shown to escape it.**

[references/http.md](references/http.md) has the quotes.

## 3. Concurrency follows instance memory

**One instance takes 4 HTTP requests at once at 512 MB, 16 at 2,048
and 32 at 4,096**, and one in a Python app. That is 128 MB per request
in flight at every size, before the host's share.

- **Setting `perInstanceConcurrency` pins it**: after that a change of
  memory no longer moves it.
- **A body read whole is spent once per concurrent request.** One
  client caps a response it must buffer at 8 MB on 512 MB instances (observed 2026-12-15, one client's Flex Consumption app, Node 22).
- **Raising concurrency means fewer, fuller instances**; lowering it,
  more of them. The commands and the Bicep path are in
  [references/http.md](references/http.md).

## 4. Streams

**A body is buffered whole until the app says otherwise**, once, in a
file `main` loads:

```javascript
const { app } = require("@azure/functions");

app.setup({ enableHttpStream: true });
```

- It needs `@azure/functions` 4.3.0 or later, runtime 4.28 or later,
  and the v4 model.
- **`request.text()`, and its siblings, still buffer**: read
  `request.body`, and return a stream as the response's `body`.
- **Two Learn pages give two body size limits**, 104,857,600 bytes
  and 220,200,960. Design to the smaller, and past it hand over a
  blob's URL.

[references/http.md](references/http.md) has both pages' words and
Learn's list for a stream that does not work.

## 5. Routes at the root

**`"routePrefix": ""` under `extensions.http` in `host.json` drops
`/api`**, which a `/.well-known/` endpoint needs.

- **`/admin` and `/runtime` are then the host's**: a route that begins
  with either never reaches its function, and answers 404 with no
  invocation logged. So does a function *named* `admin` or `runtime`
  with no `route`. Rename it.
- **On the v4 model a function with no `authLevel` is anonymous.**

## 6. The package

Read [references/package-and-deploy.md](references/package-and-deploy.md)
before building a zip or a pipeline that makes one.

- **`host.json` and `package.json` at the zip's root**: zip the
  folder's contents, never the folder.
- **Dependencies inside, or built remotely, one or the other**: one
  client's prebuilt zip carries the `node_modules` of
  `npm ci --omit=dev` (observed 2026-12-15, one client's Flex Consumption app, Node 22);
  Learn's Node.js steps instead pass `--build-remote true`.
- **No backslash in an entry name.** Windows PowerShell 5.1's
  `Compress-Archive` writes them and PowerShell 7's does not (observed 2026-12-15, Windows PowerShell 5.1.26100 and PowerShell 7.7.1).
  Build the zip under PowerShell 7 and run the reference's check,
  which also proves the root.
- **`host.json` carries three of this skill's settings**: the route
  prefix (§ 5), `functionTimeout` (§ 2) and
  `samplingSettings.excludedTypes: "Request"`, without which a request
  can be sampled out of Application Insights and a count from the logs
  reads low.

## 7. Deploy, and expect the app to go down

```bash
az functionapp deployment source config-zip --src <package>.zip --name <app> --resource-group <resource-group>
```

- **It needs no publishing credential**: the zip goes to the app's
  `scm` host on an Entra token, OIDC from GitHub Actions. Uploading a
  zip to the deployment container deploys nothing.
- **A deploy is a site update, and the default strategy restarts every
  instance**: the app is unavailable, executions in flight are ended,
  and nothing signals the finish. One client's app takes up to about
  two minutes to answer again (observed 2026-10-21, one client's Flex Consumption app, Node 22).
- **So a smoke test retries for minutes before it fails the run.**
- **A settings change is a site update too.** A template and then code
  is two: Learn waits 30 seconds between them, since a code deploy
  during the restart can fail.
- **`RollingUpdate` drains instead**, opt-in, and Learn's pages
  disagree on whether it is preview and whether the CLI sets it: try
  it on an app that can be broken.
- **No slots and no history**: a rollback is the pipeline run again at
  a known good commit.

## 8. The template

**A Flex site is not an App Service site with its `kind` changed.**

- **Take out what Flex deprecates**: `alwaysOn`, `ftpsState`,
  `linuxFxVersion`, `SCM_DO_BUILD_DURING_DEPLOYMENT`,
  `WEBSITE_RUN_FROM_PACKAGE`, `FUNCTIONS_WORKER_RUNTIME`,
  `FUNCTIONS_EXTENSION_VERSION` and the rest of Learn's table.
- **`functionAppConfig` holds what replaced them**: `runtime`,
  `deployment.storage`, `scaleAndConcurrency`.
- **App settings go in the site's `siteConfig.appSettings`**, the
  Functions page's rule, unless a Key Vault reference resolves by a
  system-assigned identity: that identity does not exist until the
  site does, so the settings, all of them, take a resource of their
  own, as `app-service` gives them. A user-assigned identity granted
  beforehand keeps them in the site. Either way the template is the
  whole list, and what-if shows none of it.
- **What-if on an unchanged template is not empty.** Noise is a
  property the template never sets, which the platform defaults, or
  one set from `reference()`. One client's list: `Flow_Type` and
  `Request_Source` on Application Insights, the blob service's
  `deleteRetentionPolicy`, the deployment container's encryption
  scope, `siteConfig` defaults (observed 2026-10-21, one client's Flex Consumption template).
  A change to a property the template sets is a change.

[references/package-and-deploy.md](references/package-and-deploy.md)
has the table, a `functionAppConfig` that compiled, and both pages on
app settings.

## 9. Which App Service habits hold

[references/plan.md](references/plan.md) has each row's page.

| In `app-service` | On Flex Consumption |
| --- | --- |
| A health check path and its alert | not an option on this plan: a retried smoke test after a deploy, a probe from outside between them |
| Two instances | always-ready instances, 0 by default and billed while idle; they buy the first request's latency |
| `SubscriptionIsOverQuotaForSku` | one regional memory quota shared by every Flex app in the subscription, 250 cores by default; deploys delayed and scaling throttled, with no error text read |
| A free certificate issued and kept by Bicep | site-scoped `Microsoft.Web/sites/certificates`; the managed one is made in the portal, and that Bicep does not carry |
| Key Vault references | the same page covers Functions; run on Flex by neither the client nor this drill |
| A prebuilt zip over OIDC | holds, by `az functionapp deployment source config-zip` |
| Deployment slots | none |

## 10. Read a failure

| Symptom | Reading | Where |
| --- | --- | --- |
| A 502 at about 230 seconds, and the logs show the function finishing | the load balancer's deadline, not `functionTimeout` | § 2 |
| The work ran twice | the caller retried while the first run went on past its 502 | § 2 |
| A stream arrives buffered | streams not set up, an old package or runtime, or `request.text()` | § 4 |
| 404 on `/.well-known/...` | the route is still under `/api` | § 5 |
| 404 with no invocation, on a route beginning `admin` or `runtime` | the host's reserved paths | § 5 |
| `Cannot find module` after a deploy | `node_modules` missing from a zip deployed with no remote build | § 6 |
| A request count from the logs reads low | sampling: `excludedTypes` | § 6 |
| The smoke test fails right after a deploy and passes minutes later | the site update's restart | § 7 |
| A code deploy fails right after a template deploy | the app restarting on its new settings: wait, then deploy | § 7 |
| Requests cut off during a deploy | `Recreate` ends executions in flight | § 7 |
| What-if lists changes on an unchanged template | noise, if each line is a default or a `reference()` | § 8 |
| `BCP037` on `siteUpdateStrategy` | Bicep's types lag the property: a warning, exit 0 | `package-and-deploy.md` |
| The first request after a quiet spell is slow | no always-ready instance | § 9 |
| gRPC `System.TimeoutException` at start | the 30-second initialization timeout, which cannot be set | `plan.md` |
| Deploys stall or scale-out stops, with other Flex apps in the region | the regional memory quota | § 9 |

## 11. Constraints

- **No write to Azure without the user's yes**: a deployment, a zip
  push, a setting, a scale or strategy change, a quota or support
  request.
- **Never print an app setting's value or a secret.** Compare names.
- **Hold every HTTP answer to 230 seconds**, streams included, until a
  run shows otherwise.
- **Check the zip before it ships**: both files at the root, no
  backslash.
- **A smoke test that does not retry is a false alarm.**
- **Say which lines are one client's.** Nothing here ran against an
  app in its drill, rolling updates and Key Vault references were run
  on Flex by nobody, and the Bicep was never deployed: read the
  what-if, and report what the deploy showed.
- **HTTP on Node.js alone**: for another trigger, language or plan,
  read Learn first and say this skill does not cover it.
