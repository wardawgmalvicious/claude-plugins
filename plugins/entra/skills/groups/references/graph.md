# The group file and the Graph calls behind it

What a group file may hold, then every call `groups.py` makes, with the
Learn page that sets its shape, its permission and its limits, and what
a refusal means. Microsoft Graph v1.0 unless a line says beta; each page
read on 2026-12-06. None of these calls was run against a tenant: the
script's suite holds their shape against a local stand-in.

## Contents

- [The file's keys](#the-files-keys)
- [The reads](#the-reads)
- [Create](#create)
- [Update](#update)
- [Owners](#owners)
- [Priority, on beta](#priority-on-beta)
- [The rule test, on beta](#the-rule-test-on-beta)
- [Permissions](#permissions)
- [One-off reads by `az rest`](#one-off-reads-by-az-rest)
- [What a refusal means](#what-a-refusal-means)

## The file's keys

| Key | Takes | Sent as |
| --- | --- | --- |
| `id` | the group's object id; written by `apply` and `export`, never typed | the path of every later call |
| `displayName` | up to 256 characters; required | `displayName` |
| `description` | any text; compared only where the key is present | `description` |
| `type` | `security` or `microsoft365` | `groupTypes`, `mailEnabled`, `securityEnabled` on create; never after |
| `mailNickname` | up to 64 ASCII characters, none of `@ ( ) \ [ ] " ; : < > ,` or a space; required | `mailNickname` |
| `membership` | `assigned` or `dynamic` | `DynamicMembership` in `groupTypes` on create; never after |
| `rule` | a dynamic group's rule, up to 3,072 characters | `membershipRule` |
| `priority` | `standard`, only beside a MemberOf or Transitive Reports To rule | `dynamicMembershipPriority`, on beta |
| `processing` | `on` or `paused`; `on` where absent | `membershipRuleProcessingState` |
| `visibility` | `private` or `public`, a Microsoft 365 group's only; `private` where absent, and a problem where absent against a Public group | `visibility`, on create and wherever it differs |
| `owners` | 1 to 100 user object ids; at most 20 on a create | `owners@odata.bind`, then `owners/$ref` |
| `notes` | anything, for the reader | never sent |

An unknown key is a problem, not ignored, so a typed `members` list
cannot sit in a file looking managed. The limits are Learn's: the name
and nickname from the
[group resource](https://learn.microsoft.com/graph/api/resources/group)
and [Create group](https://learn.microsoft.com/graph/api/group-post-groups),
the rule's from the rules page, the owners' from the service limits
page (`rules.md`).

## The reads

```http
GET https://graph.microsoft.com/v1.0/groups/{id}?$select=id,displayName,description,mailNickname,mailEnabled,securityEnabled,groupTypes,membershipRule,membershipRuleProcessingState,onPremisesSyncEnabled,isAssignableToRole
GET https://graph.microsoft.com/v1.0/groups?$filter=displayName eq '{name}'&$select=id
GET https://graph.microsoft.com/v1.0/groups/{id}/owners?$select=id
```

- **The type is read from three properties**: `Unified` in `groupTypes`
  is a Microsoft 365 group; otherwise `mailEnabled` false with
  `securityEnabled` true is a security group, both true a mail-enabled
  security group, and `mailEnabled` alone a distribution group
  ([groups overview](https://learn.microsoft.com/graph/api/resources/groups-overview)).
  `DynamicMembership` in `groupTypes` is dynamic membership (group
  resource).
- **`onPremisesSyncEnabled` true is a group synced from on-premises**
  (group resource), which the script neither plans nor exports.
- **`isAssignableToRole` true is a role-assignable group**, refused the
  same way: its owners decide who holds a directory role, so they are
  not reconciled from a file.
- **No redirect is followed, and an owner's id is checked** to be an
  object id before it is used: a followed redirect would carry the
  token to a host the script was not given, and an owner's id becomes
  the path of a `DELETE`.
- **A `404` on the first read is a problem, never a create**: the id
  names no group, and making one would hide that.
- **The name lookup runs only for a file with no id.** `displayName`
  supports `$filter` with `eq` (group resource). Entra does not keep
  names unique, so one hit or several is the same problem: adopt one by
  `export`.
- **Owners come in pages**, and the script follows every
  `@odata.nextLink`, to the host it began on only.
- **Not every owner is listed**: "service principals are not listed as
  group owners" on v1.0, and owners are "not available in Microsoft
  Graph for groups that were created in Exchange, distribution groups,
  or groups that are synchronized from an on-premises environment"
  ([List owners](https://learn.microsoft.com/graph/api/group-list-owners)).
  So a file's `owners` are users, and an owner that is a service
  principal is neither shown nor removed.

## Create

```http
POST https://graph.microsoft.com/v1.0/groups
Content-Type: application/json

{
  "displayName": "sg-finance-all",
  "mailEnabled": false,
  "mailNickname": "sg-finance-all",
  "securityEnabled": true,
  "groupTypes": ["DynamicMembership"],
  "membershipRule": "user.department -eq \"Finance\"",
  "membershipRuleProcessingState": "On",
  "owners@odata.bind": ["https://graph.microsoft.com/v1.0/users/{user id}"]
}
```

- Success is `201 Created` with the group, whose `id` the script writes
  into the file (Create group).
- **`displayName`, `mailEnabled`, `mailNickname` and `securityEnabled`
  are required**, the nickname even for a group with no mailbox
  (Create group).
- **`groupTypes`**: `["Unified"]` for Microsoft 365, `[]` for security,
  each with `DynamicMembership` added for a rule (Create group).
- **A Microsoft 365 group is sent `mailEnabled` true and
  `securityEnabled` true**, as the admin center makes one: "Groups
  created using the Microsoft Entra admin center or the Azure portal
  always have **securityEnabled** initially set to `true`" (Create
  group). Its samples send `false`; a group made that way plans in
  sync, since the script does not compare the property.
- **At most 20 owners and members in one create**: "A maximum of 20
  relationships, such as owners and members, can be added as part of
  group creation" (Create group). The script refuses a new file with
  more: create with fewer, then add the rest.
- **Owners on create are why the file requires one.** "Creating a group
  using the **Group.Create** application permission without specifying
  owners creates the group anonymously and the group isn't modifiable",
  and an app-only Microsoft 365 group with no owner "can result in the
  associated SharePoint Online site not being created automatically"
  (Create group).
- **An app with only `Group.Create` must be able to read what it
  binds**: "To create the group with users as owners or members, the
  app must have at least the *User.Read.All* permission" (Create
  group).
- **Who else becomes an owner**: "An admin user is automatically added
  as the group owner of a Microsoft 365 group they create but not of a
  security group", and "A non-admin user can't add themselves to the
  group owners collection" (Create group).
- **A role-assignable group is never created from a file**:
  `isAssignableToRole` "can only be set while creating the group and is
  immutable", needs `visibility` `Hidden` and "at least the Privileged
  Role Administrator role", and "the group can't be a dynamic group"
  (group resource).

## Update

```http
PATCH https://graph.microsoft.com/v1.0/groups/{id}
Content-Type: application/json

{"description": "Everyone in Finance and Treasury"}
```

- "supply *only* the values for properties that should be updated",
  and success is `204 No Content`
  ([Update group](https://learn.microsoft.com/graph/api/group-update)).
- **The script sends only** `displayName`, `description`,
  `mailNickname`, a Microsoft 365 group's `visibility`, `membershipRule`
  and `membershipRuleProcessingState`. Update group's property table
  lists the first four, `visibility` as "Specifies the visibility of a
  Microsoft 365 group. The possible values are: **Private**, **Public**,
  or empty (which is interpreted as **Public**)" (read 2026-12-08); the rule
  and its processing state are changed through the same call by Learn's
  [change membership type](https://learn.microsoft.com/entra/identity/users/groups-change-type)
  page, with `Update-MgGroup`.
- **It never sends `groupTypes`.** That page changes a group between
  assigned and dynamic by rewriting `groupTypes`, which removes
  "Members who don't" meet the rule; from here that change is a
  problem, made in the admin center on purpose.
- **`displayName` "can't be cleared during updates"** (group
  resource), and a file always holds one.

## Owners

```http
POST https://graph.microsoft.com/v1.0/groups/{id}/owners/$ref
Content-Type: application/json

{"@odata.id": "https://graph.microsoft.com/v1.0/users/{user id}"}
```

```http
DELETE https://graph.microsoft.com/v1.0/groups/{id}/owners/{user id}/$ref
```

- Each answers `204 No Content`. An add answers `400 Bad Request`
  "when the object is already a member of the group", and `404` when
  the object does not exist
  ([Add owners](https://learn.microsoft.com/graph/api/group-post-owners)).
- **"the last owner (a user object) of the group cannot be removed"**
  ([Remove owner](https://learn.microsoft.com/graph/api/group-delete-owners)),
  so the script adds every new owner before it removes one.
- **At most 100 users own one group** (service limits, `rules.md`).

## Priority, on beta

```http
GET https://graph.microsoft.com/beta/groups/{id}?$select=id,dynamicMembershipPriority
PATCH https://graph.microsoft.com/beta/groups/{id}
Content-Type: application/json

{"dynamicMembershipPriority": "Standard"}
```

- Both are from the
  [MemberOf Next and Transitive Reports To](https://learn.microsoft.com/entra/identity/users/groups-dynamic-rule-advanced)
  page, § "Move existing MemberOf groups to MemberOf Next". Neither
  beta's group resource page nor its Update group page lists the
  property (read 2026-12-06).
- **The script reads beta only for a file with `priority`**, so a
  folder with none never leaves v1.0.
- **A new group with `priority` is created by `POST /beta/groups` with
  the property in the body.** No page documents it on a create, and it
  was not run: pending a tenant check. Where it is refused, the group
  is made in the admin center with **Group priority** set to
  **Standard**, then adopted by `export`.
- **Leaving Standard is not planned from a file**: a file with no
  `priority` never reads the property, so remove the rule and the
  priority together in the admin center.

## The rule test, on beta

```http
POST https://graph.microsoft.com/beta/groups/evaluateDynamicMembership
Content-Type: application/json

{"memberId": "{user or device id}", "membershipRule": "user.department -eq \"Finance\""}
```

- It answers `membershipRuleEvaluationResult`, true or false, and
  `membershipRuleEvaluationDetails`, which holds the property values
  the rule read
  ([evaluateDynamicMembership](https://learn.microsoft.com/graph/api/group-evaluatedynamicmembership?view=graph-rest-beta)).
- **Delegated only**: `User.Read.All` for a user, `Device.Read.All` for
  a device; "Application: Not supported". The form with a group id in
  the path, which tests the group's saved rule, takes `Group.Read.All`
  as well; the script does not use it.
- Beta APIs "are subject to change. Use of these APIs in production
  applications is not supported" (same page): a test is a check before
  a write, never a step a pipeline depends on.

## Permissions

| Call | Least, as Learn lists it | The script's suggestion |
| --- | --- | --- |
| Get group, List groups | a permission whose name reads as an artefact of the page, `Group-NestingSupport.ReadWrite.All`; `Group.Read.All` is among the higher ones | `Group.Read.All` |
| List owners | `GroupMember.Read.All`; `Group.Read.All` higher | `Group.Read.All` |
| Create group | delegated `Group.ReadWrite.All`; application `Group.Create` | `Group.ReadWrite.All` |
| Update group, add or remove an owner | `Group.ReadWrite.All` | `Group.ReadWrite.All` |
| evaluateDynamicMembership | delegated `User.Read.All` or `Device.Read.All` | a signed-in user |

- **A read-only identity takes `Group.Read.All` alone**: it covers the
  three reads, and the drift check needs no more.
- **Each is granted with admin consent**: "All group-related operations
  in Microsoft Graph need administrator consent" (groups overview).
- **In the admin center** the same work takes at least Groups
  Administrator
  ([manage groups](https://learn.microsoft.com/entra/fundamentals/how-to-manage-groups)).
- Whether a beta read of `dynamicMembershipPriority` takes more than
  `Group.Read.All` was not checked.

## One-off reads by `az rest`

**Pass the query in a file, never in the URL**: from PowerShell,
`az.cmd` cuts a URL at its first `&`, as `org-data`'s Graph reference
records. `--url-parameters @<file>` takes a JSON object of query
parameters. Keep that file in a scratch folder, never the folder of
group files, where `plan` would read it as a group and call it a
problem. Every dynamic group with its rule:

```json
{"$filter": "groupTypes/any(c:c eq 'DynamicMembership')", "$select": "id,displayName,membershipRule,membershipRuleProcessingState"}
```

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/groups" --url-parameters "@<scratch folder>/dynamic-groups.json"
```

- `groupTypes` supports `$filter` with `eq` (group resource), and
  [List groups](https://learn.microsoft.com/graph/api/group-list) shows
  the same form for `Unified`. The call was not run here.
- A page holds 100 groups by default and 999 at most; follow
  `@odata.nextLink` for the rest (List groups).

## What a refusal means

The script prints the status with the `code` and `message` of Graph's
error body. The last column is this skill's reading for these calls;
none was seen from a tenant.

| Answer | Here, most likely |
| --- | --- |
| exit 3, `az gave no Microsoft Graph token` | signed out, or the wrong pin: the user's `az login`, in the pinned tenant |
| `401` | an expired or foreign token: sign in again, or replace `GRAPH_TOKEN` |
| `403` on a read | no `Group.Read.All`, or consent not granted |
| `403` on a write | no `Group.ReadWrite.All`, or no Groups Administrator role active; or the group is one Graph only reads |
| `404` on a write | the group or the owner was deleted since the plan: plan again |
| `400` on a create or a rule | Graph refuses the body: its message names the property or the rule's fault |
| `400` adding an owner | already an owner: plan again, the tenant moved |
| `429` after every retry | throttled: wait, then plan again, and what applied drops out of the plan |
