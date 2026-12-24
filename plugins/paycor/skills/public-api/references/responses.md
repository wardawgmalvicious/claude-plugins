# Responses: shapes and what each failure means

The shapes Paycor documents, the routes behind an employee's IDs and
hours, and a table from symptom to cause. Each is cited or observed as
in `SKILL.md`: the API reference is the page at `/explore` and the two
OpenAPI documents it embeds, read 2026-12-04 unless a line says later; a
line marked *a client* was seen by a client repo's session on the date
given.

## A token response

From the code exchange and from a refresh alike
(Guides § API Overview, read 2026-12-04):

| Property | Holds |
| --- | --- |
| `access_token` | the token "to be passed in the "Authorization" header for future requests" |
| `expires_in` | "Amount of time in seconds that the "access_token" is valid" |
| `token_type` | `Bearer` |
| `refresh_token` | "The latest refresh token, which can be exchanged for a new access token when expired" |

## A paged list

The v1 document holds 84 paged schemas, and 83 of them, each named
`PagedResultOf` and its record, hold the same four properties
(API reference, read 2026-12-04):

| Property | Holds |
| --- | --- |
| `records` | the page, at most 100, or 200 on the legal entity employee list (`SKILL.md` §4) |
| `hasMoreResults` | "Whether additional API result records exist on the Paycor system" |
| `continuationToken` | a GUID to send back as the `continuationToken` query parameter, "Used when partner is building their own URL" |
| `additionalResultsUrl` | the next request's path and query, filters and `include` kept |

The document calls it "pagination of results if maximum of 100 records
per response is exceeded", which the legal entity employee list's own
200 response raises to 200 (`SKILL.md` §4).

The 84th, `ReportDetailsPublic`, differs: it is the 200 response of
`GET /v1/Reporting/Details/Public/{transactionId}`, a file-import
reporting route outside this skill, it holds `records`,
`hasMoreResults` and `continuationToken` but no `additionalResultsUrl`,
and its operation takes the token as `ContinuationToken`, capitalized.
So 94 of the document's 236 operations page, 93 of them by
`continuationToken`.

**Some GETs answer a bare JSON array instead**, with none of these
properties, so read the array itself, never `SKILL.md` §4's `records()`,
which fails on it: the time card routes named under "Time card punches
and hours", and `/v1/employees/{employeeId}/timeoffplanassignment`,
`/v1/legalentities/{legalEntityId}/statusReasons/{statusCategory}` and
`/v1/legalentities/{legalEntityId}/timeOffRequestsErrorLog/{trackingId}`,
besides four perk deduction routes outside this skill. The operation's
200 schema says which. The error log takes a `continuationToken` its
answer never gives, as `employeePunches` and `employeeHours` do, so
whether a long answer is cut off is as unchecked there (API reference,
read 2026-12-23).

**List a page's keys, never its values**, to show a record's shape
(`SKILL.md` §7). This prints each leaf's dotted path once, null and
`false` leaves included, with array indexes dropped:

```bash
jq -r '[.records[] | paths(type != "object" and type != "array") | map(select(type == "string")) | join(".")] | unique[]'
```

`paths(scalars)` drops every leaf that is null or `false`, such as an
empty `positionData` or an `isFullTime` of `false` (observed 2026-12-19,
jq 1.8.2).

## An employee record and its parts

The legal entity employee list, v1 and v2, and v2's
`/v2/employees/{employeeId}`, whose v1 twin the reference page hides,
answer much the same record, its parts filled by `include` (`SKILL.md`
§2). Beside the parts, v1 alone has `alternateEmployeeNumber` and
`badgeNumber`, the latter "currently unavailable", and v2 alone
`lastName2`, `workCountryCode` and `workerCategory`: code keyed on a v1
field finds nothing in v2, with no error (API reference, read
2026-12-23). The tenant employee list takes no `include`: it gives the ID, the
number, the name and a link. Each part's Data Access is "View Legal
Entity Employees" and the part's name on the list, "View Employee" and
the part's name on the single record (API reference, read 2026-12-22):

| `include` | Fills | Fields |
| --- | --- | --- |
| `Status` | `statusData` | `status`, `type`, `flsa`, `isFullTime`, `eligibleForRehire`, `leaveReason`, `leaveStartDate` |
| `EmploymentDates` | `employmentDateData` | `hireDate`, `reHireDate`, `adjustedHireDate`, `seniorityDate`, `terminationDate`, `terminationReason` |
| `Position` | `positionData` | `jobTitle`, `jobCode`, `payGroupId`, `effectiveEndDate`, `manager`; v1 `effectiveStartDate`; v2 `departmentEffectiveDate` |
| `WorkLocation` | `workLocation` | `id`, `name`, `type`, `streetLine1`, `city`, `county`, `state`, `zipCode`, `country` |

One client's page read under the first two parts returned the key names
above (observed 2026-12-18, a client).

- **`flsa`** is `HourlyExempt`, `HourlyNonExempt`, `SalaryExempt` or
  `SalaryNonExempt`: how the pay is set and the exemption, in one value.
- **`type`** is `Casual`, `IndependentContractor`, `Regular`, `Seasonal`,
  `Temporary` or `Variable`. Full or part time is not among them: that
  is `isFullTime`, a boolean that can be null.
- **`status`**, and the list's `statusFilter`, is `Active`, `Deceased`,
  `Fmla`, `LaidOff`, `LeaveWithPay`, `LeaveWithoutPay`,
  `LongTermDisability`, `Resigned`, `Retired`, `ShortTermDisability`,
  `Terminated`, `ThirdPartyPayable` or `WorkersCompensation`. So a
  leaver is not always `Terminated`, and `Fmla`, `ShortTermDisability`,
  `LongTermDisability` or `WorkersCompensation` says why a person is
  away, as `leaveReason` does. Where a tool must show whether someone is
  employed, map the value in code to active, on leave or left, and any
  value the map lacks to other, never the value itself.
- **`eligibleForRehire`** is a string, "Yes" in the example, not a
  boolean.
- **`adjustedHireDate`** stands in for `hireDate` where that "does not
  accurately reflect benefits eligibility", and `seniorityDate` is what
  seniority is counted from: neither is the day the person started.
- **`terminationReason`, `leaveReason`, `leaveStartDate`,
  `eligibleForRehire` and `statusData.status`** are about the person:
  put each on the deny-list (`SKILL.md` §7), the last by its path, since
  a job's and a candidate's `status` share its name.

**In `positionData`**, `effectiveEndDate` is empty for active employees.
`manager` holds an `id`, an `employeeNumber` and an `employee` link,
whose `id` names the manager's own employee record, the place for a name
or an email; what `manager.id` itself is, is not stated. v1's
`effectiveStartDate` "will always return null at this time", and v2
drops it, adding `departmentEffectiveDate`, when the current department
took effect (API reference, read 2026-12-15).

**Follow a link by its `id`, never its `url`.** Both documents' example
`url` for a manager, and for an employee on the tenant list, is
`/v1/employees/<id>`, the GET the reference page hides, and for a
record's `department` is `/v1/employees/<id>/department`, an operation
in neither document. The `id` is "ID of the resource being referenced":
pass it to `/v2/employees/{employeeId}` (View Employee Information), or
a department's to `/departments/{departmentId}` (below). What a live
link holds was not checked (API reference, read 2026-12-22).

## The lists behind an ID

The reference page shows every route here, and none was called for this
skill (API reference, read 2026-12-22). Each is a GET, and `{le}` stands
for `legalentities/{legalEntityId}`:

| To name | Route | Data Access | Gives |
| --- | --- | --- | --- |
| `payGroupId` | `/v1/{le}/payGroups` | View Legal Entity Pay Groups | `payGroupName`, `payGroupFrequency` and the payroll's `payrollId`, `payrollCode`, `payrollDescription` |
| a work location | `/v1/{le}/worklocations`, or `/v2` | View Legal Entity Work Locations | `id`, `name`, `addresses`, `phones`, `locationNumber`, `storeId`, `isFmlaEligible`; v2 adds `payrollCustomValues` |
| one work location | the same and `/{workLocationId}` | View Legal Entity Work Location | the same |
| a tenant's work locations | `/v1/tenants/{tenantId}/worklocations` | View Tenant Work Locations | `id`, `name`, `addresses`, `phones` |
| a department | `/v1/{le}/departments`, or `/v2` | View Legal Entity Departments Information | the tree, below |
| one department | the same and `/{departmentId}` | View Legal Entity Departments by Department Id | one node |

- **The `WorkLocation` part already names its location**: the lists are
  for its phones, its number or a location no employee is at.
- **A list and its single record name different Data Access**, in names
  a letter or a few words apart: ask for the one the call uses.
- **A department node** holds `id`, `code`, `description`, `parentId`,
  `level` and its work location's ID and name. A level-2 node has no
  `parentId` but its payroll's `payrollId`, and level 1 is the payroll
  itself, which the list leaves out.
- **`/v1/{le}/managerprofiles` (View Legal Entity Manager Profiles)
  names no manager.** A profile is a set of limits on what its managers
  may edit on a time card, with a count of the employees assigned.
- Job titles list per legal entity or per tenant, and custom field
  values per employee, `/v1/employees/{employeeId}/customfields` (View
  Employee Custom Fields); a whole legal entity's are a POST taking a
  JSON body, which this skill's paging and retry rules do not cover
  (API reference, read 2026-12-15).

## Time card punches and hours

`GET /v2/legalEntities/{legalEntityId}/punches`, Data Access "View
Employee Time Card Punches By Legal Entity Id", and per employee
`GET /v2/employees/{employeeId}/punches`, "View Employee Time Card
Punches"; v1 has both. None was called for this skill. What the
operations say (API reference, read 2026-12-22):

- **Perform Time only.** "They will only work with Perform Time-enabled
  clients - otherwise you will receive an error", and not for "Time on
  Demand or Attendance on Demand clients": ask which one the client
  clocks in with before asking an admin for the scope.
- **`startDate` and `endDate` are both required**, at most 90 days
  apart, neither more than a year ago, the start not in the future.
  "Only dates will be considered". So a year is five calls or more, and
  an hour older than a year cannot be read here at all.
- **Hours come before payroll and before approval**: no payroll run is
  needed, they "may be delayed by 20 minutes", and the API "does not
  include whether the hours have already been Approved or not". Read a
  recent range again before treating it as final.
- **Page by `continuationToken`, within a day**: it is "valid only for
  24 hours", and after that "no data will be retrieved", which can read
  as the end of the list.

Each record holds `employeeId`, `employeeNumber`, `badgeNumber`,
`displayDate`, `punchIn`, `punchOut`, `hourAmount`, `departmentCode`,
`departmentName`, `earningCode`, `estimatedGrossPay`,
`effectOnEmpEarnings` and `laborCodes`, a list of `laborCategoryLevel`,
`laborCode` and `laborCodeName`. `employeeNumber` is an integer in v1
and a string in v2. **`estimatedGrossPay` is a pay figure**, for the
deny-list. No field says regular or overtime: `earningCode`,
"the type of earning for this timecard", most likely does, by codes the
company sets, so ask it for their meaning (inferred, not checked).

**Do not call `timeCard`.** `/v1/legalEntities/{legalEntityId}/timeCard`,
`/v1/employees/{employeeId}/timeCard` and
`/v1/employees/{employeeId}/hours` are in the v1 document, but the
reference page hides all three (observed 2026-12-22, its hide list).
News gives the punches routes as added "to replace our current endpoint
of GET Timecard Hours" (News, 8/1/23, read 2026-12-22). A `timeCard`
record's fields differ, `hoursAmount` for `hourAmount` and rounded
punches beside actual ones, so code written to one does not read the
other.

Other GETs carry hours too, each a different thing. None of these
documents the punches route's one-year limit, and how far back each
reaches was not checked (API reference, read 2026-12-22):

- `/v1/employees/{employeeId}/employeePunches` and `/employeeHours`,
  single punches and hour entries, for one employee and at most 31 days
  a call.
- Pay stubs, `/v1/legalentities/{legalEntityId}/paystubs` (View Paystub
  Information by Legal Entity Id), the hours paid, but only with
  `include=Earnings`, which needs a Data Access of its own, View Paystub
  Earning Information: without it no hours come back, which is not "no
  hours paid". One of `checkDate`, `processDate` or `plannerId` is
  required. The hours are `earnings.totalEarningsHours`, and each
  earning's `earningHours`, beside `totalEarningsAmount`,
  `earningAmount` and `earningRate`, pay figures for the deny-list
  (API reference, read 2026-12-23).
- `/v2/legalentities/{legalEntityId}/payrollhours` (View Legal Entity
  Imported Payroll Hours), what an integration imported into payroll,
  "not Time system".

**Three of these answer a bare JSON array**: `employeePunches`,
`employeeHours` and `payrollhours`, as does the per-employee
`/schedules` below. Their 200 schema holds no `records`,
`hasMoreResults` or `continuationToken`, though the first two take the
token as a parameter. So read the array itself, never through
`SKILL.md` §4's `records()`, and list its keys by `.[]` in place of
`.records[]`. Whether a long answer is cut off, with nothing to say so,
was not checked (API reference, read 2026-12-23).

**Three more kinds of record do carry the limit**, neither date over a
year ago and at most 90 days a call, so keep their history from now on
too: `/schedules` and `/timeoffrequests`, each under
`/v1/employees/{employeeId}` and under the legal entity, and
`/v1/legalentities/{legalEntityId}/unassignedpunches` (API reference,
read 2026-12-22).

## Events for a date the API holds only as current state

A new hire's dates can be recorded from Paycor's event subscriptions,
which this skill does not cover (`SKILL.md` §4): under View New Hire
Details, `Employee.Onboarding.Created`, `Modified`, `Deleted`, `Hired`
and `HiredV2` name the new hire by its ID, with no time in their example
payloads, so the receiver records when each arrives. No event names an
ATS candidate, and events subscribed after the client's activation need
it activated again (Guides, read 2026-12-11).

## An error body

`PaycorError`, on a 400, 404 or 500 (API reference, read 2026-12-04):

| Property | Holds |
| --- | --- |
| `correlationId` | a GUID "generated by Paycor systems" to "identify specific transactions and logs when troubleshooting" |
| `title` | "friendly overall information", as `Validation Error` |
| `detail` | "more information to describe what the error is" |
| `source` | a map from field to message, "when applicable" |

A 429 has its own shape, `PaycorRateLimitError`: `message` alone, as
"Rate limit is exceeded. Try again in 60 seconds."

The gateway's 401 is neither: `statusCode` and `message`
(observed 2026-12-04, two calls with no credentials).

The token endpoint's 400 is OAuth's: `error` and `error_description`,
the second null in the one answer seen
(observed 2026-12-04, three calls with no credentials).

## From symptom to cause

| Symptom | Cause | Do |
| --- | --- | --- |
| 401, body `Access denied due to missing subscription key...` | no `Ocp-Apim-Subscription-Key` header and no `subscription-key` query | send the key; the token is not at fault |
| 401, body `Access denied due to invalid subscription key...` | a key the gateway does not know | check the key, and that it is this environment's |
| 401, no body | the access token is missing, expired or malformed | refresh once, retry once |
| 403, `Restricted Access - the Scope that generated this Access Token does not have access to this particular API` | the Data Access is off, or was turned on in a scope not yet activated | activate the new scope name (`SKILL.md` §3) |
| 403, `Restricted Access - this Access Token does not have access to Legal Entity ID` or `Tenant ID` | the token belongs to another legal entity, or that one was never activated | use that legal entity's token, or activate it |
| 400 from the token endpoint, `invalid_grant` | "Refresh token provided is invalid" | a new activation; no retry helps |
| 400 from the token endpoint, `invalid_client` | "OAuth Client ID and/or OAuth Client Secret provided are invalid" | check the secret's expiry, then the pair |
| 400 from a filtered list | malformed request, or a filter that matched nothing (a client, by 2026-12-04) | read `detail`; try the list unfiltered |
| 404 | the route, or an ID that "does not exist or is not in a valid state" | check which ID the route takes (`SKILL.md` §2) |
| 429 | the application's shared budget is spent | wait the seconds the message names |
| 500 or 502 on a large list (a client, 2026-12-01) | a timeout upstream | retry the GET with backoff; narrow by filter |
| 500 on a POST or PUT | unknown: the write may have happened | never retry automatically |
| A list of exactly 100 records, or 200 from the legal entity employee list | the first page only | follow `hasMoreResults` (`SKILL.md` §4) |
| A new endpoint answers 403 right after its Data Access was ticked | the scope was saved, not activated | as the first 403 row |

## The IDs

From the Guides' FAQ and the API reference's introduction
(read 2026-12-04):

- **`legalEntityId`**: "positive 32-bit integer, frequently 5-7 digits
  in length. Immutable." Paycor's UI and older text call it the Client
  ID: "ClientId = LegalEntityId".
- **`tenantId`**: "unsigned 32 bit integer, frequently 6-7 digits in
  length. Immutable." It is the company above its legal entities:
  "TenantId = CompanyId".
- **`employeeId`**: "a GUID (globally unique identifier) generated by
  Paycor's system", and "not the same as Employee Number (ie 123, as
  shown in the Employee Profile UI)". It "is not visible in Paycor's
  UI, you must retrieve it from the Public API".
  **A system Paycor feeds may hold it as a number.** On one company's
  444 employees only the GUID's first two groups varied, 12 hexadecimal
  digits, and its Litmos LMS held each one in `ExternalEmployeeId` as
  the decimal `int(id[9:13] + id[0:8], 16)`: on 237 of the 238 active
  users holding one, and 69 of the 74 inactive (observed 2026-12-15, a
  client; no Paycor page read says so). Before calling two systems
  keyless, test the IDs already held in derived forms, the first two
  groups joined in either order, each as decimal: a numeric ID whose
  values range up to a power of two, 2^48 and 15 digits here, is the
  tell. **Leave the last group out**: on that company it was the same
  for every employee. Nothing read says the first two groups are
  unique across a tenant's legal entities: **before joining on a
  derived number, check it is unique across every legal entity read**.
- **Other IDs**: "usually other IDs are GUIDs", "Generally these are
  also immutable", and "each ID should be used only with its specific
  API".

Sandbox and production share no ID: each environment "will use
different tokens and ID's".
