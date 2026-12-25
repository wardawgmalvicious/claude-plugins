---
name: org-data
description: "Audits the Microsoft Entra user attributes that Org Explorer, the profile card, dynamic membership groups and Microsoft 365 Copilot read: manager, department, job title, company name, office location, employee ID and employee type. A bundled script reads every user through Microsoft Graph, managers expanded, and counts among enabled, licensed members how complete each attribute is, each value held, a department or company spelled several ways, licensed accounts with no title or department, enabled accounts with no licence, managers disabled or unlicensed, and reporting cycles. Writes a fix list to fill as a CSV and renames values on it, plans the filled rows and sends them (PATCH /users/{id}, PUT /users/{id}/manager/$ref) only on the user's yes; draws the reporting tree with mmdc; says which source should own each value, Entra, the Organizational Data Service or an HR system, and the admin center's path for a step done by hand. Keeps people's names out of the conversation and its files out of git."
when_to_use: "Use when asked to audit, check or fix Entra or Microsoft 365 user profile data: why Org Explorer or the org chart misses people, who has no manager, department or job title, whether a dynamic group rule on user.department will catch everyone, to set or rename departments or managers in bulk from a sheet, to draw the reporting tree, or before building groups or Copilot on directory data. Not for group design or membership rules, tenant settings, licences, Azure RBAC (access) or Fabric workspace roles."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Entra org data: audit user profiles and reporting lines

Org Explorer, the profile card, dynamic membership groups and Microsoft
365 Copilot all read a handful of attributes on the Entra user: who the
manager is, and the department, job title, company, office, employee ID
and employee type. Where those are half filled, each consumer is quietly
half right: a chart draws only the links that exist, and a group rule
matches only the people whose value is set. This skill measures how
filled they are, finds what is inconsistent, and fixes what the user
approves, from one sheet.

**Dated, and drilled from Microsoft Learn on 2026-12-06.** The bundled
script's calls are built from those pages; `fetch` and `report` have
run in one tenant (observed 2026-12-06), as have `fetch --sign-ins`,
`createdDateTime` and the shares by domain (observed 2026-12-22, Graph v1.0, one tenant),
and `apply --write`'s
`PATCH`, twice, each value read back by the `fetch` straight after
(observed 2026-12-08, Graph v1.0); its manager `PUT` and `tree` only
against a local stand-in for Graph; and
`rename` and `values.csv` only on made-up users. A line marked
*reported* was
seen by a client repo's session in a small tenant on 2026-12-05 and
relayed here, never re-run.

Detail lives in `references/`: `graph.md` (each Graph call with its
permissions, limits and errors, and the one-off reads) and
`profile-sources.md` (where each consumer reads its values, which source
wins, and the routes for an HR system to own them). Each cites the Learn
page behind its claims. Past them, Learn, by `microsoft-learn-mcp`
(`microsoft_docs_search`, then `microsoft_docs_fetch`), or with no
server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented,
read 2026-11-07). A live page that contradicts a line here wins: say so,
act on the page, and route the fix by `capture-learning`, bar a dated
measured line that names the page it overrules and the call that
measured it, which a page changed since its date sends back to
re-measure. An observed claim is cited or marked pending a doc check,
and stands, marked observed, only where no page covers it.

**Not here.** Group design and membership rules. Tenant settings.
Assigning licences, and creating, disabling or deleting users. Guests'
profiles, beyond counting them. Extension and custom security
attributes. The sign-in logs, beyond each user's last successful
sign-in (step 2). The Organizational Data Service upload and the setup
of HR provisioning, which step 4 only points to.

## 1. Pin the tenant and check who is signed in

**Pin the tenant before any `az` call**: set `AZURE_CONFIG_DIR` to the
directory kept for that tenant, since unset it is the shared `~/.azure`
and the audit would describe whatever tenant that last held. A pin is a
directory, not a login, so check it. Where a user-scope `CLAUDE.md`
names a directory per tenant, take that one.

```bash
az account show --query "{tenant: tenantId, user: user.name}" -o json
```

**Say the tenant and the user back before reading**: every number that
follows is that tenant's.

**The read takes a member's sign-in with permission to list users.**
Learn lists List users' permissions least first: `User.ReadBasic.All`,
then `User.Read.All`, and "Guests can't call this API"
([List users](https://learn.microsoft.com/graph/api/user-list),
read 2026-12-06). Which of the audited properties the basic one returns
was not checked, so a read where nobody has a department is a
permission to check before it is a finding. The Azure CLI's own token
carried `User.Read.All` and `User.ReadWrite.All`, for a member holding
three directory roles, and read every user with `$expand=manager`
(observed 2026-12-06, az 2.90.0, one tenant). A token's scopes are its
`scp` claim
([delegated access](https://learn.microsoft.com/entra/identity-platform/delegated-access-primer),
read 2026-12-06): read them before the first call, never printing the
token (observed 2026-12-06, jq 1.8.2, on made-up tokens):

```bash
az account get-access-token --resource-type ms-graph --query accessToken -o tsv | tr -d '\r' | jq -R -r 'split(".")[1] | gsub("-";"+") | gsub("_";"/") | @base64d | fromjson | .scp'
```

**A CI identity's token goes in `GRAPH_TOKEN`**, which the script reads
before asking `az`: an app with the `User.Read.All` application
permission to read, and step 5's to write. An app's permissions are in
the token's `roles` claim, as `scp` is "Only included for user tokens"
([access token claims](https://learn.microsoft.com/entra/identity-platform/access-token-claims-reference),
read 2026-12-22): decode `GRAPH_TOKEN` in place of `az`'s and read
`.roles`.

## 2. Read every user

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/org-data.py" fetch "<folder>"
```

**`<folder>` is the session's scratchpad or a temp folder, outside any
repo.** Everything a run reads and writes lives in it, and it holds
employees' personal data. `fetch`, `report` and `rename` refuse a
folder inside a git working tree unless git ignores it, exit 2: ignore
the folder whole, never its files one by one, since a release may add a
file it writes. Use one folder per tenant.

It asks `GET /users` with `$select` for what the audit reads,
`$expand=manager` and `$top=999`, then follows `@odata.nextLink` until
none comes back, and writes `users.json`, keeping only the manager's id.
It prints the count of users and pages, never a row.

**`--sign-ins` adds each user's last successful sign-in**, by a read
of `id` and `signInActivity` sent before the rest. Offer it where the
findings go to someone who will act on them, since nothing else read
shows an account in use. It needs a Microsoft Entra ID P1 or P2 licence
and `AuditLog.Read.All`
([List users](https://learn.microsoft.com/graph/api/user-list), read
2026-12-22), with `Directory.Read.All` beside it (`references/graph.md`
§ "The sign-ins read"). Look for both permissions in the token first
(step 1), which does not show the licence; with only
`Directory.Read.All` missing, still try. A user may also need the
Reports Reader role, Learn's least for the activity logs, though List
users names none. Refused, it writes nothing: run `fetch` without the
flag, which reads the rest unless the token cannot list users at all.

- **A page is never the whole list.** `$top=999` with `$expand=manager`
  still paged at 100, its last page empty: 200 users came back in pages
  of 100, 100 and 0 (observed 2026-12-06, Graph v1.0). Learn: "you must continue to call
  Microsoft Graph with the `@odata.nextLink` property returned in each
  response until the `@odata.nextLink` property is no longer returned"
  ([paging](https://learn.microsoft.com/graph/paging), read 2026-12-06).
- **The tree is built from each user's own manager**, since nothing
  returns it whole: `/manager` and `/directReports` reach one level, and
  `$expand` on a directory relationship returns at most 20 objects, one
  level deep (`references/graph.md`).
- **Not `az rest`, for this call.** From PowerShell, `az.cmd` cuts a URL
  at its first `&`, so the request goes out with only its first query
  parameter (observed 2026-12-06, az 2.90.0, against a local port, not
  Graph): with `$expand` dropped, an answer would hold no manager at
  all. The script sends the request itself, with `az`'s token.
  `references/graph.md` has the form a one-off `az rest` read takes.
- **A `429` is waited out** by its `Retry-After`, five tries; any other
  refusal exits 1 with Graph's code and writes nothing.
- **Exit 3 is no token**: `az` is missing, signed out, or silent for two
  minutes, which a lapsed sign-in looks like. The fix is the user's
  `az login`.

## 3. Count the gaps

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/org-data.py" report "<folder>"
```

**It audits enabled, licensed members**, the people a chart and a
licence-bound feature are for, and says how many users it left out as
guests or disabled. `--include-guests` adds guests.

It prints counts, and no name but a domain's: each attribute's share,
again for each user principal name domain where the audited span several; how many spellings
each value spelled several ways has; how many values each attribute
people share holds, and how many pairs of them are near; and the
findings below. The spellings go to `spellings.csv`, every value to
`values.csv`, the people behind each finding, with each account's dates,
to `findings.csv`, bar the table's last two lines, counts whose people
`fix-list.csv` lists as rows with no manager, and the sheet to fill to
`fix-list.csv`.

| Line | Means | Usual answer |
| --- | --- | --- |
| an attribute's share | how many of the audited hold it | fill it, or decide it is unused |
| `set on nobody` | an attribute the tenant does not use | leave it, unless a rule or a feature needs it |
| `spelled several ways` | one value in more than one spelling | pick one, and rename the rest (step 5) |
| `values held` | how many values each attribute holds, and how many pairs may be one | the user reads `values.csv`; rename what is one value (step 5) |
| `licensed-no-title-no-department` | a licence, and neither title nor department | a shared or service account, or a person, often a new starter, whose profile was never filled: the user tells them apart by name in `findings.csv`; keep the first out of people rules, fill the second |
| `enabled-no-licence` | an enabled member with no licence | a leaver not disabled, a new starter not licensed yet, or an account that needs none |
| `manager-disabled`, `manager-unlicensed` | people report to an account that is off or holds no licence | move the reports to who manages them now |
| `manager-not-a-user-read` | the manager is a contact or another object | check it is meant |
| `reporting-cycle` | the manager links loop | break it: one of them reports elsewhere |
| `top of a tree` | no manager, with reports | one per organisation is the usual shape; each extra is a break in the chain |
| `in no tree` | no manager and no reports | a person the chart cannot place |

- **A partial org chart looks complete.** Org Explorer draws only the
  links that exist, so a person's own branch looks whole, while Graph
  found a manager on about a quarter of licensed accounts
  (reported: a client session, 2026-12-05). Its data "is from Microsoft Entra ID",
  and with no manager data "the user won't be able to see the org chart"
  ([Org Explorer](https://learn.microsoft.com/viva/people-in-viva/introducing-org-explorer),
  read 2026-12-06). So read the manager's share and the count of trees,
  never the chart.
- **Two of the findings mix people with shared accounts.** Of 42
  licensed accounts with neither title nor department on one domain, 33
  were shared, service or device accounts by name and 9 were people, 4 of
  them created five weeks before and never signed in; among 30 enabled
  with no licence sat one leaver's (observed
  2026-12-21, one tenant). So never hand either list over as all one
  kind. `findings.csv` dates each account in `createdDateTime`, and in
  `lastSuccessfulSignInDateTime` where `fetch --sign-ins` read it: a
  recent creation with no sign-in points to a new starter, and an old
  last success to a leaver. **A date never proves a person**: a shared
  account in use signs in as people do, and one made last week looks
  like a new starter, so the name decides.
- **`none recorded` is Graph's silence, not proof.** It keeps a last
  success only since 2023-12-01, with no backfill
  ([signInActivity](https://learn.microsoft.com/graph/api/resources/signinactivity),
  read 2026-12-22), and no creation date for some users created or synced
  before June 2018, while a synced user's is the day it first reached
  Entra ([user](https://learn.microsoft.com/graph/api/resources/user),
  read 2026-12-22). `not read` is a date `fetch` did not ask for or get.
- **Compare two runs by domain, never by total.** The totals mix every
  domain, so a company taken in reads as a change to the old one: a
  department count rose by 26 on 26 accounts of a second domain, the
  first domain's unchanged (observed 2026-12-21, one tenant). The lines
  under `by user principal name domain` keep them apart. A domain can
  name a company: say it to the user here, and in no repo, issue or
  message to anyone else.
- **A spelling matters by what reads it.** A membership rule's string
  operations "aren't case sensitive"
  ([dynamic membership rules](https://learn.microsoft.com/entra/identity/users/groups-dynamic-membership),
  read 2026-12-06), so `Finance` and `finance` match one rule, while a
  difference in spacing or punctuation does not; a profile card shows
  each as typed.
- **No `spelled several ways` line proves one spelling; `values.csv`
  shows the rest.** That line groups values alike once case, spacing,
  punctuation and `&` are set aside, so an abbreviation beside its long
  form, a typo and two names for one team each count as a value of
  their own: a run printed nothing for a department holding all three
  (observed 2026-12-08, one tenant). `values.csv` lists every value of
  department, job title, company, office and employee type the audited
  hold, with its count, sorted by spelling so look-alikes sit together.
  Its `near` column names the values each may be, and why: `spelling`,
  `spacing`, `joining word`, `initials` (`HR`, `Human Resources`),
  `abbreviation` (`Ops`, `Operations`) or `typo`. Two values apart by a
  number alone, `Floor 3` and `Floor 4`, are never near, and two names
  for one team are past any check. Before a rule reads an attribute,
  the user reads its values there.
- **A near pair is the user's question, never a change.** A shortening
  or a one-letter slip can name two things, `Ops` and `Optics`, `Plans`
  and `Plant`, so the user says which values are one before any
  `rename`.
- **Counts in the conversation, people in the files.** Pass `--names`,
  which prints the people and the spellings, only when the user asks,
  and never paste a row of the files into a message, an issue or a
  commit: the user opens them. A spelling can name a customer or a
  partner.
- **A second run keeps `fix-list.csv`**, which the user may have filled;
  `--new-list` replaces it, and `--all-rows` lists everyone audited, not
  only those with a gap or an odd spelling.

## 4. Decide who owns each value

**Fix a value where its owner keeps it.** `references/profile-sources.md`
has each source and the pages behind this.

- **Entra is what a membership rule reads**, and what Org Explorer
  reads. The Microsoft 365 profile, behind the profile card and Copilot,
  takes Entra's value before the Organizational Data Service's by
  default, and fills an attribute Entra lacks from that service. So an
  upload there can make a profile look right while Entra, and every
  group rule, still holds nothing.
- **A user synced from on-premises Active Directory is fixed there.**
  `apply` refuses such a row, by the user's `onPremisesSyncEnabled`.
- **Where an HR system holds the truth, it should own the values**, and
  a hand-filled sheet is the stopgap: API-driven inbound provisioning
  takes records from any system of record, and both it and the cloud HR
  connectors need Microsoft Entra ID P1. Point to it; setting it up is
  not this skill's.

## 5. Fill the fix list, plan, and apply on a yes

**The user fills `fix-list.csv`**, in Excel or any editor, one row per
person:

- **A cell changed from what `report` wrote is a change; an empty cell
  changes nothing.** So nothing is ever cleared from here, and a cell
  left alone never undoes what the tenant changed since:
  `fix-list.base.json`, beside the sheet, records what was written.
- **A stray space deleted from a cell is a change while the tenant
  still holds the spaced value**, the fix `report`'s second spelling
  asks for. So a spreadsheet that trims cells on save plans its trims
  too, each shown in the plan before anything is written; where the
  tenant moved on since `report`, a trimmed cell changes nothing.
- **Excel rewrites what reads as a number or a date when it opens the
  sheet, and saves what it shows**: it "automatically removes leading
  zeros, and converts large numbers to scientific notation", and its
  automatic conversions include "a continuous string of letters and
  numbers to a date"
  ([keeping leading zeros](https://support.microsoft.com/office/keeping-leading-zeros-and-large-numbers-1bf7b935-36e1-4985-842f-5dfa51f85fe7),
  read 2026-12-06). Opened and saved with no edit, an employee ID of
  `00123` came back `123`, and an office of `3-14` came back `14-Mar`
  (observed 2026-12-06, Excel 16.0 build 20625, en-US).
  The plan calls such a value a problem, never a change, for numbers
  and for dates in English month names or digits. It cannot tell one
  typed new into an empty cell, or another language's month names:
  fill IDs and room numbers in a text editor, or in a column Excel
  imported as text.
- **The `manager` column takes the manager's user principal name**, or
  object id. The `id` column is the row's key: leave it.
- Rows can be deleted. Columns `userPrincipalName` and `displayName`
  are for reading and are never written.

**To rename a value for everyone holding it, `rename` sets the cells**,
so nobody edits the sheet by hand to unify a department:

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/org-data.py" rename "<folder>" department --from "<old>" --from "<another old>" --to "<new>"
```

- **The user names the values**, read off `values.csv`: the agent
  reads them into the conversation only when asked, as with `--names`.
- **`--from` matches a value with its case and spacing folded and every
  symbol kept**, so `C# Developer` never takes `C++ Developer`: repeat
  it for each other spelling, `R&D` beside `R and D`, an abbreviation
  or a typo, as `values.csv` lists them. Where a note counts users
  holding another spelling of `--to`, or of a `--from` that a symbol
  sets apart, read those in `values.csv` and
  pass each that is the same value as a `--from` too, never one a
  symbol sets apart. The run is
  refused when no user in the tenant holds any `--from` value; beside a
  held one, a `--from` only typed on the sheet sets each cell typed to
  it, so name one only to correct those cells. A
  `--to` a spreadsheet would make of a held value, `3` from `03`, is
  refused, as `apply` cannot tell it from that conversion.
- **A cell is read as `apply` reads it.** One `apply` plans nothing
  for, left as `report` wrote it or trimmed where the tenant moved on,
  follows the tenant: it is set only where its user still holds an old
  spelling, so a value the tenant changed since `report` is never
  renamed back. One typed to an old spelling is set too. Each cell set
  has the tenant's value recorded in `fix-list.base.json`, so the plan
  runs from that value to `--to`. Where it says that file could not be
  written, it has put the sheet back as it was: free the file and run
  `rename` again, which does the whole rename; `report --new-list`
  would replace the filled sheet. Where it says the sheet could not be
  put back either, it names what to do.
- **It reaches only the sheet's people.** It sets those cells, and adds
  a row for each audited holder the sheet lacks, recorded in
  `fix-list.base.json` too. A holder disabled, unlicensed, a
  guest without `--include-guests`, or synced from on-premises Active
  Directory keeps the old value, and it says how many; a cell the sheet
  already changed to something else is kept, and counted.
- **It sends nothing**: the plan below shows each renamed cell, and the
  user's yes to it is the rename's. It writes the sheet as `report`
  does, byte-order mark and CRLF kept.

**Plan first, always:**

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/org-data.py" apply "<folder>"
```

It sends nothing. Its `plan <digest>: …` line gives how many users,
attribute changes and manager changes the sheet holds after a digest of
them; it writes each as a line of `plan.csv`, and lists every row it
cannot apply as a `problem:`, exit 2:

| Problem | Fix on the sheet |
| --- | --- |
| its id is not among the users read | the `id` was edited, or the user is new: restore it, or fetch again |
| its manager is not among the users read | a mistyped name, or a contact: use a user's principal name |
| the user is their own manager | name someone else, or empty the cell |
| the new manager closes a reporting cycle | one of the people on it reports elsewhere |
| synced from on-premises Active Directory | remove the row, and change it in that directory |
| a value over its length | shorten it: department and company 64, job title 128, employee ID 16 |
| a number or a date came back as a spreadsheet saves one | put the value back as it was |
| a second row for one user | keep one |

**Then ask, once**, with the plan's three counts and the path of
`plan.csv` for the user to read: a yes to "fix the org chart" given
before the plan existed is not this yes. On it:

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/org-data.py" apply "<folder>" --write <digest>
```

- **It plans again and sends only if the digest is the same**, so what
  goes out is what the user saw. A different digest, exit 2 with nothing
  sent, means the sheet was saved or `users.json` fetched since: show
  the new `plan.csv` and ask again.
- **It refuses while any problem stands**, and otherwise sends, per
  user, one `PATCH /users/{id}` holding only the changed attributes and
  one `PUT /users/{id}/manager/$ref` for a new manager, each answering
  `204`. Each call is a line of `apply-log.csv`.
- **It stops at the first refusal**, exit 1, naming the sheet's line and
  Graph's answer. A `403` on the first call most likely means the
  signed-in user, or the token, cannot write users: Update
  user takes `User.ReadUpdate.All` at least and Assign manager
  `User.ReadWrite.All`, and of the directory roles User Administrator
  is the one meant for it, holding "Update most user properties for all
  users", or a custom role holding the three user permissions
  `references/graph.md` names. The Azure CLI's token carried
  `User.ReadWrite.All` (step 1), and a delegated call also needs the
  user's own right (delegated access, read 2026-12-06), so with that
  token a `403` points at the role. No `403` has been seen here. Where
  the role is eligible, activating it is the user's act, never the
  agent's.
- **An answer that never came is logged as unknown**, a timeout or a
  dropped connection, and stops the run the same way: fetch again to
  see whether that call applied.
- **Then fetch and report again**: `users.json` no longer matches the
  tenant, and the second report is the check that the gaps closed. A
  change can take a moment to read back, since the list "might have
  replication delays for users that were recently created, updated, or
  deleted" (List users, read 2026-12-06).

**An admin who works in the portal sets the manager and the employee ID
one user at a time, and the rest for up to 60 users at once**, in the
Microsoft Entra admin center "as at least a User Administrator"
([manage user profile info](https://learn.microsoft.com/entra/fundamentals/how-to-manage-user-profile-info),
read 2026-12-06):

- **One user**: **Entra ID** > **Users**, the user, **Edit
  properties**, then **Job information** for the title, department and
  manager.
- **Several**: on **Entra ID** > **Users**, "you can select up to 60
  users at a time", then **Edit** > **Edit properties**. Its list holds
  company name, department, employee type, job title and office
  location, and neither the manager nor the employee ID: "You must
  visit specific user profiles to edit other properties"
  ([edit multiple users at once](https://learn.microsoft.com/entra/fundamentals/how-to-manage-user-profile-info#edit-multiple-users-at-once),
  read 2026-12-06).

Hand them `findings.csv` and the sheet as the list to work through.

## 6. Draw the reporting tree

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/org-data.py" tree "<folder>" --root <user principal name> --depth 2
mmdc -i "<folder>/tree.mmd" -o "<folder>/tree.png"
```

`tree` writes `tree.mmd`, a Mermaid flowchart of the manager links
among the audited, each box a name and a job title; `mmdc` is
mermaid-cli. Without `--root` it draws every tree.

- **Past about 80 boxes nobody can read it**, and the script says so:
  draw a branch with `--root`, or the top levels with `--depth`.
- **A cycle is left out of the drawing**; `report` names it.
- Names holding quotes, brackets, `&` and accents drew as typed
  (observed 2026-12-06, mermaid-cli 12.2.0).
- With no `mmdc` on `PATH`, say so and hand over `tree.mmd`: installing
  it is the user's.
- **The picture is people's names**: it stays in the folder, for the
  user to open and share as they choose.

## 7. Constraints

- **Read before any write, and plan before any send.** No `--write`
  without a plan the user has seen, a yes given after it, and that
  plan's digest.
- **Never clear a value, and never touch what is not on the sheet**:
  not `accountEnabled`, a user principal name, a licence or a group.
- **The folder stays out of git and its rows out of the conversation.**
  A tenant's people and names go in no repo, issue or message.
- **One tenant per folder, and the pin checked first** (step 1).
- **Graph by REST only**, through the script or `az rest`: no PowerShell
  module, which signs in apart from `az` and its tenant pin.
- **Never activate a role or widen a consent for the user.** A `403` is
  reported with what it needs, and stops the run, bar one on step 2's
  sign-ins read, after which `fetch` runs without the flag.
