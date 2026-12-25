# Tenant Configuration Management: the Graph calls

Read from `SKILL.md` when a call is refused, a property comes back
missing, or a step needs a call the body does not spell out. Every
path is under
`https://graph.microsoft.com/v1.0/admin/configurationManagement`, and
every line is from the Learn page it links, read 2026-12-06, bar the
lines marked observed. **List monitors and the snapshot job's calls,
create, list, get, the download and delete, have run against a
tenant**; the
monitors' other calls and the drifts' have not. The limits, and the
licences that raise
them, are in `SKILL.md` step 2 and nowhere else.

## The calls

Each needs `ConfigurationMonitoring.Read.All` (R) or
`ConfigurationMonitoring.ReadWrite.All` (RW), delegated or application
alike, and "AdminConsentRequired: Yes" for both
([permissions reference](https://learn.microsoft.com/graph/permissions-reference)).

| Call | Method and path | Needs | Answers |
| --- | --- | --- | --- |
| [Create snapshot](https://learn.microsoft.com/graph/api/configurationbaseline-createsnapshot) | `POST /configurationSnapshots/createSnapshot` | RW | `200`, a snapshot job |
| [List snapshot jobs](https://learn.microsoft.com/graph/api/configurationmanagement-list-configurationsnapshotjobs) | `GET /configurationSnapshotJobs` | R | `200` |
| [Get snapshot job](https://learn.microsoft.com/graph/api/configurationsnapshotjob-get) | `GET /configurationSnapshotJobs/{id}` | R | `200` |
| [Delete snapshot job](https://learn.microsoft.com/graph/api/configurationsnapshotjob-delete) | `DELETE /configurationSnapshotJobs/{id}` | RW | `204` |
| [Create monitor](https://learn.microsoft.com/graph/api/configurationmanagement-post-configurationmonitors) | `POST /configurationMonitors` | RW | `201`, the monitor |
| [List monitors](https://learn.microsoft.com/graph/api/configurationmanagement-list-configurationmonitors) | `GET /configurationMonitors` | R | `200` |
| [Get monitor](https://learn.microsoft.com/graph/api/configurationmonitor-get) | `GET /configurationMonitors/{id}` | R | `200` |
| [Get a monitor's baseline](https://learn.microsoft.com/graph/api/configurationbaseline-get) | `GET /configurationMonitors/{id}/baseline` | R | `200` |
| [Update monitor](https://learn.microsoft.com/graph/api/configurationmonitor-update) | `PATCH /configurationMonitors/{id}` | RW | `204` |
| [Delete monitor](https://learn.microsoft.com/graph/api/configurationmonitor-delete) | `DELETE /configurationMonitors/{id}` | RW | `204` |
| [List monitoring results](https://learn.microsoft.com/graph/api/configurationmanagement-list-configurationmonitoringresults) | `GET /configurationMonitoringResults` | R | `200` |
| [List drifts](https://learn.microsoft.com/graph/api/configurationmanagement-list-configurationdrifts) | `GET /configurationDrifts` | R | `200` |
| [Get drift](https://learn.microsoft.com/graph/api/configurationdrift-get) | `GET /configurationDrifts/{id}` | R | `200` |

- **Each list takes `$select`, `$filter`, `$orderBy` and `$top`**, with
  "the default page size is 100 items and the maximum page size is 999
  items"; each get takes `$select` alone.
- **A snapshot needs RW though it changes nothing in the tenant**: the
  setup page's table gives "Snapshots" the write permission, for a user
  and a service principal alike
  ([authentication setup](https://learn.microsoft.com/graph/utcm-authentication-setup)).
- **No call here is a personal Microsoft account's**: each page marks
  that row "Not supported".

## What only `$select` returns

A property marked "Requires `$select` to retrieve" is absent from a
plain read, with no error.

| Resource | Needs `$select` | Filters and sorts on |
| --- | --- | --- |
| [configurationSnapshotJob](https://learn.microsoft.com/graph/api/resources/configurationsnapshotjob) | `resourceLocation`, `errorDetails`, `resources`, `createdBy` | `status`, `displayName`, `createdDateTime`, `completedDateTime`, `id` |
| [configurationMonitor](https://learn.microsoft.com/graph/api/resources/configurationmonitor) | `createdBy`, `lastModifiedBy`, `inactivationReason`, `parameters`, and the `baseline` relationship, which also supports `$expand` | `status`, `mode`, `displayName`, `createdDateTime`, `id` |
| [configurationMonitoringResult](https://learn.microsoft.com/graph/api/resources/configurationmonitoringresult) | `errorDetails` | `monitorId` (filter only), `runStatus`, `driftsCount`, `runInitiationDateTime`, `runCompletionDateTime` |
| [configurationDrift](https://learn.microsoft.com/graph/api/resources/configurationdrift) | `driftedProperties`, `resourceInstanceIdentifier` | `status`, `monitorId` and `resourceType` (filter only), `baselineResourceDisplayName`, `firstReportedDateTime` |

Learn's sample answers show some of these on a plain read. The tables
are the rule to code to: ask for each by name.

## Status values

- **A snapshot job's `status`**: `notStarted`, `running`, `succeeded`,
  `failed`, `partiallySuccessful`. The last is an evolvable enum's
  later member: "use the `Prefer: include-unknown-enum-members` request
  header to get" it (configurationSnapshotJob), since "by default, a
  GET operation returns only known members"
  ([best practices](https://learn.microsoft.com/graph/best-practices-concept)).
  What a plain read shows in its place was not seen.
- **A monitor's `status`**: `active` or `inactive`; its `mode` in v1.0
  is `monitorOnly` (configurationMonitor).
- **A run's `runStatus`**: `successful`, `partiallySuccessful`, `failed`
  (configurationMonitoringResult).
- **A drift's `status`**: `active` or `fixed`
  (configurationDrift).

## A monitor's body

```json
{
  "displayName": "<name>",
  "description": "<optional>",
  "baseline": {
    "displayName": "<name>",
    "description": "<optional>",
    "parameters": [
      {"displayName": "FQDN", "description": "<optional>", "parameterType": "String"}
    ],
    "resources": [
      {
        "displayName": "<unique name>",
        "resourceType": "microsoft.<workload>.<type>",
        "properties": {"<Key property>": "<value>", "Ensure": "Present"}
      }
    ]
  },
  "parameters": {"FQDN": "<this tenant's value>"}
}
```

- **Create takes** `displayName` and `baseline`, required, and
  `description` and `parameters`, optional (Create monitor).
- **Update takes** any of those and `status`, and "when updating the
  baseline, you must provide the full baseline object" (Update
  monitor).
- **`monitorRunFrequencyInHours` is read, never set**: "a monitor
  cannot be configured to run at any other frequency"
  ([API overview](https://learn.microsoft.com/graph/api/resources/unified-tenant-configuration-management-api-overview)).
- **Property names are the resource type's own**, as each workload's
  page and
  [the schema](https://json.schemastore.org/utcm-monitor.json) list
  them, with their allowed values. The schema's top level is this body:
  `displayName`, `description`, `baseline`, `parameters` and `id`
  (fetched 2026-12-06).

## The `az rest` forms

`az rest` "attaches header `Authorization: Bearer <token>`", and "the
target resource of the token is derived from --url if --url starts
with an endpoint from `az cloud show --query endpoints`"
([az rest](https://learn.microsoft.com/cli/azure/reference-index#az-rest)),
as Graph's does.

- **`--body "@<file>"`**: "Use @{file} to load from a file", and a
  JSON body sets its own `Content-Type`.
- **`--url-parameters "@<file>"`**: a JSON object of query parameters.
  A file holding `$select`, a `$filter` with spaces and quotes, and
  `$top` reached the wire as one encoded query, from PowerShell and
  from Git Bash (observed 2026-12-06, az 2.90.0, against a closed local
  port).
- **Never a query in the URL from PowerShell**: `?a=1&b=2&c=3` went out
  as `?a=1`, the rest read as commands, `'b' is not recognized as an
  internal or external command` (observed 2026-12-06, az 2.90.0).
- **`--headers "Prefer=include-unknown-enum-members"`**: headers are
  "space-separated headers in KEY=VALUE format".
- **`--output-file <file>`** saves the response payload, and
  **`--skip-authorization-header`** sends no token: the form for a
  `resourceLocation` whose host is not Graph's, where it asks for none.
- **An `@odata.nextLink` is sent whole**, since "any other query
  parameters that were present in the original request are also
  encoded in this URL"
  ([paging](https://learn.microsoft.com/graph/paging)): from Bash, in
  single quotes.

## What a refusal means

Each is what the pages imply, to check against Graph's own `code` and
`message`, bar the rows marked observed.

| Answer | Most likely | Then |
| --- | --- | --- |
| `403` on any call, `UnknownError` with an empty message (observed 2026-12-06, az 2.90.0) | the token lacks the `ConfigurationMonitoring` permission the table above names, or the service principal is not added: the answer does not say which, and it stayed once the principal was added (observed 2026-12-08, az 2.90.0) | check both by `SKILL.md` step 1; an admin grants and consents, to an app of the organization's own; report and stop |
| `AADSTS65002` asking a token for a `ConfigurationMonitoring` scope (observed 2026-12-08, az 2.90.0) | the client is a Microsoft first-party app, as the Azure CLI's is, which no grant in the tenant reaches | an app of the organization's own (`setup.md` § "The caller's permission") |
| `ERROR: Gateway Timeout(...)` mid-poll, a `504` whose body is `UnknownError` (observed 2026-12-17, a runner's `az`); `Too Many Requests` or `Service Unavailable` | a transient refusal, which `az rest` does not retry | a poll, a download or a job's delete again, never a create, and any other refusal reported: § "Retrying a refusal" |
| a snapshot job `failed`, or `partiallySuccessful` with any message but the next row's | the service principal cannot read a workload in the body | `errorDetails`, then `setup.md` |
| a snapshot job `partiallySuccessful` whose every message opens `Couldn't find`, such as `Couldn't find IncludedUser '<id>', that is defined in policy '<name>'. Skipping user.` (observed 2026-12-21, one tenant) | the lookup of an object the policy names failed, and the file holds the policy without it | § "A skipped object", before the file is used |
| a run `failed` with `driftsCount` 0 | the service principal cannot read a workload in the monitor's baseline | its `errorDetails`, then `setup.md` |
| a create refused with jobs standing | the kept-jobs limit, which 20 did not reach in one tenant (`SKILL.md` step 2) | delete a job whose file is saved |
| a create refused late in a month | the month's snapshot quota | wait, or cut the body's resources |
| any call refused in a national cloud | the service is global only | no route |

## A skipped object

**`Couldn't find … Skipping user.` does not say the user is gone.** In the
tenant it was seen in, the users had been deleted from the directory
(observed 2026-12-21), but the words are
[Microsoft365DSC](https://github.com/microsoft/Microsoft365DSC/blob/Dev/Modules/Microsoft365DSC/DscResources/MSFT_AADConditionalAccessPolicy/MSFT_AADConditionalAccessPolicy.psm1)'s,
which prints them for any failed lookup, a missing `User.Read.All` or a
throttle included. It prints the like for a group, a role, an
application, terms of use and a named location, all unseen here (read
2026-12-23; that the service runs the same code is inferred). A
Microsoft-managed policy is a standing source of deleted users, since an
admin can change only its state and exclusions
([managed policies](https://learn.microsoft.com/entra/identity/conditional-access/managed-policies),
read 2026-12-22).

**So report each object, its kind, its ID and the policy that names it,
and let the user say whether the file is used.** Look none up here: this
skill's app holds `ConfigurationMonitoring` alone, where reading a user
takes `User.Read.All` from an app
([Get user](https://learn.microsoft.com/graph/api/user-get), read
2026-12-23), so its refusal says nothing of the object. Tell the user what
reads as gone and is not: a lookup in another tenant, one that was refused
or failed, and one by the wrong kind of ID, since an application's is its
application ID and a role's its role template's (the module's lookups,
read 2026-12-23).

**A run with no one to ask commits nothing**: it reports the objects and
leaves the last committed file standing. A job that meets the same deleted user
at every run stops at every run, and its snapshots are taken by hand.
**The user's answer covers that one file**: keep no list of IDs confirmed
gone to spare the next run. A deleted user can be restored for 30 days
([restore](https://learn.microsoft.com/graph/api/directory-deleteditems-restore),
read 2026-12-24), and one restored but still listed would read as
removed from the policy at the next lookup that failed.

**Where one still exists, the file lost it, so never baseline from it.**
Have an admin check that the TCM service principal holds what the policy
type's section lists (`setup.md`), and take the snapshot again, once: the
same object named again is reported, not retried.

## Retrying a refusal

`az rest` makes one request a call and retries none, exits 1 on an
HTTP error, and prints `ERROR: <reason phrase>(<body>)` on stderr:
`Too Many Requests`, `Service Unavailable` or `Gateway Timeout` for a
`429`, `503` or `504`. A response's `Retry-After` shows only under
`--debug`, as an `INFO` line, `'Retry-After': '<seconds>'`, among every
other header and the body (observed 2026-12-18, az 2.90.0, a local server answering 429, 503 and 504).

- **Only the poll, the download and a job's delete are sent again**,
  on those three codes; any other refusal is reported, its reason
  phrase and body as `az` printed them.
- **Three resends at most, after 60, 120 and 240 s, `Retry-After`
  unread**, the count starting afresh once a resend is not refused,
  since a job is polled many times. The first wait is the poll's own
  minute, so a refused poll is never sent sooner than one that was
  not, as Graph says to "avoid immediate retries, because all requests
  accrue against your usage limits"
  ([throttling](https://learn.microsoft.com/graph/throttling), read
  2026-12-18). Graph's guidance is to "wait the number of seconds
  specified in the `Retry-After` header", and "if no `Retry-After`
  header is provided by the response", an exponential backoff
  ([throttling](https://learn.microsoft.com/graph/throttling)), a `503`
  taking "a back-off strategy similar to 429"
  ([best practices](https://learn.microsoft.com/graph/best-practices-concept#handle-responses-effectively)),
  both read 2026-12-18; neither page names the `504`. So a `429`
  naming more than the wait is resent early, a case not yet met
  (observed none by 2026-12-18, az 2.94.1, two probe runs of 20 jobs in one tenant).
  `--debug` stays off these calls. It writes to stderr on every call,
  a good call's response content included, as the `ERROR` line goes
  there too (observed 2026-12-18, az 2.90.0, a local server), so a file
  taking its stderr takes that line. A download's would log the
  snapshot, its people included, unless `az` skips its body as an
  attachment or binary data, which depends on a content type no run
  here has recorded. Windows PowerShell under
  `$ErrorActionPreference = 'Stop'` stops on redirected native stderr,
  which "beginning in PowerShell 7.2" that preference no longer
  affects
  ([about_Preference_Variables](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_preference_variables),
  read 2026-12-18).
- **A resent delete answered `404` finds the job gone.** A throttled
  request fails ([throttling](https://learn.microsoft.com/graph/throttling),
  read 2026-12-18), so where every refusal before it was a `429`,
  something else removed the job: another run, an admin, or the
  retention after which jobs and their snapshots are deleted, 7 days
  ([configuration management](https://learn.microsoft.com/entra/id-governance/tenant-governance/configuration-management),
  read 2026-12-18). After any `503` or `504` among them, this run's
  own delete may have.
- **Past the third resend** the run stops and reports the job's id,
  keeping it within that retention: a poll's job, whose snapshot may
  be ready and whose quota is spent, as a download's; a delete reports
  the id it left standing.
- **A create is never sent again**, a snapshot's or a monitor's: one
  that timed out may have made the object, and a second spends quota
  twice or makes a duplicate against the limits. List by the body's
  `displayName`, selecting `createdBy` and `createdDateTime`, and
  report what stands, deleting nothing on a guess.

## Preview, on the beta endpoint

Named in `SKILL.md` step 7 and not run. The pages to read live first:

- [configurationDrift: remediate](https://learn.microsoft.com/graph/api/configurationdrift-remediate?view=graph-rest-beta):
  synchronous, on one resource instance; `200` returns a result whose
  `status` says whether it worked, "the current preview doesn't return
  partial results", and "an already-fixed drift returns `409
  Conflict`". Delegated only.
- [configurationMonitor, beta](https://learn.microsoft.com/graph/api/resources/configurationmonitor?view=graph-rest-beta):
  `mode` gains `applyOnce`, after which the monitor is `inactive`, and
  "to run an inactive `applyOnce` monitor again, update its **status**
  to `active`".
- [Supported resources for remediation and applyOnce](https://learn.microsoft.com/graph/utcm-remediation-applyonce-resources):
  the resources either may change, a list of its own, since
  "monitoring and snapshot support doesn't establish support for these
  operations" (authentication setup), each with the delegated
  permission the service principal needs and the role the signed-in
  user needs.
- [Set up permissions for remediation and applyOnce](https://learn.microsoft.com/graph/utcm-authentication-setup#set-up-permissions-for-remediation-and-applyonce-preview):
  three principals need permissions, the calling app, the service
  principal and the signed-in user, and an `applyOnce` monitor stores
  the administrator's tokens, "including the refresh token, until the
  job has run".
