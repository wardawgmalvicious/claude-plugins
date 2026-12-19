---
name: app-service
description: "Hosts a web app on a Linux Azure App Service plan from Bicep and keeps it up. Carries a deploy baseline (basic publishing credentials off, HTTPS only, FTPS off, Always On, a health check path, a prebuilt zip by az webapp deploy over OIDC), why one Basic instance goes down with each host move and what running two asks, a HealthCheckStatus metric alert with its lag and what it cannot see, a custom domain's free managed certificate issued once and kept by a three-valued Bicep parameter (hostNameBindings, SniEnabled, Microsoft.Web/certificates), Key Vault references (keyVaultReferenceIdentity, an unresolved one reaching the app as its own @Microsoft.KeyVault text, the 24-hour cache and its refresh call), a portal-owned app setting kept across deploys by readEnvironmentVariable, and the errors SubscriptionIsOverQuotaForSku, a false Site failed to start and the four-minute request timeout. Reads the app through Resource Manager, and writes to Azure only on the user's yes."
when_to_use: "Use when asked to host, deploy or harden a web app on Azure App Service, write its Bicep, add a custom domain or TLS certificate, a health check or its alert, scale a plan or stop restarts taking it down, wire Key Vault references, keep a portal-edited setting through a deploy, or when a deploy fails with SubscriptionIsOverQuotaForSku or Site failed to start, or a secret arrives as @Microsoft.KeyVault text. Not for a Function app, a container app, a role grant (access) or log queries (log-analytics)."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# App Service: host a web app from Bicep, and keep it up

Hosts a web app on a Linux App Service plan: the template a site
deploys with, the code deploy that holds no secret, and what keeps the
site answering afterwards, a second instance, a health check, an alert,
a certificate that renews, secrets that resolve.

**Drilled from Microsoft Learn on 2026-12-15, and from one client's
hosted server on a Basic plan** (Linux, Node 24). The observed lines
are that estate's, each dated, and say what to look for, never what
another app will show. **The Bicep in `references/` compiled and linted
clean and was deployed nowhere in the drill** (observed 2026-12-15, Bicep CLI 0.49.2):
read the first what-if of anything taken from it.

Detail lives in `references/`: `baseline.md` (the template, what each
line is for, the code deploy, a first deploy's false failure, a
portal-owned setting), `health-and-scale.md` (two instances, the
health check's rules, the alert), `custom-domain.md` (DNS, the three
modes, the Bicep), `key-vault-references.md` (the identity, an
unresolved reference, the cache) and `troubleshooting.md` (quota, the
request timeout). Each cites the Learn page behind its claims. Past
them, Learn, by `microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no server,
`curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read
2026-11-07). A live page that contradicts a line here wins: say so, act
on the page, and route the fix by `capture-learning` where installed,
else tell the user, bar a dated measured line that names the page it
overrules and the call that measured it, which a page changed since its
date sends back to re-measure. An observed claim is cited or marked
pending a doc check, and stands, marked observed, only where no page
covers it.

**Not here.** A Function app, a container app and a custom container.
A Windows app, deployment slots, autoscale, zone redundancy, virtual
network integration and private endpoints, App Service Authentication:
none was drilled. Choosing an identity and granting a role, which are
`access`'. KQL over the site's logs, which is `log-analytics`'. Alert
rules and action groups in general. Terraform and azd.

## 1. Pin the tenant, then read the app as it is

**Pin the tenant before any `az` call**, as `access` says: set
`AZURE_CONFIG_DIR` to the directory kept for that tenant, then check
`az account show`.

**Read a site through Resource Manager**, which a Reader may:

```bash
az resource show -g <resource-group> -n <app> --resource-type Microsoft.Web/sites --query "properties.{state:state, host:defaultHostName, https:httpsOnly, affinity:clientAffinityEnabled}"
az resource show -g <resource-group> -n <plan> --resource-type Microsoft.Web/serverfarms --query "sku"
```

`az webapp show` fetches a publishing credential, so a Reader gets
`AuthorizationFailed` from it; `access` has that reading and the roles
that hold each `Microsoft.Web/sites` action. The two queries above are
this skill's spelling, not run against an app in its drill.

**Every write waits for the user's yes**: a deployment, an app
setting, a restart, a scale, a reference refresh, a quota request.
Before a deployment, run `az deployment group what-if` and read it,
knowing one gap: **what-if never lists a site's app settings**, so a
setting the template adds or drops goes unshown (observed 2026-10-25, azure-cli 2.90.0).
Compare setting names by hand, never values.

## 2. Deploy from a baseline

Read [references/baseline.md](references/baseline.md) before writing a
site's template or its pipeline. One client's two apps deployed with
this, on one instance each, and it held (observed 2026-11-13, Linux Node 24).
The second instance came after § 3's host moves, and the app settings'
own resource is Learn's advice, which the notes on that deploy do not
show:

- **Basic publishing credentials off**, `ftp` and `scm` both, as two
  `basicPublishingCredentialsPolicies` children at `allow: false`. A
  publish profile stops working; `az webapp deploy` goes on, through
  Microsoft Entra.
- **`httpsOnly`, `ftpsState: 'Disabled'`, `minTlsVersion: '1.2'`,
  `alwaysOn`, a `healthCheckPath`, `clientAffinityEnabled: false`.**
- **B1 as the floor**, two instances of it since (§ 3): Always On, the
  free certificate and a health check that reroutes all start at Basic.
- **A prebuilt zip**, `SCM_DO_BUILD_DURING_DEPLOYMENT` at `false`,
  pushed by `az webapp deploy` from a pipeline signed in by OIDC as a
  user-assigned identity holding Website Contributor on its own site.
- **`linuxFxVersion` checked against `az webapp list-runtimes --os
  linux`** before each change: a runtime the platform lacks shows up
  only as a health check that never passes.
- **Secrets as Key Vault references from a vault per app** (§ 6), and
  app settings as one resource of their own, since each deploy writes
  the whole list (§ 7).

## 3. Run two instances

**One Basic instance went down for 2 to 4 minutes at each host move,
five times in 14 days, with no deploy** (observed 2026-12-03, one client's Basic plan).
Learn calls maintenance downtime minimal and gives the same answer:
more than one instance.

- `sku.capacity: 2` on the plan. Basic scales by hand, to three.
- `clientAffinityEnabled: false` for a stateless app: the affinity
  cookie is on by default and pins a client to one instance.
- **Whatever the process keeps to itself now exists twice**: an
  in-memory session, a timer, a start-up job. Fix that first.

[references/health-and-scale.md](references/health-and-scale.md) has
the pages and the limits. `log-analytics` has the queries that tell a
host move from a deploy.

## 4. Check health, and alert on it

**The health check pings every instance once a minute and gives up on
one after 10 failures.** It wants a 200 to 299 from the path within a
minute, follows no redirect, and needs the path open where the app
does its own sign-in. With one instance it reroutes nothing.

**A `HealthCheckStatus` metric alert fires no sooner than about 12
minutes into an outage, by arithmetic**: the metric shows a failure
only once an instance is deemed unhealthy, ten pings in, and the rule
then needs its window. The rule in the reference, Average under 50 over
5 minutes, **has never been seen to fire**, and nothing read says it
fires when the metric stops arriving: prove it on a site that can be
broken, and cover a total outage from outside the app.

The action group is made by hand and named by parameter, never
declared: a template that declared it without its receivers would
reset it at each deploy. The rules, the Bicep and each limit are in
[references/health-and-scale.md](references/health-and-scale.md).

## 5. A custom domain and its free certificate

One parameter, three values, in
[references/custom-domain.md](references/custom-domain.md):

| `customDomainMode` | When | What it does |
| --- | --- | --- |
| `none` | until DNS is right | nothing |
| `issue` | once | binds the hostname without TLS, creates the certificate, binds again `SniEnabled` |
| `keep` | every deploy after | reads the certificate as `existing` and binds once with its thumbprint |

- **DNS first**: a CNAME straight to the app's `defaultHostName`, with
  no name in between, and a TXT `asuid.<name>` holding the site's
  `customDomainVerificationId`. An intermediate CNAME blocks the issue
  and, later, the renewal.
- **`issue` leaves the hostname without TLS for a few minutes**, so it
  runs once, before the name carries traffic.
- **`keep` never redeploys the certificate**: App Service renews it and
  moves the bindings to the new thumbprint itself.
- **A binding's PUT is the whole binding**: one with `sslState:
  'Disabled'` takes the certificate off the hostname.

The bind, certificate, bind-again order is on no Learn page read; it
is one client's, on two apps (observed 2026-11-13 and 2026-11-19, Bicep CLI 0.48.1).

## 6. Key Vault references

[references/key-vault-references.md](references/key-vault-references.md)
has the forms, the quotes and the refresh call.

- **A user-assigned identity, granted Key Vault Secrets User before
  the app exists and named in `keyVaultReferenceIdentity`**: Learn says
  a system-assigned identity "isn't available yet" for a reference
  needed at creation. `access` holds the grant.
- **An unresolved reference reaches the app as its own text**,
  `@Microsoft.KeyVault(...)`, and reads there as a bad secret. Test
  whether the value starts `@Microsoft.KeyVault(`, never print it, then
  read the setting's status in the portal.
- **The cache holds a failure**: references are refetched every 24
  hours or on a configuration change, so one can read `SecretNotFound`
  after the secret exists (observed 2026-11-13, Linux Node 24). The
  refresh POST forces the fetch.

## 7. A setting the portal owns

**A template is the whole of each resource it declares**, so a deploy
removes an app setting added in the portal and resets one changed
there, exits 0, and what-if says nothing (§ 1).

Where the value must stay the portal's: read it from the live app by
`az rest --method post` on the site's `config/appsettings/list`, into
an environment variable, pass it through `readEnvironmentVariable()`
in the `.bicepparam` **with no default**, and write it back (observed 2026-12-03, one client's app).
Unset, the build stops before any deploy, `BCP427` (observed 2026-12-15, Bicep CLI 0.49.2);
a default would deploy over the value instead. The list call returns
every setting's value: query the one name, and print none. The files
and the steps are in [references/baseline.md](references/baseline.md).

## 8. Read a failure

| Symptom | Reading | Where |
| --- | --- | --- |
| Down for minutes, no deploy, no activity-log entry | a host move on one instance | § 3 |
| `Site failed to start` from `az webapp deploy`, and the site answers | a stale container status from before the app had code | `baseline.md` |
| The health check never passes after a deploy | the app refusing to start, or a runtime the platform lacks: read the log stream for the app's own last line | `baseline.md` |
| `Waiting for health check response` | a 307: HTTPS redirect without HTTPS Only | `health-and-scale.md` |
| A secret reads `@Microsoft.KeyVault(` | an unresolved reference | `key-vault-references.md` |
| A reference reads `SecretNotFound` after the secret exists | the 24-hour cache | `key-vault-references.md` |
| A portal-set app setting is gone after a deploy | the template wrote the whole list | § 7 |
| `BCP427` building the parameter file | the environment variable was not set: read the live value first | § 7 |
| `SubscriptionIsOverQuotaForSku` while Quotas shows room | the lower of the SKU's limit and Total Regional VMs decides | `troubleshooting.md` |
| `No available instances to satisfy this request` | regional capacity, not quota | `troubleshooting.md` |
| A request ends at about four minutes | the platform's request timeout, 240 seconds on Linux | `troubleshooting.md` |
| The custom hostname lost TLS after a deploy | a binding written with `sslState: 'Disabled'` | `custom-domain.md` |
| The certificate did not renew | the CNAME gained a hop, or a CAA record appeared | `custom-domain.md` |
| `AuthorizationFailed` from `az webapp show` | it fetches a credential a Reader lacks | § 1 |

## 9. Constraints

- **No write to Azure without the user's yes**: a deployment, a
  setting, a restart, a scale, a refresh, a quota or support request.
- **Never print an app setting's value or a secret.** Query one name
  into a variable, test a prefix, compare names.
- **`issue` runs once**, and `keep` never deploys the certificate: it
  reads it as `existing`.
- **App settings live in one resource**, and every name the app needs
  is in it.
- **Say which lines are one client's.** The Bicep here was never
  deployed in its drill, the alert never fired, and the two-instance
  plan was not watched through a later move: read the what-if, and
  report what the deploy showed.
- **Not for a Function app or a container app**: only what a Linux
  code app on a Basic plan showed, and what Learn says of it.
