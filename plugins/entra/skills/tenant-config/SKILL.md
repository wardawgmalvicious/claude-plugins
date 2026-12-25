---
name: tenant-config
description: "Keeps a Microsoft 365 tenant's settings under version control with Microsoft Graph's Tenant Configuration Management (TCM) APIs: snapshots the current configuration of Microsoft Entra, Exchange Online, Teams, Intune, Defender and Purview resources into git, turns a reviewed snapshot into a baseline, creates monitors that compare the tenant with it every six hours, and reads monitoring results and configuration drifts. Calls /admin/configurationManagement by az rest: createSnapshot, the snapshot job and its resourceLocation, configurationMonitors, configurationMonitoringResults and configurationDrifts. Sizes the work against the service's limits on monitors, monitored resources a day, snapshot resources a month and kept snapshot jobs; names what an admin sets up first, the Tenant Configuration Management service principal and its workload permissions, with the admin center's path for each step and where only PowerShell reaches. Names drift remediation and applyOnce, both preview, and runs neither."
when_to_use: "Use when asked to snapshot, export or back up tenant settings or conditional access policies as code, to keep Entra or Microsoft 365 configuration in git, to write a configuration baseline, to create or change a configuration monitor, to read or clear a configuration drift, to set up the Tenant Configuration Management service principal, or about TCM limits and licences. Not for user profiles (org-data), group design (groups), Azure RBAC (access), Fabric tenant settings or Intune device compliance."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Entra tenant config: snapshots, baselines and drift

Microsoft Graph's Tenant Configuration Management (TCM) APIs read a
tenant's settings as JSON, hold a baseline of what they should be, and
report where the tenant has drifted from it. This skill puts that under
version control: a snapshot of the current settings committed to git, a
baseline people reviewed, a monitor that compares the tenant with it
every six hours, and each drift read back and settled.

**Dated, and drilled from Microsoft Learn on 2026-12-06. Step 1's two
reads, `references/setup.md`'s add of the service principal and step
3's snapshot round trip have run against a tenant** (2026-12-06,
2026-12-08 and 2026-12-17): steps 5 and 6's calls are as Learn's pages
give them, and their first run in a real tenant is their test.
The `az rest` forms ran against a closed local port, then against
Graph. So where an answer differs
from a line here, believe the answer and say so.

Detail lives in `references/`: `graph.md` (each call with its
permission, its answer and the properties only `$select` returns) and
`setup.md` (the service principal, each workload's permissions, and the
admin center's paths). Each cites the Learn page behind its claims.
Past them, Learn, by `microsoft-learn-mcp` (`microsoft_docs_search`,
then `microsoft_docs_fetch`), or with no server,
`curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read
2026-11-07). A live page that contradicts a line here wins: say so, act
on the page, and route the fix by `capture-learning`, bar a dated
measured line that names the page it overrules and the call that
measured it, which a page changed since its date sends back to
re-measure. An observed claim is cited or marked pending a doc check,
and stands, marked observed, only where no page covers it.

**Not here.** Changing a tenant setting: the v1.0 API detects and
reports, and step 7 only names the preview features that write. User
profiles and reporting lines. Group design. Azure RBAC. Another
tenant's configuration through a governance relationship. National
clouds, where the service does not run.

## 1. Pin the tenant, and check what an admin sets up first

**Pin the tenant before any `az` call**: set `AZURE_CONFIG_DIR` to the
directory kept for that tenant, since unset it is the shared `~/.azure`
and every call would read whatever tenant that last held. A pin is a
directory, not a login, so check it, and say the tenant and the user
back before going on.

```bash
az account show --query "{tenant: tenantId, user: user.name}" -o json
```

**Three things must hold before a snapshot or a monitor works, and each
is an admin's to do**: never add a service principal, grant a
permission or consent to one for the user. `references/setup.md` has
the steps, by the admin center and by Graph.

1. **The Tenant Configuration Management service principal is in the
   tenant.** "Organizations must add the TCM service principal to their
   tenant and grant it the required permissions"
   ([authentication setup](https://learn.microsoft.com/graph/utcm-authentication-setup),
   read 2026-12-06). This reads it, by a filter in a file, since a URL
   with a `(…)` key segment fails from PowerShell before any request
   (step 3 says why). An empty list reads "not added". **A refusal of
   this one read stops nothing**: report the principal as unread and go
   on (`references/setup.md` § "Adding the service principal"):

   `<folder>/sp-query.json`:

   ```json
   {"$filter": "appId eq '03b07b79-c5bc-4b5e-9bfa-13acf4a99998'", "$select": "id,displayName"}
   ```

   ```bash
   az rest --method get --url "https://graph.microsoft.com/v1.0/servicePrincipals" --url-parameters "@<folder>/sp-query.json" --query "value[].{id: id, name: displayName}" -o json
   ```

2. **That principal can read each workload to be read.** A snapshot or
   a monitor runs as it, not as the caller, so "missing permissions can
   cause incomplete snapshots, deployment failures, or failed monitor
   runs"
   ([service permissions](https://learn.microsoft.com/entra/id-governance/tenant-governance/how-to-set-up-permissions-tenant-monitoring),
   read 2026-12-06).
3. **The caller holds a `ConfigurationMonitoring` permission**:
   `ConfigurationMonitoring.Read.All` lists and gets,
   `ConfigurationMonitoring.ReadWrite.All` creates a snapshot or a
   monitor, updates and deletes, and both need admin consent
   (`references/graph.md`).

**This read is the check on the third**, and creates nothing:

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationMonitors" --query "value[].{id: id, name: displayName, status: status}" -o json
```

- **A `403` here names no permission**: it came back `UnknownError`
  with an empty message, in a tenant where the service principal was
  not added and the Azure CLI's token held no `ConfigurationMonitoring`
  scope, so either may cause it (observed 2026-12-06, az 2.90.0, one
  tenant). Adding the principal alone left it in place (observed 2026-12-08, az 2.90.0).
  Read the first item's answer, then the token's permissions: its
  `scp` claim for a user's sign-in
  ([delegated access](https://learn.microsoft.com/entra/identity-platform/delegated-access-primer),
  read 2026-12-06), its `roles` claim for an app's, which carries no
  `scp`
  ([access token claims](https://learn.microsoft.com/entra/identity-platform/access-token-claims-reference#payload-claims),
  read 2026-12-08), never printing the token (observed 2026-12-08, jq
  1.8.2, on made-up tokens):

  ```bash
  az account get-access-token --resource-type ms-graph --query accessToken -o tsv | tr -d '\r' | jq -R -r 'split(".")[1] | gsub("-";"+") | gsub("_";"/") | @base64d | fromjson | {scp, roles}'
  ```

  **The Azure CLI's app can never carry the permission**: Entra refuses
  it the token with `AADSTS65002` whatever the tenant grants it
  (`references/setup.md` § "The caller's permission"). So the calls go
  out as an app of the organization's own that an admin granted the
  application permission, signed in to `az` as that app. Report the
  refusal and what it needs, and stop.
- **The tenant needs Microsoft Entra ID P1 or P2**, which the licensing
  page lists as the least that includes configuration monitoring and
  snapshots, with nothing under Free
  ([licensing](https://learn.microsoft.com/entra/id-governance/tenant-governance/licensing),
  read 2026-12-06).
- **The global service only**: "TCM as a service is available only in
  the global service, not in national clouds"
  ([concept overview](https://learn.microsoft.com/graph/unified-tenant-configuration-management-concept-overview),
  read 2026-12-06).

## 2. Choose what to snapshot, and what it costs

**A resource type is named `microsoft.<workload>.<type>`**, in lower
case, as `microsoft.entra.conditionalaccesspolicy`. Learn lists each
workload's types, their properties and the permissions the service
principal needs to read them (`references/setup.md` has the pages), and
points to one schema for all of them,
[the TCM schema store](https://json.schemastore.org/utcm-monitor.json).
Take a name from those, never from an example: Learn's own drift sample
still shows `microsoft.aad.conditionalaccesspolicy`, which neither
lists (read 2026-12-06).

**Every limit counts resource instances, not types**: one conditional
access policy is one, fifty are fifty. The limits, each from Learn's
[API overview](https://learn.microsoft.com/graph/api/resources/unified-tenant-configuration-management-api-overview)
(read 2026-12-06) unless marked:

| Limit | Value | So |
| --- | --- | --- |
| Snapshot resources | 20,000 a tenant a month, across all snapshots | a daily snapshot of 600 instances spends 18,000 |
| Snapshot jobs kept | 12 visible; a new one then needs one deleted, though 20 stood in one tenant (below) | delete each job once its file is saved |
| A snapshot's life | seven days, then deleted | a snapshot not downloaded is lost |
| Monitors | 30 a tenant | group resources by who owns the answer |
| A monitor's run | every six hours, fixed | four runs a day, each counted |
| Monitored resources | 800 a tenant a day, across all monitors | 200 instances in all, at four runs a day |
| A baseline | up to 200 resource instances ([deployment guide](https://learn.microsoft.com/entra/id-governance/tenant-governance/deployment-guide), read 2026-12-06) | one full baseline spends the whole day's quota |
| A fixed drift | deleted 30 days after it is resolved | record a drift in git or an issue to keep it |

- **Neither of Learn's kept-job limits held in one tenant**: the API
  overview and the licensing page say 12, Entra's
  [service limits](https://learn.microsoft.com/entra/identity/users/directory-service-limits-restrictions)
  13 (all read 2026-12-18), yet 20 jobs stood at once, none refused
  (measured 2026-12-18, API overview, licensing and service limits, 20 createSnapshot calls then the job list, az 2.94.1).
  Plan for 12 still, deleting each job once its file is saved.
- **Each Microsoft Entra ID Governance licence adds capacity**, 10
  monitored resources a day and 35 snapshot resources a month, and
  Microsoft Entra Suite and Microsoft 365 E7 include that licence
  (licensing, read 2026-12-06).
- **Start narrow.** Snapshot the types someone will read the diff of,
  the Entra policies first, and monitor only what has an owner who
  will settle a drift: a monitor nobody reads spends quota every six
  hours.
- **A workload is not covered whole**: TCM has no type for Intune's
  Endpoint Privilege Management, which Graph beta exports
  (`references/setup.md` § "Granting it each workload").

## 3. Snapshot into git

**Every body and every query goes in a file**, in a scratch folder
outside the repo, written with an editor or the Write tool. From
PowerShell `az` cuts a URL at its first `&`, so a second query
parameter never leaves the machine, and a `)` in a `(…)` key segment
fails before any request, `--query was unexpected at this time.`,
exit 255: `az.cmd` expands `%*` inside an `@IF EXIST … ( … )` block
and the `)` closes it early (measured 2026-12-06, PowerShell 7.7.0,
against `http://127.0.0.1:9`, and against Graph with no request sent;
from Git Bash the URL arrived whole). A
session may read that error as "principal missing". By contrast `--url-parameters "@<file>"`
arrived whole from PowerShell and from Git Bash alike (observed
2026-12-06, az 2.90.0, against a closed local port and against Graph).
A file also keeps
`$select` away from a shell that would expand it.

`<folder>/snapshot.json`:

```json
{
  "displayName": "Entra policies 20261206",
  "description": "Scheduled snapshot",
  "resources": [
    "microsoft.entra.conditionalaccesspolicy",
    "microsoft.entra.authorizationpolicy"
  ]
}
```

```bash
az rest --method post --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationSnapshots/createSnapshot" --body "@<folder>/snapshot.json" --query "{id: id, status: status}" -o json
```

- **The answer is a job, not the snapshot**: `200 OK` with a
  `configurationSnapshotJob` whose `status` is `notStarted`, which
  "runs asynchronously"
  ([configurationSnapshotJob](https://learn.microsoft.com/graph/api/resources/configurationsnapshotjob),
  read 2026-12-06).
- **Name it in 8 to 32 letters, numbers and spaces**, the admin
  center's own rule for a snapshot
  ([create snapshots](https://learn.microsoft.com/entra/id-governance/tenant-governance/how-to-create-snapshots),
  read 2026-12-06). Whether the API holds a name to it was not seen.

**Then poll the job**, with `<folder>/job-select.json` holding
`{"$select": "id,status,resourceLocation,errorDetails,completedDateTime"}`,
since `resourceLocation` and `errorDetails` are each marked "Requires
`$select` to retrieve":

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationSnapshotJobs/<job id>" --url-parameters "@<folder>/job-select.json" --headers "Prefer=include-unknown-enum-members"
```

| `status` | Means | Do |
| --- | --- | --- |
| `notStarted`, `running` | still extracting; the time "is roughly proportional to the number of resources" (create snapshots) | wait and ask again, a minute apart |
| `succeeded` | the file is at `resourceLocation` | download it |
| `partiallySuccessful` | some resources are missing, or only users or other objects a policy names that the service could not look up; returned only with the `Prefer` header above | read `errorDetails`, and never baseline from it unread, nor commit it in an unattended run, which reports every message instead: where every message opens `Couldn't find`, report each object named and let the user say whether the file is used (`references/graph.md` § "A skipped object") |
| `failed` | no file | read `errorDetails`: a workload the service principal cannot read is step 1's second item |

**A poll, a download or a job's delete refused `429`, `503` or `504` is
sent again; a create never is, and any other refusal is reported.**
`az rest` retries nothing, and prints a refusal as its reason phrase,
`ERROR: Gateway Timeout(<body>)`, which a poll met (observed
2026-12-17, a runner's `az`). `references/graph.md` § "Retrying a
refusal" has the rest:

- **Three resends at most, after 60, 120 and 240 s**, counted afresh
  once a resend is not refused. Past them the run stops and reports
  the job's id, keeping it within its seven-day retention.
- **Never send `createSnapshot` twice**: one that timed out may have
  made a job. List the jobs by the body's `displayName` and report what
  stands, deleting none on a guess.

**Download the file, sort its keys, and write it into the repo:**

```bash
az rest --method get --url "<resourceLocation>" --output-file "<folder>/snapshot-raw.json"
jq -S . "<folder>/snapshot-raw.json" > "<repo>/tenant-config/snapshots/entra-policies.json"
```

- **`resourceLocation` was on Graph's host**, `graph.microsoft.com`, so
  `az rest` attached its own token to the download (observed
  2026-12-17, a runner's `az`), as it does only where the URL "starts
  with an endpoint from `az cloud show --query endpoints`"
  ([az rest](https://learn.microsoft.com/cli/azure/reference-index#az-rest),
  read 2026-12-06). Should one name another host, read what its
  refusal asks for, and never send a Graph token to it by hand.
- **One file per snapshot body, overwritten each run**, so git's
  history is the timeline and a diff is what changed in the tenant.
  Sorted keys keep the diff to that. Two raw downloads a minute apart,
  one authorization policy each, kept every list in the same order
  (observed 2026-12-18, az 2.94.1); other types' lists are unseen, so a
  first diff that is all reordering says theirs do not.
- **The file is the tenant's configuration, with its people in it**: a
  conditional access policy lists "the users excluded from the scope of
  the policy"
  ([Entra resources](https://learn.microsoft.com/graph/utcm-entra-resources),
  read 2026-12-06), each as a UPN, so a renamed user reads as a policy
  change (observed 2026-12-21, one tenant). It goes in a private repo of
  the organization's own, and its rows in no issue, message or other repo.
- **Read the diff before committing it**, and say what changed by
  resource and property: an unexplained change is the finding.

**Then delete the job**, which answers `204`, so the limit never fills:

```bash
az rest --method delete --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationSnapshotJobs/<job id>"
```

**A snapshot kept current is a scheduled job**: the same four calls
and the commit, run by a workload identity holding
`ConfigurationMonitoring.ReadWrite.All`, the permission a snapshot
needs though it only reads the tenant, as an organization's own app
signed in to `az` by OIDC ran it (observed 2026-12-17, a runner's `az`). Size its schedule by step 2's
table before it runs daily.

## 4. Author a baseline from a reviewed snapshot

**A baseline is what the tenant should be, so people decide it.** "A
snapshot captures actual settings, not necessarily approved settings.
Review and edit the captured baseline before reusing it" (create
snapshots). Its schema "matches the schema of configuration baselines"
([configuration management](https://learn.microsoft.com/entra/id-governance/tenant-governance/configuration-management),
read 2026-12-06), so a snapshot is the starting text:

```json
{
  "displayName": "Entra policies",
  "description": "Conditional access and the authorization policy",
  "baseline": {
    "displayName": "Entra policies baseline",
    "resources": [
      {
        "displayName": "Authorization policy",
        "resourceType": "microsoft.entra.authorizationpolicy",
        "properties": {
          "IsSingleInstance": "Yes",
          "AllowInvitesFrom": "AdminsAndGuestInviters",
          "Ensure": "Present"
        }
      }
    ]
  }
}
```

That file is a monitor's whole body: keep it at
`<repo>/tenant-config/monitors/<name>.json`, reviewed by pull request
like any other change.

- **Each resource takes a unique `displayName`, its `resourceType` and
  its `properties`**, and a baseline holds "at least one property of
  one resource"
  ([configurationBaseline](https://learn.microsoft.com/graph/api/resources/configurationbaseline),
  read 2026-12-06). A resource's key property, as `DisplayName` or
  `IsSingleInstance`, is how a drift names the instance.
- **Cut it to what matters.** A property left in is a property that can
  drift; one nobody would act on is noise every six hours. Drop what
  the admin center strips when it imports a snapshot, "snapshot-only
  fields, such as `@odata` metadata and object ID" (create snapshots).
- **A value that differs by tenant goes in a parameter**: the baseline
  declares it under `parameters`, with a `parameterType` of `string`,
  `integer` or `boolean`, a property uses it inside an expression, as
  `[concat('mail@', parameters('FQDN'))]`, and the monitor's own
  `parameters` gives the value
  ([update monitor](https://learn.microsoft.com/graph/api/configurationmonitor-update),
  read 2026-12-06).
- **Count its instances against step 2's table** before it becomes a
  monitor: 200 at most, and four times that against the day's 800.

**Check the file against the schema before it is sent:**

```bash
uvx check-jsonschema --schemafile https://json.schemastore.org/utcm-monitor.json "<repo>/tenant-config/monitors/<name>.json"
```

- **It catches a wrong type or value, never a misspelled name.** A
  resource type the schema lacks and a value outside a property's
  allowed set each failed, exit 1, naming the path, as
  `$.baseline.resources[0].properties.AllowInvitesFrom`; a property
  name with a letter too many passed, `ok -- validation done`, exit 0
  (observed 2026-12-06, check-jsonschema 0.40.0). So read each property
  name against its type's page: the schema will not.
- A pass says the body is well formed, not that the tenant agrees: the
  service was not asked.

## 5. Create the monitor, and know what an update deletes

**Creating, updating and deleting a monitor each change the tenant's
monitoring, so each waits for the user's yes**, given after they have
seen the file, its instance count and what the day's quota then holds.

```bash
az rest --method post --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationMonitors" --body "@<repo>/tenant-config/monitors/<name>.json" --query "{id: id, status: status, mode: mode}" -o json
```

- **`201 Created`, `status` `active`, `mode` `monitorOnly`.** Record
  the `id` beside the file: every later call names it.
- **The first run is within six hours, not at once**: monitors "are
  picked up at fixed times: 6 AM, 12 PM, 6 PM, and 12 AM (all in GMT)"
  ([configurationMonitor](https://learn.microsoft.com/graph/api/resources/configurationmonitor),
  read 2026-12-06). No result before then is no failure.

**An update sends the whole baseline, and deletes that monitor's
history**:

```bash
az rest --method patch --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationMonitors/<monitor id>" --body "@<repo>/tenant-config/monitors/<name>.json"
```

- "When updating the baseline, you must provide the full baseline
  object", and it answers `204` (update monitor).
- "When an administrator updates the baseline of an existing monitor,
  all previously generated monitoring results and detected drifts for
  that monitor are automatically deleted" (API overview). **So save
  step 6's drifts first**, and say this in the ask.
- A body holding only `{"status": "inactive"}` pauses a monitor without
  touching its baseline; `DELETE` on the same URL removes it, `204`.

## 6. Read results and drifts, and settle each drift

**A result says a run happened; a drift says what differs.**
`<folder>/results-query.json`:

```json
{"$filter": "monitorId eq '<monitor id>'", "$orderby": "runInitiationDateTime desc", "$top": "8", "$select": "id,runStatus,driftsCount,runInitiationDateTime,errorDetails"}
```

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationMonitoringResults" --url-parameters "@<folder>/results-query.json"
```

- **`runStatus` is `successful`, `partiallySuccessful` or `failed`.** A
  failed run found nothing because it read nothing: its `driftsCount`
  of 0 is not a clean tenant. Read `errorDetails`, which needs
  `$select`, and send a missing permission back to step 1.

`<folder>/drifts-query.json`:

```json
{"$filter": "status eq 'active'", "$top": "999", "$select": "id,monitorId,resourceType,baselineResourceDisplayName,firstReportedDateTime,status,resourceInstanceIdentifier,driftedProperties"}
```

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/admin/configurationManagement/configurationDrifts" --url-parameters "@<folder>/drifts-query.json"
```

- **Without `$select` a drift comes back with no values**:
  `driftedProperties` and `resourceInstanceIdentifier` each need it.
  Each drifted property carries its `propertyName`, its `currentValue`
  and its `desiredValue`.
- **The filter's literal form is Graph's usual one**; the page says
  `status` supports `eq` and `ne` and shows no example. A `400` on it
  is the form to fix, not an empty tenant.
- **A page holds 100 by default and 999 at most.** Where an answer
  carries `@odata.nextLink`, get that URL whole
  ([paging](https://learn.microsoft.com/graph/paging), read
  2026-12-06), from Bash in single quotes: it holds `&`, which
  PowerShell cuts, and `$`, which double quotes expand.

**Settle each drift one of two ways**, the user's choice per drift:
"either update the resource to match the baseline or update the
baseline to reflect the acceptable current state. The next monitor run
automatically marks the drift as resolved" (deployment guide).

- **An unapproved change is put back where the setting lives**, in its
  admin center or by its own API: the v1.0 TCM API changes nothing.
  Give the admin the resource, the property and both values.
- **An approved change goes into the baseline**: edit the file in git,
  have it reviewed, then step 5's update, which deletes that monitor's
  other drifts too.
- **Keep what must outlive it**: a fixed drift is deleted 30 days after
  it is resolved, so a drift that mattered is written down when it is
  settled, with who decided.

## 7. Preview features, named only

**Each of these is preview and was not run here**; remediation,
`applyOnce` and a deployment change a tenant, while "templates don't
run by themselves; a monitor runs the baseline"
([concept overview](https://learn.microsoft.com/graph/unified-tenant-configuration-management-concept-overview),
read 2026-12-06), and a monitor of another tenant only reads and
reports. This skill names each and stops:

- **Drift remediation**,
  `POST /beta/admin/configurationManagement/configurationDrifts/{id}/remediate`,
  which restores one resource's drifted properties to the baseline's.
- **An `applyOnce` monitor**, which "applies the baseline once in a
  background job on behalf of the signed-in administrator, then makes
  the monitor inactive"
  ([configurationMonitor, beta](https://learn.microsoft.com/graph/api/resources/configurationmonitor?view=graph-rest-beta),
  read 2026-12-06), and stores that administrator's tokens until the
  job has run (authentication setup).
- **Configuration baseline templates** (`configurationTemplate`, on
  beta too), **configuration deployments and monitors of another
  tenant**, in the admin center.

Both API features "support delegated permissions only and are
available through Microsoft Graph beta" (authentication setup), and
their "resource support ... differs from monitoring and snapshots"
([concept overview](https://learn.microsoft.com/graph/unified-tenant-configuration-management-concept-overview),
read 2026-12-06). **Asked for one, read its pages live and treat it as
a change to the tenant**: a plan the user has read, their yes after it,
and a monitor's next run as the check. `references/graph.md` has the
pages.

## 8. Constraints

- **Read, plan, then ask.** Listing and getting need no yes. A
  snapshot spends the month's quota, and a monitor's create, update or
  delete changes what the tenant watches: each waits for a yes given
  after the user saw what it sends.
- **Never add the service principal, grant it a permission, consent to
  one or activate a role for the user.** A refusal is reported with
  what it needs, and stops the run, bar step 1's read of that principal.
- **One tenant per repo folder and per scratch folder, and the pin
  checked first** (step 1).
- **A snapshot stays in the organization's own private repo**, and its
  values out of issues, messages and any other repo.
- **Graph by REST only**, through `az rest`: no PowerShell module,
  which signs in apart from `az` and its tenant pin. The one exception
  is the admin's, where Exchange, Defender and Purview take their roles
  only in their own PowerShell (`references/setup.md`).
- **Nothing in step 7 runs on this skill's word.**
