---
name: groups
description: "Designs Microsoft Entra groups and keeps them as files in a repo. Picks the group type for a job (security, Microsoft 365, mail-enabled security, distribution or Exchange dynamic distribution) by what it grants, who must be in it and which service keeps it, since Microsoft Graph writes only security and Microsoft 365 groups. Writes and checks dynamic membership rules: attribute rules, Direct Reports, and the preview MemberOf and Transitive Reports To rules with their Standard priority, licences and limits, and tests a rule against named users before it grants anything. Reconciles one JSON file per group through a bundled script: a plan of what differs from live Graph, sent only on the user's yes and only as planned (POST to groups, PATCH /groups/{id}, owners by $ref), an export that adopts an existing group, and a check that exits 4 on drift for CI. Never deletes a group, keeps no member list, and holds object ids, never people's names. Gives the admin center's path for each step done by hand."
when_to_use: "Use when asked to create, design or audit Entra or Microsoft 365 groups; which group type to use; to write, fix or test a dynamic membership rule (Direct Reports, memberOf, Transitive Reports To); why a dynamic group is empty or out of date; to manage groups as code, plan or apply group files, or add a group drift check to CI. Not for the user attributes a rule reads (org-data), Azure RBAC or group naming (access), Fabric workspace roles (security) or tenant settings."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Entra groups: pick the type, write the rule, keep them as files

A group is how access reaches more than one person, and three choices
decide whether it stays right: its type, which fixes what can use it and
which service keeps it; how its members get there, by hand or by a rule;
and where its definition lives. This skill makes the first two from
Learn's pages and keeps the third in a repo: one file per group, a plan
against the live tenant, and a write only on the user's yes.

**Dated, and drilled from Microsoft Learn on 2026-12-06.** The bundled
script's calls are built from those pages; `export` and `plan` have
read one group in one tenant (observed 2026-12-06), and `test` and
every write ran only against a local stand-in for Graph: a line that
says a call was
not run, or a fact not checked, means exactly that.

Detail lives in `references/`: `rules.md` (rule syntax, the two preview
rules, licences, limits and processing), `graph.md` (the file's keys and
each Graph call with its permissions and errors) and `drift-check.md`
(the pipeline that runs `check`). Each cites the Learn page behind its
claims. Past them, Learn, by `microsoft-learn-mcp`
(`microsoft_docs_search`, then `microsoft_docs_fetch`), or with no
server, `curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented,
read 2026-11-07). A live page that contradicts a line here wins: say so,
act on the page, and route the fix by `capture-learning`, bar a dated
measured line that names the page it overrules and the call that
measured it, which a page changed since its date sends back to
re-measure. An observed claim is cited or marked pending a doc check,
and stands, marked observed, only where no page covers it.

**Not here.** Who is in an assigned group: members are neither read nor
written here. `user-lifecycle` adds people to one, several at once by
object id, which also fills a new assigned group standing in for a rule
whose attribute is not yet spelled one way. The attributes a rule
reads, which `org-data` audits. A group's name, which the `access`
skill's naming reference holds, in the
`azure-core` plugin. What a group is then given: a Fabric workspace role
(`security`, in the `fabric` plugin), a SharePoint site, a team, a
Conditional Access policy, an Azure role (`access`, in `azure-core`) or a
licence. Deleting, restoring or expiring a group. Role-assignable groups
and administrative units, beyond naming them. Exchange's own groups,
beyond saying where they are kept.

## 1. Pin the tenant and check who is signed in

**Pin the tenant before any `az` call**: set `AZURE_CONFIG_DIR` to the
directory kept for that tenant, since unset it is the shared `~/.azure`
and every group read would be whatever tenant that last held. A pin is a
directory, not a login, so check it. Where a user-scope `CLAUDE.md`
names a directory per tenant, take that one.

```bash
az account show --query "{tenant: tenantId, user: user.name}" -o json
```

**Say the tenant and the user back before reading**: a plan describes
that tenant, and a file's `id` means nothing in another.

**Reading takes `Group.Read.All`, writing `Group.ReadWrite.All`**, as a
delegated or an application permission, and "All group-related
operations in Microsoft Graph need administrator consent"
([groups overview](https://learn.microsoft.com/graph/api/resources/groups-overview),
read 2026-12-06). The Azure CLI's own token carried
`Group.ReadWrite.All`, and `export` and `plan` read a group and its
owners with it (observed 2026-12-06, az 2.90.0, one tenant). Writes by
hand with it succeeded too, through `az rest`: a `POST` to `/v1.0/groups`
with its owner bound, and a `PATCH` of a description, the user holding
Groups Administrator (observed 2026-12-08, one tenant); `apply` itself
has not run against a tenant. A delegated call also needs the signed-in
user's own right
([delegated access](https://learn.microsoft.com/entra/identity-platform/delegated-access-primer),
read 2026-12-06), so with that token a `403` on a write points at the
user's role or ownership of the group. A token's scopes are its `scp`
claim: read them before the first call, never printing the token
(observed 2026-12-06, jq 1.8.2, on made-up tokens):

```bash
az account get-access-token --resource-type ms-graph --query accessToken -o tsv | tr -d '\r' | jq -R -r 'split(".")[1] | gsub("-";"+") | gsub("_";"/") | @base64d | fromjson | .scp'
```

In the admin center
the same work takes "at least a Groups Administrator"
([manage groups](https://learn.microsoft.com/entra/fundamentals/how-to-manage-groups),
read 2026-12-06). Activating an eligible role or widening a consent is
the user's act, never the agent's.

**Whether an eligible built-in role is active is the token's `wids`
claim**, the template ids of the user's directory roles, Groups
Administrator's being
`fdd7a751-b60b-444a-984c-02652fe8fa1c`: the command above with
`[.wids, .iat]` for `.scp`. The CLI can hand back a token it cached
before the activation, whose `wids` lacks the role, so read the role as
inactive only where `.iat`, its issue time in Unix seconds, is after the
activation. On an older token, read the role from the directory instead,
by the `transitiveMemberOf` call below; a write that needs the role
waits for a fresh token, which the user takes on their yes, by
`az logout` and `az login --tenant <tenant> --allow-no-subscriptions`,
which an admin with no Azure subscription there needs, with the pinned
`AZURE_CONFIG_DIR` set, then `az account show`. Learn sets `wids`
per application, and only "from the section of roles present in
Microsoft Entra built-in roles"
([access token claims](https://learn.microsoft.com/entra/identity-platform/access-token-claims-reference),
read 2026-12-08), and the CLI's token carried it;
`GET /v1.0/me/transitiveMemberOf/microsoft.graph.directoryRole` lists
the same roles (both observed 2026-12-08, one tenant). **A custom role
shows in neither**: one made user writes that no built-in role in
either list could (observed 2026-12-08, az 2.90.0, one tenant).
`GET /v1.0/roleManagement/directory/roleDefinitions?$filter=isBuiltIn eq false`
reads its permissions with the CLI's token (observed 2026-12-08), never
whether it is active.
`GET /v1.0/roleManagement/directory/roleAssignments?$filter=principalId eq '<user id>'`
lists the active role assignments made to the user directly, a custom
role's among them; one through a role-assignable group carries the
group's id, so it shows only under that id. It accepts every permission
and role the definitions read does
([view assignments](https://learn.microsoft.com/entra/identity/role-based-access-control/view-assignments),
[list roleAssignments](https://learn.microsoft.com/graph/api/rbacapplication-list-roleassignments),
[PIM tutorial](https://learn.microsoft.com/graph/tutorial-assign-azureadroles),
read 2026-12-08); not run here. PIM's
`roleAssignmentScheduleInstances` needs
`RoleAssignmentSchedule.Read.Directory`
([list instances](https://learn.microsoft.com/graph/api/rbacapplication-list-roleassignmentscheduleinstances),
read 2026-12-08), which the CLI's token lacks: `403
PermissionScopeNotGranted` (observed 2026-12-08).

**A CI identity's token goes in `GRAPH_TOKEN`**, which the script reads
before asking `az`.

## 2. Pick the group type

| Type | For | Members by rule | Kept in | Graph |
| --- | --- | --- | --- | --- |
| Security | access to a resource | users or devices | Entra | writes |
| Microsoft 365 | people who work together: a mailbox, a site, a team | users only | Entra | writes |
| Mail-enabled security | access, and mail to the same list | no | Exchange | reads only |
| Distribution | mail only | no | Exchange | reads only |
| Dynamic distribution | mail to whoever matches a filter | Exchange's own filter | Exchange | absent |

- **Default to a security group for access.** Security groups "control
  access to resources. They can include users, other groups, devices,
  and service principals"; Microsoft 365 groups "are designed for
  collaboration", with shared resources such as Outlook conversations,
  a SharePoint team site and a OneNote notebook (groups overview, read
  2026-12-06). Pick Microsoft 365 only where the people need those.
- **Graph writes only the first two.** "Microsoft Graph supports only
  Microsoft 365 groups and Security groups"; mail-enabled security and
  distribution groups are "read-only through Microsoft Graph"
  ([403 adding a user to a group](https://learn.microsoft.com/troubleshoot/entra/entra-id/users-groups-entra-apis/authorization-requestdenied-403-error-add-user-group),
  read 2026-12-06), and dynamic distribution groups "aren't supported in
  Microsoft Graph" (groups overview). So the script refuses the other
  three, and an admin makes them in the Exchange admin center, under
  **Recipients** > **Groups**: its **Mail-enabled security** tab
  ([mail-enabled security groups](https://learn.microsoft.com/exchange/recipients-in-exchange-online/manage-mail-enabled-security-groups),
  read 2026-12-06) and its **Dynamic distribution list** tab (the
  dynamic distribution page below).
- **A mail-enabled security group takes no rule and no device**: it
  "can't be dynamically managed through Microsoft Entra ID and can't
  contain devices"
  ([compare groups](https://learn.microsoft.com/microsoft-365/admin/create-groups/compare-groups),
  read 2026-12-06). Where access must follow an attribute, use a dynamic
  security group and mail the people another way.
- **A dynamic distribution group is Exchange's, filter and all.** Its
  list is stored, then "refreshed at least once every 24 hours"
  ([dynamic distribution groups](https://learn.microsoft.com/exchange/recipients-in-exchange-online/manage-dynamic-distribution-groups/create-manage-dynamic-distribution-groups),
  read 2026-12-06). Nothing in section 3 applies to its filter, and this
  skill did not drill it.
- **A group that will hold an Entra role is role-assignable, chosen at
  creation and never after**: assigned membership only, no nested
  group, and `isAssignableToRole` "is immutable"
  ([role-assignable groups](https://learn.microsoft.com/entra/identity/role-based-access-control/groups-concept),
  read 2026-12-06). The script creates none: make it in the admin
  center.
- **Name it by the `access` skill's naming reference**, in the
  `azure-core` plugin, which also says how far Entra's own naming policy
  reaches. Where that plugin is not enabled, say so and ask the user for
  the name rather than inventing a convention.
- **Read the consumer's own rule before settling the type**, in its
  skill or its page: a Fabric workspace role (`security`), a SharePoint
  site, a team, a Conditional Access policy. Entra's side of that is in
  `references/rules.md`: the per-user membership limits, and what a
  nested group does not carry.

## 3. Write the membership rule

**Dynamic where an attribute already says who belongs; assigned
otherwise.** A rule turns the attribute into the access control: "the
security of that group's membership depends on who can modify the
attributes referenced in the rule"
([dynamic membership rules](https://learn.microsoft.com/entra/identity/users/groups-dynamic-membership),
read 2026-12-06). So before a rule goes on `user.department`, know how
filled and how consistently spelled it is, which `org-data` measures,
and who can write it.

| Rule | Reaches | Needs | Updates |
| --- | --- | --- | --- |
| `user.department -eq "Finance"` and its kind | whoever matches | Entra ID P1, or Intune for Education | as the directory changes |
| `Direct Reports for "<manager id>"` | one level, and the manager | Entra ID P1, or Intune for Education | as the directory changes |
| `user.memberOf -any (group.objectId -in ['<id>'])` | direct members of up to 50 assigned groups | Entra ID Governance, Standard priority; preview | twice a day |
| `Transitive Reports To <manager id>` | up to 99 levels, and the manager | Entra ID Governance, Standard priority; preview | twice a day |

`references/rules.md` has the syntax, each limit and each licence's
count, with its page. What goes wrong most:

- **A rule holds users or devices, never both**, and a Microsoft 365
  group users only.
- **`Direct Reports for` takes the id in double quotes and combines
  with nothing; `Transitive Reports To` takes it bare and combines.**
  Each adds the manager too.
- **The two preview rules need the group's priority set to Standard**,
  or "you can't create or save the group", and Standard is theirs
  alone. They cannot use `-match` or `-notMatch`
  ([MemberOf Next and Transitive Reports To](https://learn.microsoft.com/entra/identity/users/groups-dynamic-rule-advanced),
  read 2026-12-06).
- **A Standard priority group is no way to revoke quickly**: "Don't use
  these groups when access must be granted or removed right away" (same
  page).
- **Changing a rule removes whoever no longer matches**, and whatever
  the group granted them, and a first population or a rule change can
  take "up to 24 hours"
  ([troubleshoot dynamic groups](https://learn.microsoft.com/entra/identity/users/groups-troubleshooting),
  read 2026-12-06).
- **Prefer `-in` with a list to a chain of `-or`**, and avoid `-match`
  and `-contains` where an exact value serves
  ([more efficient rules](https://learn.microsoft.com/entra/identity/users/groups-dynamic-rule-more-efficient),
  read 2026-12-06). The admin center's rule builder holds five
  expressions; past that, the rule goes in its text box.

`plan` checks each file's rule against these before Graph is asked, and
names what it finds as a `problem:`.

## 4. Test the rule before it grants anything

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/groups.py" test "<file>" <object id> <object id>
```

It asks Graph, for each user's or device's object id, whether the
file's rule would make it a member, and prints `would be a member` or
`would not be a member`. Nothing is saved and no group need exist.

- **Ask the user for three ids**: someone who must match, someone who
  must not, and someone at the edge, such as a person whose attribute is
  empty. Ids, not names: the user finds them in the admin center.
- **It takes a signed-in user's token** holding `User.Read.All`, or
  `Device.Read.All` for a device; for an application the page says "Not
  supported", so it cannot run in CI. The call is beta, where APIs "are
  subject to change"
  ([evaluateDynamicMembership](https://learn.microsoft.com/graph/api/group-evaluatedynamicmembership?view=graph-rest-beta),
  read 2026-12-06).
- **`--details` prints what each expression read**, which is that
  person's values: pass it only when the user asks why.
- **In the admin center**, the same test is the group's **Dynamic
  membership rules** > **Validate Rules** tab, 20 users or devices at a
  time, for at least a Groups Administrator holding the role directly
  ([validate rules](https://learn.microsoft.com/entra/identity/users/groups-dynamic-rule-validation),
  read 2026-12-06).
- **The two preview rules have no test there**: "You can't use Validate
  Rules to test a rule that uses MemberOf Next or Transitive Reports To"
  (MemberOf Next page). Whether the Graph call evaluates them was not
  checked: for those, read the members after the first update.

## 5. Keep each group as a file

One JSON file per group, in one folder of the repo that owns the
tenant's configuration:

```json
{
  "id": "<written by apply or export: never typed>",
  "displayName": "sg-finance-all",
  "description": "Everyone in Finance",
  "type": "security",
  "mailNickname": "sg-finance-all",
  "membership": "dynamic",
  "rule": "user.department -eq \"Finance\"",
  "owners": ["<a user's object id>", "<a second user's>"],
  "notes": "why this group exists; never sent"
}
```

`references/graph.md` has every key with what it takes. The ones that
decide behaviour:

- **`id` is how a file finds its group.** A file with none is a group to
  create, and `apply` writes the new id into it: commit that. Never copy
  a file with its `id`.
- **`type` is `security` or `microsoft365`**, and `membership` is
  `assigned` or `dynamic`. Neither changes after creation from here.
- **`owners` holds at least one user's object id, and two is better**:
  "We recommend assigning at least two owners to a group to ensure
  continuity" (groups overview). An app that creates a group with only
  `Group.Create` and no owner "creates the group anonymously and the
  group isn't modifiable"
  ([Create group](https://learn.microsoft.com/graph/api/group-post-groups),
  read 2026-12-06).
- **`description` is compared only where the file holds it.**
- **`priority` is `"standard"`, only on a group whose rule is one of the
  two preview kinds.**
- **`visibility` is a Microsoft 365 group's, `private` or `public`, and
  `private` where left out**: "If visibility value isn't specified
  during group creation on Microsoft Graph, a security group is created
  as `Private` by default, and the Microsoft 365 group is `Public`"
  ([group resource](https://learn.microsoft.com/graph/api/resources/group),
  read 2026-12-08), so `apply` sends it on create and wherever it
  differs, and `plan` compares it on every Microsoft 365 group. A
  Microsoft 365 group's file with no `visibility` key, an older
  `export`'s or one written by hand, is a `problem:` where the group is
  Public, since it asks for Private: add `"visibility": "public"` to keep
  the group Public, or `"private"` to make it Private. A group whose
  membership is hidden, set only at creation, stays in the admin center.
- **No key lists members.** A dynamic group's members are its rule's,
  and an assigned group's stay where they are managed.

**Adopt a group that exists** rather than typing its file:

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/groups.py" export "<folder>" <group object id>
```

It writes `<folder>/<name>.json` from the live group, its Standard
priority and a Microsoft 365 group's visibility included, `--name`
picking the file's name, and refuses a file that exists, a group synced
from on-premises Active Directory, a role-assignable group, one whose
membership is hidden, and a type Graph only reads. Then `plan` the
folder: an adopted group should
print nothing to change.

## 6. Plan, then apply on a yes

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/groups.py" plan "<folder>"
```

It sends only reads. Per file it prints `create` with the group's shape
and rule, or `update` with each property as `live  ->  file` and each
owner to add or remove, by object id; a file in sync prints nothing. The
last line is `plan <digest>: …` with the counts. Each file it cannot
act on is a `problem:`, exit 2:

| Problem | Answer |
| --- | --- |
| a key it does not know, a bad value, a rule Learn's limits refuse | fix the file |
| a group of that name exists, and the file has no id | adopt it with `export`, or rename |
| its id names no group in this tenant | the group was deleted, or the file is another tenant's: nothing is created over an id |
| the group's type differs from the file's | a type does not change: correct the file |
| the group's membership type differs | change it in the admin center, below, then plan again |
| synced from on-premises Active Directory | change it in that directory |
| the group is role-assignable | its owners decide who holds a directory role: keep it in the admin center, and remove the file |
| the group's membership is hidden | set only at creation: keep it in the admin center, and remove the file |
| the group is Public and the file sets no visibility | add `"visibility": "public"` to keep it Public, or `"private"` to make it Private |

**Then show the plan and ask, once.** A plan holds group names, rules
and object ids, no person's name, so it can be shown whole. A yes given
before the plan existed is not this yes. On it:

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/groups.py" apply "<folder>" --plan <digest>
```

- **It plans again and sends only if the digest is the same**, so what
  goes out is what the user saw. A different digest means the files or
  the tenant moved: it prints the new plan and sends nothing.
- **It sends** one create per new group with its owners bound, to
  `/v1.0/groups`, or `/beta/groups` where the file sets `priority`,
  one `PATCH /groups/{id}` holding only what differs, and owners by
  `$ref`, each added before any is removed, since a group's last owner
  cannot go. It never deletes a group and never touches members.
- **It stops at the first refusal**, exit 1, naming the file and Graph's
  answer. A `403` most likely means the signed-in user or the token
  cannot write groups (section 1). A `400` on a rule is Graph refusing
  the rule: its message says why.
- **An answer that never came is reported as unknown**: plan again to
  see whether that call applied. A create that did apply left a group
  the file has no id for, which the next plan names as a problem.
- **Then plan again**: it should print nothing to change. Two things
  can show:
  - "An admin user is automatically added as the group owner of a
    Microsoft 365 group they create but not of a security group"
    (Create group), so the plan may offer to remove whoever ran the
    apply: add them to the file, or apply again;
  - "A non-admin user can't add themselves to the group owners
    collection" (Create group): leave the signed-in user out of
    `owners` then.
- **A new group with `priority` is sent to the beta endpoint with
  `dynamicMembershipPriority`, which Learn documents only as a change
  to a group that exists.** That create was never run against a tenant.
  Where Graph refuses it, the admin makes the group with **Group
  priority** set to **Standard**, and `export` adopts it.

**By hand, in the Microsoft Entra admin center**, as at least a Groups
Administrator:

- **Create**: **Entra ID** > **Groups** > **All groups** > **New
  group** (manage groups, read 2026-12-06); for a preview rule, set
  **Group priority** to **Standard** before **Add dynamic query**
  (MemberOf Next page).
- **Change the membership type**: the group > **Properties** >
  **Membership type**, then **Add dynamic query** for a rule. Going
  dynamic, members "who don't" meet the rule "are removed"
  ([change membership type](https://learn.microsoft.com/entra/identity/users/groups-change-type),
  read 2026-12-06).
- **Pause or resume a rule's processing**: **Pause processing** on the
  group's overview page, which also shows the rule's processing status
  ([create a rule](https://learn.microsoft.com/entra/identity/users/groups-create-rule),
  read 2026-12-06); the file's `processing` key sets the same.

## 7. Check for drift in CI

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/groups.py" check "<folder>"
```

`check` is `plan` with an exit code for a pipeline: 0 in sync, 4 where
a file and its group differ, 2 for a problem, 1 where Graph refused.
`references/drift-check.md` has the workflow and what its identity
needs.

- **The pipeline's identity reads and never writes**: the
  `Group.Read.All` application permission and nothing more. Where the
  `provision-deploy-identity` skill is installed, it sets up the
  identity a workflow signs in with; granting it the permission is an
  admin's step, in that reference.
- **A pipeline never applies.** Drift is a question for a person: the
  change in the tenant was right, so the file follows it by `export` or
  an edit, or it was not, so a session plans and applies on a yes.
- **The pipeline runs the repo's own copy of the script**, one file
  with no dependency, since a plugin is not installed there.

## 8. Constraints

- **Plan before any send, and send only the plan the user saw**: no
  `apply` without a digest from a plan shown after the last change.
- **Never delete a group, and never change one's type from here.** A
  file removed from the folder removes nothing.
- **Never read or write members.** Membership of an assigned group is
  its owners' to manage; a file lists none.
- **Ids in files, never names**: an owner is an object id, and no file,
  plan or commit holds a person's name.
- **A tenant's group files go in that tenant owner's repo and no
  other.**
- **One tenant per folder, and the pin checked first** (section 1).
- **Graph by REST only**, through the script or `az rest`: no
  PowerShell module, which signs in apart from `az` and its tenant pin.
- **Never activate a role or widen a consent for the user.** A `403` is
  reported with what it needs, and stops the run.
