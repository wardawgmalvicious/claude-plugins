# The Graph calls behind the audit

Every call `org-data.py` makes, with the Learn page that sets its shape,
its permission and its limits; then the one-off reads worth making by
hand, and what a refusal means. All on Microsoft Graph v1.0, each page
read on 2026-12-06 unless a line gives its own date.

## The read: every user with their manager

```http
GET https://graph.microsoft.com/v1.0/users?$select=id,userPrincipalName,displayName,userType,accountEnabled,createdDateTime,assignedLicenses,onPremisesSyncEnabled,department,jobTitle,companyName,officeLocation,employeeId,employeeType&$expand=manager&$top=999
```

- **`$select` is not optional.** By default the list returns "only a
  limited set of properties", among the audited ones `jobTitle` and
  `officeLocation` alone; `department`, `companyName`, `employeeId`,
  `employeeType`, `accountEnabled`, `createdDateTime`,
  `assignedLicenses`, `userType` and `onPremisesSyncEnabled` each say
  "Requires `$select` to retrieve"
  ([List users](https://learn.microsoft.com/graph/api/user-list),
  [user resource](https://learn.microsoft.com/graph/api/resources/user)).
- **Pages hold 100 by default and 999 at most**, 500 where
  `signInActivity` is selected, and "`$skip` isn't supported" (List
  users), which says nothing of `$expand`. With `$expand=manager` a
  page held 100 though `$top` asked 999, and the last `nextLink` led to
  an empty page: 200 users in pages of 100, 100 and 0, where the same
  read with no `$expand` came back in one (observed 2026-12-06, Graph
  v1.0). So size a read at 100 users a request.
- **Follow `@odata.nextLink` whole**: "Use the entire URL in the
  `@odata.nextLink` property", and "Don't try to extract the
  `$skiptoken` or `$skip` value and use it in a different request"
  ([paging](https://learn.microsoft.com/graph/paging)). The script
  follows a link only to the host it began on.
- **`$expand=manager` gives one level.** `$expand` on a directory
  relationship "Returns a maximum of 20 objects", has "No support for
  more than one level of expand" and no nested `$select`
  ([known issues](https://learn.microsoft.com/graph/known-issues#some-limitations-apply-to-query-parameters)).
  A manager is one object, so the cap does not bite; `directReports` is
  many, so the script never expands it, and builds the tree from each
  user's manager.
- **`assignedLicenses` counts a licence inherited from a group too**:
  it "doesn't differentiate between directly assigned and inherited
  licenses" (user resource).
- **No `$filter`.** The script reads every user and sorts members from
  guests afterwards, by `userType`. Whether a filter combines with
  `$expand=manager` was not checked, and advanced queries "don't
  currently support `$expand`"
  ([advanced queries](https://learn.microsoft.com/graph/aad-advanced-queries)).
- **Permissions**, least first: delegated `User.ReadBasic.All`,
  `User.Read.All`, `User.ReadWrite.All`, `Directory.Read.All`,
  `Directory.ReadWrite.All`; application `User.Read.All` and up. "Guests
  can't call this API" (List users).

## The sign-ins read, on `fetch --sign-ins`

```http
GET https://graph.microsoft.com/v1.0/users?$select=id,signInActivity&$top=500
```

- **Its own request, sent first and joined on `id`**: the page's example selects
  `signInActivity` with no `$expand` (List users, example 11, read
  2026-12-22), and whether it combines with `$expand=manager` was not
  checked. A page holds 500 at most.
- **It needs "a Microsoft Entra ID P1 or P2 license and the
  `AuditLog.Read.All` permission"** (List users, read 2026-12-22), beside
  the main read's. **The token wants `Directory.Read.All` too**: with
  `AuditLog.Read.All` alone it can be refused "intermittently" for a
  licence the tenant holds, since the other permission reads the
  licensing where it is not cached
  ([premium licence error](https://learn.microsoft.com/troubleshoot/entra/entra-id/users-groups-entra-apis/b2c-or-tenant-premium-license-sign-in-activities),
  read 2026-12-22). For a user, Reports Reader is the least role for the
  activity logs
  ([inactive accounts](https://learn.microsoft.com/entra/identity/monitoring-health/howto-manage-inactive-user-accounts),
  read 2026-12-22); whether this read enforces it was not checked.
  **A missing `Directory.Read.All` is a reason to try, not to stop**:
  `fetch` sends this read first, so a refusal costs one call. The Azure
  CLI's token, with `AuditLog.Read.All` and `Directory.AccessAsUser.All`
  but not that scope, passed first time for a Global Reader
  (observed 2026-12-22, az 2.90.0, one run), which does not show what
  carried it.
- **Only `lastSuccessfulSignInDateTime` means a sign-in**, so the script
  keeps that one alone. `lastSignInDateTime` and
  `lastNonInteractiveSignInDateTime` each record an attempt, successful
  or not, and the last success is kept since 2023-12-01 with no backfill
  ([signInActivity](https://learn.microsoft.com/graph/api/resources/signinactivity),
  read 2026-12-22). A password spray can keep an unused account's
  `lastSignInDateTime` a day old, and a sign-in that fails with `700082`
  moves the other, while the last success stays months back (observed
  2026-12-21, one tenant).
- **Learn gives this read its own limit, 10 requests a minute per app**,
  in one tenant and across all of them alike (`GET signInActivity`,
  [reports limits](https://learn.microsoft.com/graph/throttling-limits#identity-and-access-reports-service-limits),
  read 2026-12-24), so a tenant past about 5,000 users can meet it, and
  the Azure CLI's token shares it with other `az` users. `fetch` waits
  out the `429`'s `Retry-After`, which that page's limits come with
  unless it says otherwise
  ([throttling](https://learn.microsoft.com/graph/throttling), read
  2026-12-24). Where it still ends on a `429`, it wrote nothing, and a
  rerun starts from the first page: run it without the flag.
- **`none recorded` under `lastSuccessfulSignInDateTime` in
  `findings.csv` has three causes in a read that worked**: an
  account that never signed in or last did "before April 2020", which
  comes back with no `signInActivity`
  ([user resource](https://learn.microsoft.com/graph/api/resources/user),
  read 2026-12-22); one whose last success came before 2023-12-01; and
  one with failed attempts only. Where every user reads so, suspect the
  licence or the permission first, as `fetch` notes.

## The writes

```http
PATCH https://graph.microsoft.com/v1.0/users/{id}
Content-Type: application/json

{"department": "Finance", "jobTitle": "Accountant"}
```

- "supply *only* the values for properties to update", and success is
  `204 No Content`
  ([Update user](https://learn.microsoft.com/graph/api/user-update)).
- Least permission `User.ReadUpdate.All`, delegated or application;
  higher, `User.ReadWrite.All` and `Directory.ReadWrite.All`.
- **None of the audited attributes is a sensitive action**, which are
  `accountEnabled`, the phones, `onPremisesImmutableId`, `otherMails`,
  the password profile and the user principal name
  ([users overview](https://learn.microsoft.com/graph/api/resources/users#sensitive-actions)).
  The script writes none of those.
- **A synced user may refuse**: "the ability to update certain
  properties is additionally determined by the source of authority and
  whether synchronization is enabled" (Update user). The script plans
  no change for a user whose `onPremisesSyncEnabled` is true.
- Stated maximums: `department` and `companyName` 64 characters,
  `jobTitle` 128, `employeeId` 16 (user resource). It states none for
  `officeLocation` or `employeeType`.

```http
PUT https://graph.microsoft.com/v1.0/users/{id}/manager/$ref
Content-Type: application/json

{"@odata.id": "https://graph.microsoft.com/v1.0/users/{manager id}"}
```

- Success is `204 No Content`; the body's `@odata.id` is "the read URL"
  of the user or organizational contact to assign
  ([Assign manager](https://learn.microsoft.com/graph/api/user-post-manager)).
  "You cannot assign direct reports; instead, use this API."
- Least permission `User.ReadWrite.All`, delegated or application.
- `DELETE /users/{id}/manager/$ref` removes a manager, same permission
  ([Remove manager](https://learn.microsoft.com/graph/api/user-delete-manager)).
  The script never sends it: an empty cell changes nothing.

**Which directory role.** `microsoft.directory/users/manager/update` and
`microsoft.directory/users/basic/update` are held by User Administrator,
whose page says "Update most user properties for all users, including
all administrators", and also by Directory Writers, Authentication
Administrator, Privileged Authentication Administrator, Intune
Administrator and the two Partner Support roles
([built-in roles](https://learn.microsoft.com/entra/identity/role-based-access-control/permissions-reference)).
Global Administrator's own list was not read. User Administrator is the
one to ask for: the admin center's profile page names it too.

**A custom role serves too**, under Microsoft Entra ID P1: Learn's
permissions for one include `microsoft.directory/users/basic/update`,
`microsoft.directory/users/jobInfo/update` ("Update job information of
users") and `microsoft.directory/users/manager/update`, naming no
property each covers
([custom user permissions](https://learn.microsoft.com/entra/identity/role-based-access-control/custom-user-permissions),
read 2026-12-08), and no built-in role's list holds `jobInfo/update`
(built-in roles, read 2026-12-08). One holding the first two among six
others wrote `department` (observed 2026-12-08, az 2.90.0, one
tenant), which does not say which of them carried it; no manager `PUT`
was sent under one. So ask for all three.

## Throttling

- A throttled call answers `429`, and "The failed response includes the
  `Retry-After` response header"; with none, back off exponentially
  ([throttling](https://learn.microsoft.com/graph/throttling)). The
  script does both, five tries a call.
- The sign-ins read has a lower limit of its own (§ "The sign-ins
  read"). For directory objects the quota is per application and tenant, in
  ResourceUnits per 10 seconds: 3,500 under 50 users, 5,000 from 50 to
  500, 8,000 above. `GET users` costs 2; "`$select` decreases cost by
  1" and "`$expand` increases cost by 1". Writes: 3,000 requests per 2
  minutes 30 seconds per application and tenant
  ([service-specific limits](https://learn.microsoft.com/graph/throttling-limits#identity-and-access-service-limits)).
  A page of users is one request, so a read of thousands of users is
  tens of units; a sheet of a few thousand writes is where the write
  quota could be met, and the script sends them one at a time.

## One-off reads by `az rest`

**Pass the query in a file, never in the URL.** From PowerShell,
`az.cmd` cuts a URL at its first `&`, and the request goes out with only
its first parameter (observed 2026-12-06, az 2.90.0); from Git Bash the
same URL arrived whole. `--url-parameters @<file>` takes a JSON object
of query parameters
([az rest](https://learn.microsoft.com/cli/azure/reference-index#az-rest)).
Write the file with an editor or the Write tool:

```json
{"$select": "id,displayName", "$expand": "manager($levels=max;$select=id,displayName,userPrincipalName)"}
```

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/users/<id or user principal name>" --url-parameters "@<folder>/chain.json" --headers "ConsistencyLevel=eventual"
```

- **That is one person's chain to the top**: `$levels=max` returns every
  manager above, "only supported on a single user", and "requires the
  **ConsistencyLevel** header set to `eventual`"; here `$select` inside
  the `$expand` is allowed
  ([List manager](https://learn.microsoft.com/graph/api/user-list-manager)).
  The call was not run here.
- **One account's sign-ins are read by object id only**, with
  `{"$select": "displayName,signInActivity"}` in the file. By user
  principal name it answered `400`, "Get By Key only supports UserId and
  the key has to be a valid Guid", where the same name with
  `$select=createdDateTime` answered `200` (observed 2026-12-21, two
  reads; Learn's Get user page does not say so).
- **Before a report names an attempt's date, look the attempt up**: its
  log entry says whether it failed. Match `lastSignInRequestId` to an
  entry in v1.0's `/auditLogs/signIns`, which holds interactive and
  successful federated sign-ins
  ([List signIns](https://learn.microsoft.com/graph/api/signin-list),
  read 2026-12-22). **That list has no entry for
  `lastNonInteractiveSignInRequestId`, which proves nothing**: beta alone
  returns those, for the filter
  `signInEventTypes/any(t: t eq 'nonInteractiveUser')` beside a
  `createdDateTime` range
  ([List signIns, beta](https://learn.microsoft.com/graph/api/signin-list?view=graph-rest-beta),
  read 2026-12-22; not run here). The logs go back 30 days under P1 or P2
  ([data retention](https://learn.microsoft.com/entra/identity/monitoring-health/reference-reports-data-retention),
  read 2026-12-22); past them, name the last success alone.
- `GET /users/{id}/manager` answers `404` for a user with none (List
  manager), which is no error.
- `GET /users/{id}/directReports` lists one level: it "doesn't support
  getting the direct report chain beyond the specified user's direct
  reports"
  ([List directReports](https://learn.microsoft.com/graph/api/user-list-directreports)).
- `az rest` picks the token's resource from the URL where it "starts
  with an endpoint from `az cloud show --query endpoints`" (az rest), as
  Graph's does; the script asks for the same token by
  `az account get-access-token --resource-type ms-graph`
  ([az account](https://learn.microsoft.com/cli/azure/account#az-account-get-access-token)).

## What a refusal means

The script prints the status with the `code` and `message` of Graph's
error body. The statuses are Learn's
([error responses](https://learn.microsoft.com/graph/errors)); the last
column is this skill's reading of each for these calls, and none was
seen from a tenant.

| Answer | Learn says | Here, most likely |
| --- | --- | --- |
| exit 3, `az gave no Microsoft Graph token` | not Graph's: `az` gave none | signed out, or the wrong pin: the user's `az login`, in the pinned tenant |
| `401` | "Required authentication information is either missing or not valid for the resource" | an expired or foreign token: sign in again, or replace `GRAPH_TOKEN` |
| `403` on the read | "The user does not have enough permission or does not have a required license" | no permission to list users, or a guest's sign-in |
| `Neither tenant is B2C or tenant doesn't have premium license`, on the sign-ins | check the licence, then both permissions (premium licence error) | no premium licence: `fetch` without `--sign-ins`; or, in a licensed tenant, a token without `Directory.Read.All`: add it, though a rerun may pass |
| any other `403` on the sign-ins | as on the read | sent first, so run `fetch` without `--sign-ins`: refused too, it is the `403` on the read; else no `AuditLog.Read.All`, or no Reports Reader role |
| `403` on a write | the same as on the read | no write permission or role: User Administrator or a custom role holding the three above, activated if eligible, or an app with the write permission |
| `404` on a write | "The requested resource doesn't exist" | the user was deleted since the fetch, or the folder is another tenant's: fetch again |
| `400` on a write | "malformed or incorrect" | a value Graph rejects: read its message, correct the cell |
| `429` after every retry | "Client application has been throttled" | on the sign-ins, `fetch` without `--sign-ins`; else wait, fetch again, and plan again: what already applied drops out of the plan |

A `403` whose message names `insufficient_claims` is Conditional Access
refusing the sign-in, not a missing role (error responses).
