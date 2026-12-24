---
name: public-api
description: "Calling Paycor's Public API, the REST API behind Paycor's Developer Portal (apis.paycor.com, sandbox apis-sandbox.paycor.com): signing in with no client-credentials grant, by an admin's one-time activation that yields a refresh token per legal entity; refreshing the 30-minute access token by POST /sts/v1/common/token; the two headers every call carries, Authorization: Bearer and Ocp-Apim-Subscription-Key; scopes, Data Access and why a changed scope answers nothing until an admin activates its new name; paging by records, hasMoreResults, continuationToken and additionalResultsUrl, 100 or 200 records a page; the rate limit, 1,000 calls a minute per application, and its 429; which calls are safe to retry; the client secret's yearly expiry; and keeping employees' and candidates' personal data out of output. Errors: Access denied due to missing subscription key, invalid_grant, invalid_client, Restricted Access papi-sec, Rate limit is exceeded, a 400 from a filtered list, a 500 or 502 from a large list."
when_to_use: "Use when writing, reviewing or debugging code or a script that calls Paycor's Public API: a refresh that answers 400, a 401 or 403 after a Data Access change, a list that stops at 100 or 200 records, a 429, an employee or candidate pull that times out, or how a backend with no user signs in. Not for Paycor's event subscriptions, its Reporting or Data Import application types, a write (POST, PUT, PATCH), or one company's legal entity IDs, scope names and secret names, which stay in its own repo."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Paycor Public API: sign-in, paging and limits

Paycor's Public API is the REST API its Developer Portal documents: HR,
payroll, time and recruiting data, read per legal entity through an
Azure API Management gateway. Its traps are in the sign-in, which has no
grant a backend can run alone, and in what a caller takes for granted:
that a saved scope is live, that a list is whole, that a filter matching
nothing answers an empty list. This skill covers the read path, from
activation to the last page.

**Use the repo's own wrapper and runbook first.** A repo that calls this
API usually has a wrapper that holds the token and the paging, and a
runbook for activating its application: find them (search the repo for
`sts/v1/common/token` or `Ocp-Apim-Subscription-Key`) and call through
them. This skill is the mechanics behind one, for reviewing it, fixing
it or writing the first.

**Dated, and drilled on 2026-12-04** from Paycor's Developer Portal, its
Guides, FAQ, News and API reference with the two OpenAPI documents that
page embeds, and from what a client's read-only wrapper met against a
live tenant. A line marked *a client* was seen by that repo's session on
the date given and relayed to this skill, never re-run for it, so it is
observed, not measured. Nothing here was run with credentials. Past
`references/`, Paycor's pages: Guides at
`https://developers.paycor.com/guides`, the API reference at `/explore`
(`?version=2` for v2) and News at `/news`. Each is one app built by
script, which `curl` and `WebFetch` read as an empty shell
(observed 2026-12-04, curl):
open them in a browser, or read their text out of the app's scripts as
`references/reading-the-portal.md` says. A live page that contradicts a
line here wins: say so, act on the page, and route the fix by
`capture-learning`, bar a dated measured line that names the page it
overrules and the call that measured it, which a page changed since its
date sends back to re-measure. An observed claim is cited or marked
pending a doc check, and stands, marked observed, only where no page
covers it.

**Not here.** Any write: Paycor documents POST, PUT, PATCH and DELETE
operations, and nobody behind this skill has run one. Event
subscriptions and their validation, the Reporting and Data Import
application types, and the punch data streams, which are events: the
GETs that read punches are §4's. For a sync, per the
Guides' Event Triggers, a leaver arrives as `Employee.Modified`, fired
by listed fields, `EmploymentDateData.TerminationDate` and
`StatusData.Status` among them; `Employee.Transferred` names a source
and a destination employee ID; `Employee.Deleted` fires on a delete.
Activation's counterpart, `Employee.Deactivation`, reads as the
application's connection: "disconnected from the application. Stop processing
data for this employee and treat any prior access as revoked" (Guides,
read 2026-12-15). Paycor's LMS: none of the 259
operations in the v1 and v2 documents reaches it, the `certifications`
routes being HR records (API reference, read 2026-12-15), so a sync
with it goes through the LMS's own API: Litmos's, as of Paycor's 2017
announcement (reported: Paycor's press release, 2017-10-04).
Paycor's sandbox, which nobody behind this skill has used. One company's
legal entity IDs, scope names, secret names and wrapper, which belong in
that repo's guidance; it points here for the mechanics.

Detail lives in `references/`: `activation.md` (both activation flows,
the authorize URL, the code exchange, re-activating after a scope
change, rotating the client secret), `responses.md` (the paged, error,
employee and punch shapes, the lists behind an ID, a table from symptom
to cause, the ID formats) and `reading-the-portal.md` (reading Paycor's
pages and OpenAPI documents without a browser).

## 1. Sign in: no grant a backend runs alone

**There is no `client_credentials` grant.** Paycor: "The Public API does
not provide an API where a backend could directly retrieve an access
token" (Guides § FAQ, read 2026-12-04). A person holding the Company,
HR or Payroll admin role in Paycor activates the application once, in a
browser, and the activation ends in an access token and a refresh
token. The backend then refreshes "with no UI involvement for any
length of time, as long as you always store the new Refresh Token and
refresh every year" (same FAQ). `references/activation.md` has both
flows, for the person who runs one.

**Key every token by the legal entity it was activated for.** "You will
get a unique Access Token for each individual Client/Legal Entity ID"
(Guides § API Overview, read 2026-12-04),
and the guides say to store the refresh token "associated with the
legal entity that was activated". A call for a legal entity the token
does not cover answers 403 (§6). Activation lets an admin pick several
legal entities of one company at once; what one such activation
returns, one token for all or one each, was not checked, so never
assume a token reaches a second legal entity.

**Refresh by a form POST to the token endpoint**, on the API's own
host, the body's fields shown in the guide's image
(Guides § Acquire New Access Token, read 2026-12-04):

```python
import logging

import requests

# urllib3 logs the token URL, key and all, below ERROR (below)
logging.getLogger("urllib3").setLevel(logging.ERROR)


def refresh(http, base, subscription_key, client_id, client_secret, held):
    try:
        response = http.post(
            f"{base}/sts/v1/common/token",
            params={"subscription-key": subscription_key},
            data={
                "grant_type": "refresh_token",
                "refresh_token": held,
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=60,
        )
    except requests.RequestException as error:
        # its message carries the URL and key: name the type alone, and
        # drop the chain a traceback would print
        raise RuntimeError(
            f"refresh failed before any answer: {type(error).__name__}"
        ) from None
    if response.status_code != 200:
        # never raise_for_status(): its message carries the URL and key.
        # The body's "error", invalid_grant or invalid_client, holds no
        # secret and decides who fixes it (below)
        try:
            body = response.json()
        except ValueError:
            body = None
        code = body.get("error") if isinstance(body, dict) else None
        raise RuntimeError(
            f"refresh answered HTTP {response.status_code}, error={code}"
        )
    # access_token, expires_in, token_type, refresh_token
    return response.json()
```

"Parameters sent in the request body are Form-URL Encoded"; of the code
exchange the guides add "(cannot use JSON or querystring)".

**The token URL is a secret.** The guide puts the subscription key in
its query, "as a Param or part of the URL", so log neither the URL nor
an error built from it. `requests` writes the whole query string into
two messages: `raise_for_status()`'s ends `for url:` and the URL, and a
connection that fails before any status comes back, an unresolved name
or a refused connection, reads `Max retries exceeded with url:` and the
path with its query
(observed 2026-12-04, requests 2.34.2).
So skip `raise_for_status()`, and catch `requests.RequestException`
around the POST to raise a message naming the exception's type alone,
`from None`, which keeps the original out of the traceback, as the
sample does.
**Keep `urllib3`'s logger at ERROR**, as the sample's first line does,
whatever session the call runs on: its
`connectionpool` logger writes each request line whole at DEBUG,
`"POST /sts/v1/common/token?subscription-key=<key> HTTP/1.1" 400`, and
at WARNING, the default, each retry a mounted `Retry` makes, `Retrying
(...) after connection broken by ...: /sts/v1/common/token?subscription-key=<key>`
(both observed 2026-12-04, requests 2.34.2, urllib3 2.8.0).
Whether the endpoint checks the key at all was not established. Sent no
key, a made-up key in the header and one in the query, with no
credentials, it answered the same 400 each time,
`{"error":"invalid_client","error_description":null}`
(observed 2026-12-04, three calls):
send the key where the guide says.

**Read `expires_in`; never hard-code 30 minutes.** "The access token is
valid for 30 minutes"
(Guides § Application Activation, read 2026-12-04),
yet the guides' own sample responses show `"expires_in":600` for the
code exchange and `1800` for a refresh. Refresh a few minutes before
the value read runs out, and on a 401 with no body (§6) refresh once
and retry the call once.

**Store the refresh token when it changes, and only then.** Paycor says
to store it every time: the response carries "The latest refresh token"
(Guides § API Overview, read 2026-12-04).
One client's seven refreshes over 35 minutes each returned the value
already held, compared by a script that printed only yes or no
(observed 2026-12-04, a client).
Whether Paycor ever returns a new one, near a year's end or after a
re-activation, is unknown. So on every refresh compare the
`refresh_token` returned with the one held, printing neither, and write
the store only when they differ: that never loses a rotated token, and
spares a secret-store write on every refresh.

**Two yearly deadlines end the sign-in with no warning in the API.**

- **Refresh at least once a year** (the FAQ above). Any scheduled pull
  meets it; a repo that calls Paycor only on demand needs a job that
  does.
- **"The Client Secret expires every 365 days"**, with an email to the
  Developer Portal's admins "30/10/1 day prior", and "Once the secret
  expires, you will no longer be able to generate a new access token"
  (Guides § Managing Applications, read 2026-12-04).
  Record the expiry date where the repo's owner will see it.
  `references/activation.md` has the rotation.

**A 400 from the token endpoint names its cause in `error`**:
`invalid_grant`, "Refresh token provided is invalid", and
`invalid_client`, "OAuth Client ID and/or OAuth Client Secret provided
are invalid" (Guides § FAQ, read 2026-12-04). On `invalid_client` check
the secret's expiry first. A new refresh token comes only from a new
activation, so `invalid_grant` goes to the person who can run one, not
into a retry.

**Where the refresh token sits in Azure Key Vault**, the role that reads
it, and the one that writes it back when it changes, are `access`'s
ground, under its roles for Key Vault, in a repo that links it.

## 2. Build the request

**Two hosts, with nothing shared**: production `https://apis.paycor.com`
and sandbox `https://apis-sandbox.paycor.com`. "Each environment has
separate sign-in credentials and will use different tokens and ID's"
(Guides § Environments Overview, read 2026-12-04).

**Send two headers on every call.** "Both the Subscription Key and a
valid Access Token are required to be passed in any request to Paycor
APIs" (Guides § API Overview, read 2026-12-04):

```text
Authorization: Bearer <access_token>
Ocp-Apim-Subscription-Key: <the application's subscription key>
```

The key may ride the query instead, as `?subscription-key=`
(Guides § Managing Applications, read 2026-12-04).
On a data call prefer the header, which keeps the key out of every URL
a log or an error records.

**A route is `{version}/{resource}/{uniqueIdentifier}/{sub resource}`**,
as in `v2/employees/{employeeId}` and
`v1/legalentities/{legalEntityId}/employees`. Most operations are `v1`;
some have a `v2`, a separate document in the API reference.

**Know which ID a route takes**, since "various IDs are not
interchangeable" (Guides § FAQ, read 2026-12-04):

| ID | Is | Trap |
| --- | --- | --- |
| `legalEntityId` | a positive 32-bit integer | "ClientId = LegalEntityId" in the API reference |
| `tenantId` | an unsigned 32-bit integer | "TenantId = CompanyId"; not the legal entity |
| `employeeId` | a GUID | not the employee number, and "not visible in Paycor's UI, you must retrieve it from the Public API" |
| most others | GUIDs | each "should be used only with its specific API" |

**Check an ID's shape before it goes into a path**: digits only for the
two integers, a GUID's pattern for the rest, so a value carrying `../`
or `?` cannot reshape the request.

**JSON is the default**, camel case; `Accept: application/xml` returns
XML (Guides § API Overview, read 2026-12-04).

**`include` asks for more data, and more Data Access.** A list returns
a small core, and `include` adds parts by name. The legal entity
employee list, v1 and v2, takes `All`, `EmploymentDates`, `Status`,
`Position` and `WorkLocation`; `All` asks for the other four's Data
Access, each "View Legal Entity Employees" and the part's name, spaced:
"… Employment Dates", "… Work Location" (API reference, read 2026-12-15).
What a scope lacking one of them gets back was not checked: name the
parts the scope holds rather than `All`.

**FLSA class, full or part time, employment type and termination date
are fields of two parts**, not routes of their own (API reference, read
2026-12-22). `Status` fills `statusData`: `flsa`, `isFullTime`, `type`,
`status`, `eligibleForRehire`, `leaveReason`, `leaveStartDate`.
`EmploymentDates` fills `employmentDateData`: `hireDate`, `reHireDate`,
`adjustedHireDate`, `seniorityDate`, `terminationDate`,
`terminationReason`. `Position` fills `positionData`, the job title, the
`payGroupId` and the manager; `WorkLocation` fills `workLocation`, its
name and address. Every record links its `department`, with no part.
`references/responses.md` has each part's values and traps, and the
routes that name a pay group, a work location or a department, or read
custom fields.

## 3. A saved scope is not a live one

**Every operation names the Data Access it needs**, in its description
in the API reference, as "Data Access: View Legal Entity Employees".
The application's Data Access tab turns each on or off, and "Clicking
Save generates a new version and scope"
(Guides § Managing Applications, read 2026-12-04).

**The new scope answers nothing until an admin activates it by name.**
"You need to repeat the Activation flow steps, using the new Scope Name.
This means the user must go through the UI & confirm the additional
access. Any existing access & refresh tokens will keep working, but they
won't have the newly updated security" (Guides § FAQ, read 2026-12-04).
One client's call under a scope saved but not yet activated was refused
(observed 2026-12-01, a client),
and the same call answered 200 once an admin had activated the new scope
(observed 2026-12-10, a client).

So when a call answers 403 after a Data Access change, refreshing again
changes nothing. Hand the user the activation step, from the repo's
runbook where it has one, with the new scope name from the
application's General tab. In production only a person with the
Company, HR or Payroll admin role in Paycor can run it; the developer
cannot. Store the token it returns under that legal entity: the old one
keeps working, without the new access.

## 4. Page a list

**A list answers at most 100 records a page, bar one that answers 200.**
The Guides give 100 for every list, but the legal entity employee list's
200 response, in v1 and v2, says "Returns 200 records per page to allow
for ease of use for larger clients" (API reference, read 2026-12-10),
and one client's came back as over 400 records in 3 pages
(observed 2026-12-10, a client).
No other GET names a size, the tenant employee list included, so read
an operation's responses before taking 100. Each page carries three
properties beside its records (Guides § API Overview, read 2026-12-04):

```json
{
  "hasMoreResults": true,
  "continuationToken": "00000004-0000-0000-6400-000000000000",
  "additionalResultsUrl": "/v1/employees/<id>/deductions?include=All&continuationToken=00000004-0000-0000-6400-000000000000",
  "records": []
}
```

Send `continuationToken` back as a query parameter, with the same
filters and `include`, until `hasMoreResults` is false;
`additionalResultsUrl` is that next request already built. These lists
document no page-size parameter.

```python
def records(get, path, params):
    token = None
    while True:
        query = dict(params)
        if token:
            query["continuationToken"] = token
        page = get(path, query)  # raises on a non-200 (§6)
        yield from page["records"]
        if not page.get("hasMoreResults"):
            return
        following = page.get("continuationToken")
        if not following or following == token:
            raise RuntimeError("paging did not advance")
        token = following
```

**A read that stops at the first page looks whole.** A full first page
with `hasMoreResults` true is a short count with no error, and 94 of the 236
operations in the v1 document page: 93 take `continuationToken`, and
one, a file-import reporting route outside this skill, spells it
`ContinuationToken` (API reference, read 2026-12-04).
So check `hasMoreResults` on every list, a short one included, bar an
operation whose 200 schema is an array (`responses.md` § "A paged list").

**A whole list can still hold only today's state.** The onboarding list
answers "the employees in the onboarding state", with no filter but the
continuation token, so one who finishes onboarding drops out of it,
`invitedDate` and all. An ATS candidate, a v1 route only, holds its
current and starting `stage` and `status`, with no offer date or stage
history, and the reference spells out stage codes only on its write
schema: 0, Passive Candidate, and 1, Job Seeker
(API reference, read 2026-12-10).
So read an operation's response schema before asking an admin for a
scope to get a date (`references/reading-the-portal.md`). A date held
only as current state is kept from now on, by reading the list on a
schedule and recording each change, and for a new hire by Paycor's
event subscriptions too, which this skill does not cover
(`references/responses.md` names them). Nothing from before either
route started returns.

**The punches route reads back one year**, so keep its hours from now on
too. `/v2/legalEntities/{legalEntityId}/punches` (View Employee Time
Card Punches By Legal Entity Id) answers only a client on Perform Time,
at most 90 days a call, neither date over a year ago. The
`employeePunches`, `employeeHours` and pay stub GETs document no such
limit, their reach unchecked (API reference, read 2026-12-22). **Never
call `timeCard`**, which the page hides. `responses.md` has each.

**A filter that matches nothing can answer 400, not an empty list.** A
job list filtered on a status no job held answered 400
(observed by 2026-12-04, a client).
So a 400 on a filtered list is not proof of a malformed request: read
the error's `detail` (§6), and treat "nothing matched" as a possible
cause before changing the call. The job list's `status` takes `ACTIVE`,
`ACTIVATING`, `APPROVING`, `CLOSED`, `DENIED`, `DRAFT`, `FILLED` or
`REVIEWING` (API reference, read 2026-12-04).

## 5. Rate limit and retries

**Plan for 1,000 calls a minute per application, and stay well under
it.** Paycor states the limit three times and one is stale:

- "The API rate limit is 1000 calls per minute per Application"
  (Guides § API Overview, read 2026-12-04).
- "The default rate limit is up to 1000 API calls per minute (total
  across all our Public APIs)" (API reference, read 2026-12-04).
- "we have a rate limit (currently 200 calls/minute)"
  (Guides § FAQ, read 2026-12-04).

News dates the change: on 10/24/23 Paycor "Increased the API rate limit
for all applications from 200 calls per minute to 1000 calls per
minute" (News, read 2026-12-04), so the FAQ's line predates it. The
count is shared: "Each customer (implemented via APIM subscription key)
has a limited number of calls. The number of calls is counted across
all APIs, not per individual API", so every job using the application
draws on one budget, and "up to" promises no floor. Pace a bulk pull
below the figure, and let a 429 be the real limit.

**A 429 says how long to wait.** Its documented body is
`{"message": "Rate limit is exceeded. Try again in 60 seconds."}`
(API reference, read 2026-12-04).
Wait the seconds it names, or a `Retry-After` header if one comes,
which was not seen, before the next call; do not retry at once.

**Prefer a list to a loop.** Paycor's APIs "generally do not support
wildcard characters", and it asks callers to "use bulk endpoints where
available and spread your calls over a wider timespan": one paged list
costs a call per page, where a call per ID costs one each.

**Retry a GET, never a write.** "When you make a POST or PUT call and
receive a 500, please do not retry the call automatically - this may
result in double-posting. GETs can be safely retried"
(API reference, read 2026-12-04).

**A large list can time out.** One client's full employee list answered
500 or 502
(observed 2026-12-01, a client),
and the same list came back 200 in three pages three days later
(observed 2026-12-04, a client).
Retry a GET a few times with backoff and jitter; if it keeps failing,
narrow it with the list's own filters, as the employee list's
`statusFilter` or `departmentCode`, since no parameter lowers the page
size.

## 6. Read the response

**Two different 401s.** With a JSON body naming the subscription key, it
is the gateway's, before Paycor sees the call: `"Access denied due to
missing subscription key..."` with no key and `"Access denied due to
invalid subscription key..."` with a wrong one
(observed 2026-12-04, two calls with no credentials).
"401 with no response" is the access token: "ensure you included a valid
& current Access Token in the Authorization header"
(API reference, read 2026-12-04).
Refresh on the second, never on the first.

**A 403 opens "Restricted Access" and ends "Component Code papi-sec"**,
in one of three texts (Guides § FAQ, read 2026-12-04): the scope "does
not have access to this particular API" (§3), or the token "does not
have access to Legal Entity ID" or "Tenant ID" given (§1). None is
fixed by a retry or a refresh.

**A 404 is the route or the ID**: "one of your IDs most likely does not
exist or is not in a valid state".

**Other errors are a `PaycorError`**: `correlationId`, `title`, `detail`
and `source`, a map from field to message. Report the `correlationId`,
which lets Paycor find the call in its logs and names nobody.
`references/responses.md` has the shapes and a table from symptom to
cause.

## 7. Personal data

**Every response here is about a person.** Employee and candidate
records carry names, contact details, birth dates and pay, and the
documents hold a `socialSecurityNumber` property and an
`includeUnmaskedAccountNumber` parameter for a bank account
(API reference, read 2026-12-04). So:

- **Ask for the least Data Access** the work needs (§3), and the fewest
  `include` parts.
- **Print by allow-list.** A tool's default output shows IDs, dates,
  stages, job and candidate statuses and counts, and a field prints only
  because the allow-list names it. Check a deny-list of personal keys
  first, so a name, email, phone, address, birth date, tax ID, pay
  figure, leave date, reason for leave or termination, or an employee's
  `statusData.status`, which can be `ShortTermDisability`, stays out
  even where a later edit allow-lists it by mistake. Name the field, not
  its part: hiding `employmentDateData` hides the termination date.
- **Never paste a raw response**, a sample call's included, into a
  transcript, a commit, an issue or a log: show its keys
  (`responses.md`), `len(records)` or the record IDs.
- **Log the code and status of an error from the store you write to**,
  never its text, which may quote the refused row (unverified,
  2026-12-23): searching it for people's names misses a cut or escaped one.

## 8. Constraints

- **Reads only.** This skill covers no write; Paycor says not to retry
  one, and nobody behind it has run one. Try a write in the sandbox
  first, on the user's word.
- **Never put a credential on a command line**, where another local
  process can read it. In a shell, pass the bearer and the subscription
  key in a curl config on stdin, `--config -`, never `-H`; in code,
  read them from the secret store at run time.
- **Never log the token URL**, nor an error built from it, a
  connection failure's included (§1).
- **Never treat a saved scope as live** (§3), nor a first page as the
  list (§4).
- **Never retry a 403**, nor refresh on one.
- **Store a refresh token the moment it differs** from the one held
  (§1), under its legal entity.
- **Never print a record whole** (§7).
