---
name: user-lifecycle
description: "Onboards and offboards a person in Microsoft Entra through Microsoft Graph, by a plan sent only on the user's yes. For a joiner, a bundled script plans membership of assigned security and Microsoft 365 groups (a team is its group) and direct licences, from a role file kept in the repo (group ids and licence SKUs, no person's name) or from groups and licences named in the request. For a leaver it plans disabling the account, revoking sign-in sessions and removal from every assigned group, and removes licences only when asked, since that starts Exchange's 30-day deletion of the mailbox. Names what it leaves and why: dynamic, synced, Exchange-kept and role-assignable groups, directory roles, licences a group assigns, and groups the leaver owns. Reads the tenant's licences first and says where Entra ID Governance's Lifecycle Workflows could run the same tasks. Never creates or deletes a user, and gives the admin center's path for each step done by hand."
when_to_use: "Use when asked to onboard or offboard someone in Entra or Microsoft 365: add one person or several to groups or a team, assign or remove a user's licences, give a new starter a role's access, disable a leaver's account, revoke their sessions or remove them from all groups, or whether Lifecycle Workflows could do it. Not for group design or rules (groups), profile attributes or managers (org-data), tenant settings, mailbox or OneDrive handover, or Azure RBAC (access)."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Entra user lifecycle: onboard a joiner, offboard a leaver

Onboarding gives an account that already exists what its role needs:
membership of groups and teams, and licences. Offboarding takes it
away: the account disabled, its sessions revoked, its memberships
removed and, when the mailbox is settled, its licences. Both are a
handful of Graph calls a person, which is where one goes missing. This
skill plans them with a bundled script, shows the plan, and sends it
only on the user's yes.

**Dated, and drilled from Microsoft Learn on 2026-12-06.** The script's
calls are built from those pages and ran only against a local stand-in
for Graph: no call here has met a tenant, and a line that says a fact
was not checked means exactly that.

Detail lives in `references/graph.md`: each call with its permission,
role, answers and limits, the role file's keys and the exit codes, each
citing the Learn page behind it. Past it, Learn, by
`microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no server,
`curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read
2026-11-07). A live page that contradicts a line here wins: say so, act
on the page, and route the fix by `capture-learning`, bar a dated
measured line that names the page it overrules and the call that
measured it, which a page changed since its date sends back to
re-measure. An observed claim is cited or marked pending a doc check,
and stands, marked observed, only where no page covers it.

**Not here.** Creating the account, its password, a Temporary Access
Pass or its sign-in methods. Deleting or restoring a user. A mover: a
change of role is a leaver's removals and a joiner's additions, planned
by hand. Which groups a role should have, and their rules (`groups`).
Profile attributes and managers (`org-data`). Directory roles,
Privileged Identity Management, app assignments and access packages.
The mailbox, OneDrive and devices, beyond naming them. Azure roles
(`access`, in the `azure-core` plugin). Lifecycle Workflows themselves:
the skill says where they are licensed and found, and keeps none.

## 1. Pin the tenant and check who is signed in

**Pin the tenant before any `az` call**: set `AZURE_CONFIG_DIR` to the
directory kept for that tenant, since unset it is the shared `~/.azure`
and every read would be whatever tenant that last held. A pin is a
directory, not a login, so check it. Where a user-scope `CLAUDE.md`
names a directory per tenant, take that one.

```bash
az account show --query "{tenant: tenantId, user: user.name}" -o json
```

**Say the tenant and the user back before reading**: a plan disables
accounts in that tenant.

**Each step has its own permission and its own role.** A delegated call
needs both the scope on the token and the signed-in user's own right
([delegated access](https://learn.microsoft.com/entra/identity-platform/delegated-access-primer), read 2026-12-06):

| Step | Least permission | Role, at least |
| --- | --- | --- |
| add or remove a member | `GroupMember.ReadWrite.All` | Groups Administrator, User Administrator, or the group's owner |
| assign or remove a licence | `LicenseAssignment.ReadWrite.All` | License Administrator or User Administrator |
| disable the account | `User.EnableDisableAccount.All` with `User.Read.All` | User Administrator, for a user with no admin role |
| revoke sessions | `User.RevokeSessions.All` | as the disable |
| read the licences | `LicenseAssignment.Read.All` | Global Reader or Directory Readers |

**Disabling an administrator takes more**: for most admin roles, and
for a member or owner of a role-assignable group, Learn asks a
Privileged Authentication Administrator or a Global Administrator
(`references/graph.md`). A `403` on a disable most likely means that.

The Azure CLI's own token carried `User.Read.All`, `User.ReadWrite.All`
and `Group.ReadWrite.All` (observed 2026-12-06, az 2.90.0, one tenant),
which Learn lists as higher-privileged permissions for every write
here. None is one it lists for reading the licences, yet that read
answered on such a token, which also held `Directory.AccessAsUser.All`,
for a Global Reader (observed 2026-12-24, az 2.90.0, one tenant). A user
with no directory role is untested: on a `403` from `licences`, section
7's path reads them by hand. A token's
scopes are its `scp` claim: read them before the first call, never
printing the token (observed 2026-12-06, jq 1.8.2, on made-up tokens):

```bash
az account get-access-token --resource-type ms-graph --query accessToken -o tsv | tr -d '\r' | jq -R -r 'split(".")[1] | gsub("-";"+") | gsub("_";"/") | @base64d | fromjson | .scp'
```

Activating an eligible role or widening a consent is the user's act,
never the agent's. **A CI identity's token goes in `GRAPH_TOKEN`**,
which the script reads before asking `az`.

## 2. Read the tenant's licences

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/user-lifecycle.py" licences
```

It sends one read and prints each product a user can hold as
`<SKU part number>  <assigned> of <held> assigned`, then one line on
Entra ID Governance. The SKU part numbers are the names a role file and
`--licence` take.

**`Entra ID Governance: held` means Lifecycle Workflows are licensed
here**: "Using this feature requires Microsoft Entra ID Governance or
Microsoft Entra Suite licenses"
([Understanding lifecycle workflows](https://learn.microsoft.com/entra/id-governance/understanding-lifecycle-workflows), read 2026-12-06).
Say so before planning anything, since they do this skill's work on a
schedule, with no session:

- **Their built-in tasks cover it**: add a user to groups or teams,
  assign licences, enable, disable and delete the account, remove the
  user from all or selected groups and teams, remove all or selected
  licences
  ([Plan a Lifecycle Workflow deployment](https://learn.microsoft.com/entra/id-governance/lifecycle-workflows-deployment), read 2026-12-06).
- **They need what this skill does not**: accounts made by an inbound
  provisioning process, and `employeeHireDate` and
  `employeeLeaveDateTime` populated on them, which a workflow's trigger
  reads (the same page).
- **Their limits**: 100 workflows a tenant, a schedule every 3 hours by
  default, and a run on demand "against a maximum of 10 users" (the
  same page).
- **They are made in the admin center**, as at least a Lifecycle
  Workflows Administrator: **ID Governance** > **Lifecycle workflows**
  > **Create workflow**
  ([Create a lifecycle workflow](https://learn.microsoft.com/entra/id-governance/create-lifecycle-workflow), read 2026-12-06).

Then ask which the user wants for this request: a workflow they build
there, or this plan now. A one-off, a tenant with no hire and leave
dates, and a step a workflow has no task for are this skill's.

**`not held` means no active subscription carries the Governance
service plan** (`references/graph.md`); one that is suspended or
cancelled is named on that line. Go on with the plan, and say that
workflows would need the licence.

## 3. Keep each role as a file

A role's access is a list worth writing once: one JSON file per role,
in the repo that holds the tenant's other definitions.

```json
{
  "groups": ["<a group's object id>"],
  "licences": ["<a SKU part number, as licences prints it>"],
  "notes": "Accounts team. Never sent."
}
```

- **Ids and SKUs, never people.** A role file names no person, so it
  can be tracked; who gets the role is in the request.
- **A group by its object id.** A name is a problem: names repeat, and
  the id is what the write is sent to. The `groups` skill's files carry
  each group's id.
- **Prefer a group to a direct licence** where the tenant licenses by
  group: the membership then carries the licence, and the script
  leaves it to the group (section 4). Before licensing a group that
  already grants access, read section 7's line on it.
- **A role file is a list, not a state.** Removing a group from the
  file removes nobody from it.
- **A tenant's role files go in that tenant owner's repo and no
  other.**

## 4. Plan a joiner

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/user-lifecycle.py" join <user> [<user>...] --role "<file>" [--group <group id>] [--licence <SKU>] [--usage-location <CC>]
```

`<user>` is an object id or a user principal name; `--role`, `--group`
and `--licence` repeat and add up. It sends only reads, and per person
prints what it would send: a licence to assign, each group to add them
to, less what they already have. The last line is
`plan <digest>: …` with the counts. A `problem:` line means nothing can
be sent, exit 2:

| Problem | Answer |
| --- | --- |
| no such user | the account is made first, elsewhere: check the name |
| the group's members come from its rule | change the attribute the rule reads (`org-data`), not the group |
| the group is synced from on-premises Active Directory | add the member in that directory |
| a mail-enabled security or distribution group | Graph only reads it: add the member in Exchange |
| the group is role-assignable | its membership grants a directory role: an admin adds the member in the admin center |
| the tenant holds no such product, or none is free | `licences` lists what it holds |
| no `usageLocation` | pass `--usage-location` with the person's two-letter country |

- **`usageLocation` is set only where it is empty and a licence needs
  it**: Graph requires it "for users that will be assigned licenses"
  ([Update user](https://learn.microsoft.com/graph/api/user-update), read 2026-12-06).
  Ask the user for the country; never guess it from a name or a domain.
- **A licence one of the planned groups assigns is left to the group**,
  with a note, so the person is not licensed twice.
- **A team is its Microsoft 365 group.** The member is added to the
  group, and reaches the team by "a background sync mechanism that
  typically takes 24 hours (or more in some cases)"
  ([Create teams and manage members](https://learn.microsoft.com/graph/teams-create-group-and-team), read 2026-12-06).
  Say that with the plan. The Teams call that adds a member at once is
  not one the script sends (`references/graph.md`).
- **A disabled account is noted, never enabled.**

## 5. Plan a leaver

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/user-lifecycle.py" leave <user> [<user>...] [--remove-licences] [--revoke]
```

Per person it plans, in the order it will send them:

1. **The account disabled**, unless it already is.
2. **Its sign-in sessions revoked**, with the disable. Revoking can take
   "a few minutes", and an access token already issued lasts, by
   default, an hour (`references/graph.md`). `--revoke` plans it for an
   account disabled earlier.
3. **Removal from every group Graph can write**: assigned security and
   Microsoft 365 groups.
4. **With `--remove-licences` only**: removal from the groups that
   assign a licence, then each licence assigned to the person directly.

Everything it leaves is a `note:`, with why:

| Left | Why | Whose it is |
| --- | --- | --- |
| a dynamic group | "You can't remove a member from groups with dynamic memberships" | the rule's attribute (`org-data`) |
| a group synced from on-premises | changed in that directory | the directory's admin |
| a mail-enabled security or distribution group | Graph only reads it | Exchange |
| a role-assignable group | its membership is a directory role | an admin, in the admin center |
| a directory role | this skill removes none | an admin, in the admin center |
| an account synced from on-premises | disabled in Active Directory | the directory's admin |
| a guest's sessions | "external users sign in through their home tenant" | their home tenant |
| a group the leaver owns | owners are not changed here; one owned alone is flagged | the `groups` skill |
| every licence | see below | the user's call |

**Licences stay until the user says the mailbox is settled.** "When a
license is removed from a user, Exchange Online data that is associated
with that account is held for 30 days. After the 30-day grace period,
the data is deleted and can't be recovered"
([Assign or unassign licenses for users](https://learn.microsoft.com/microsoft-365/admin/manage/assign-licenses-to-users), read 2026-12-06).
So ask first what happens to the mailbox: converted to shared,
forwarded, exported, or let go. Only then plan with
`--remove-licences`. A licence a group assigns goes with that group's
membership; the script never removes one directly.

**Offboarding is more than Entra.** Microsoft's own list has seven
steps: block sign-in, save the mailbox, wipe and block the mobile
device, forward the email or convert to a shared mailbox, give another
employee access to OneDrive and Outlook data, remove the licence, and
delete the account
([Remove a former employee](https://learn.microsoft.com/microsoft-365/admin/add-users/remove-former-employee), read 2026-12-06).
This skill does the first and, on request, the sixth. Name the rest to
the user as theirs, done in the Microsoft 365 and Exchange admin
centers, OneDrive and Outlook as that page says, and never plan the
seventh.

## 6. Show the plan, ask once, apply by its digest

**Show the plan whole and ask, once.** It names each person by user
principal name and display name so the user can see they are the right
accounts: check them aloud for a leaver. A yes given before the plan
existed is not this yes. On it, run the same line again with the
digest:

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/user-lifecycle.py" leave <user> --apply <digest>
```

- **It plans again and sends only if the digest is the same**, so what
  goes out is what the user saw. A different digest means the request
  or the tenant moved: it prints the new plan and sends nothing.
- **It sends the plan's calls in the plan's order, one at a time**,
  waiting a second after each add to a Microsoft 365 group, as Learn
  recommends for a team.
- **It stops at the first refusal**, exit 1, naming the call, Graph's
  answer and how many calls were not sent. For a leaver that means a
  refused disable removes nothing after it. A `403` points at the
  role or the scope for that step (section 1).
- **An answer that never came is reported as unknown**: plan again to
  see whether that call applied.
- **Then plan again**: it should print nothing to change, and the
  notes that remain are the work left for a person.
- **A plan holds people's names.** Show it in the conversation; put it
  in no file, commit, issue or pull request.

## 7. By hand, in the admin centers

- **Add or remove a group's member**: Microsoft Entra admin center, as
  at least a Groups Administrator: **Entra ID** > **Groups** > **All
  groups**, the group, **Members**, then **+ Add**, or the box beside a
  name and **Remove**
  ([manage groups](https://learn.microsoft.com/entra/fundamentals/how-to-manage-groups), read 2026-12-06).
- **Disable an account and revoke its sessions**: **Entra ID** >
  **Users** > **All users**, the user, under **Account status** select
  **Edit**, in **Properties** clear **Account enabled** and **Save**;
  then on the user's **Overview** page, **Revoke sessions**
  ([Revoke user access](https://learn.microsoft.com/entra/identity/users/users-revoke-access), read 2026-12-06).
- **Assign or remove a user's licences**: Microsoft 365 admin center,
  as "at least a License or User Administrator": **Users** > **Active
  users**, the user's row, **Licenses and Apps**, expand **Licenses**,
  select or clear the boxes, **Save changes** (Assign or unassign
  licenses for users, read 2026-12-06).
- **See or change a group's licences**: Microsoft 365 admin center,
  **Billing** > **Licenses**
  ([Assign or unassign licenses to a group](https://learn.microsoft.com/microsoft-365/admin/manage/manage-group-licenses), read 2026-12-24).
  **To put one on a group**: there, **Assign licenses**, the group, the
  subscription, **Assign licenses**, as at least a Groups, License or
  User Administrator (`references/graph.md`). **Read the group as a list
  of seats first**: each direct member takes one, so settle who should
  not, and check the free units cover the members who lack the product.
  Afterwards read the product's **Errors & issues** tab, since a failure
  shows there and not at the assignment. The group's owner cannot assign
  the licence but adds members, so from then on decides who takes a
  seat: tell the admin who is asked.
- **Lifecycle Workflows**: section 2's path.

## 8. Constraints

- **Plan before any send, and send only the plan the user saw**: no
  `--apply` without a digest from a plan shown after the last change.
- **Never delete a user, create one or enable an account.** The script
  has no call for any of the three.
- **Never build a member removal by hand.** Without its `/$ref`, Graph
  deletes the member itself: the user
  (`references/graph.md`). Removals go through the script.
- **Licences come off only on the user's word about the mailbox**
  (section 5), never as part of a default offboarding.
- **Never guess who a person is.** A display name that matches two
  accounts is a question; the plan's user principal name and id are
  what the user confirms.
- **People's names stay out of files**: role files hold ids and SKUs,
  and no plan is written to disk or pasted into a tracked file.
- **One tenant per request, and the pin checked first** (section 1).
- **Graph by REST only**, through the script or `az rest`: no
  PowerShell module, which signs in apart from `az` and its tenant pin.
- **Never activate a role or widen a consent for the user.** A `403` is
  reported with what it needs, and stops the run.
