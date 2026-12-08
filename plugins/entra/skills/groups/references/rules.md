# Dynamic membership rules: syntax, tiers, limits and processing

What a rule can say, what each kind costs and how often it updates, read
on Microsoft Learn on 2026-12-06. Past this file, the pages named here,
by the route `SKILL.md` gives; a live page that contradicts a line wins.

Pages, each cited below by its short name:

- **rules**: [Manage rules for dynamic membership groups](https://learn.microsoft.com/entra/identity/users/groups-dynamic-membership)
- **advanced**: [MemberOf Next and Transitive Reports To](https://learn.microsoft.com/entra/identity/users/groups-dynamic-rule-advanced)
- **efficient**: [Create simpler, more efficient rules](https://learn.microsoft.com/entra/identity/users/groups-dynamic-rule-more-efficient)
- **create**: [Create or update a dynamic membership group](https://learn.microsoft.com/entra/identity/users/groups-create-rule)
- **troubleshoot**: [Troubleshoot dynamic membership groups](https://learn.microsoft.com/entra/identity/users/groups-troubleshooting)
- **limits**: [Service limits and restrictions](https://learn.microsoft.com/entra/identity/users/directory-service-limits-restrictions)

## Contents

- [Syntax](#syntax)
- [Rules on a manager](#rules-on-a-manager)
- [MemberOf](#memberof)
- [Tiers and licences](#tiers-and-licences)
- [Limits](#limits)
- [Processing](#processing)
- [What a consumer's limits are on Entra's side](#what-a-consumers-limits-are-on-entras-side)

## Syntax

A single expression is `<object>.<property> <operator> <value>`, as
`user.department -eq "Sales"`; expressions join by `-and`, `-or` and
`-not` (rules, read 2026-12-06).

- **A rule's body is at most 3,072 characters** (rules).
- **A rule is about users or about devices.** The rule builder "is
  available only for user-based dynamic membership groups", and a
  Microsoft 365 group holds users only. Only users and devices can be
  members of a dynamic group at all
  ([groups overview](https://learn.microsoft.com/graph/api/resources/groups-overview),
  read 2026-12-06).
- **Operators**: `-eq`, `-ne`, `-startsWith`, `-notStartsWith`,
  `-endsWith`, `-notEndsWith`, `-contains`, `-notContains`, `-match`,
  `-notMatch`, `-in`, `-notIn`, written "with or without the hyphen";
  `-le` and `-ge` are for `employeeHireDate` (rules).
- **Precedence, highest first**: the comparison operators, then `-not`,
  `-and`, `-or`, then `-any` and `-all`. "You need parentheses only when
  precedence doesn't meet your requirements" (rules).
- **`-in` takes a bracketed list**:
  `user.department -in ["50001","50002"]`. Use it where one property is
  compared with several values joined by `-or`: "A single criterion
  makes the rule easier to evaluate" (efficient, read 2026-12-06).
- **Prefer `-eq`, then `-startsWith` or `-endsWith`, to `-match` and
  `-contains`**, which "can increase processing times" (efficient).
  `-contains` "does partial string matches but not matches for items in
  a collection" (rules).
- **Values**: a string takes double quotes; "Regex and string operations
  aren't case sensitive"; property names "are case sensitive". A double
  quote inside a string is escaped by a backtick, a single quote by
  doubling it (rules).
- **Null**: `user.department -eq null` and `-ne null`, the word bare;
  quoted, `"null"` is the literal string. `-not` is no null test
  (rules).
- **Every user**: `user.objectId -ne null`, which "adds
  business-to-business guest users and member users" (rules). Add
  `-and user.userType -eq "Member"` to leave guests out.
- **The properties a rule may read** are the page's tables, by name:
  the user's supported properties, string collections such as
  `proxyAddresses`, extension properties, and the device properties
  under "Rules for devices" (rules). Read the table for a
  property before using it: a rule on an unsupported property cannot be
  saved while processing is on (create, read 2026-12-06).
- **The rule builder holds up to five expressions**, for users only;
  the text box takes what it cannot: more than five expressions, direct
  reports, `-contains` and `-notContains`, set precedence, and complex
  expressions such as `(user.proxyAddresses -any (_ -startsWith
  "contoso"))` (rules). A file's `rule` is always the text-box form.

## Rules on a manager

| | `Direct Reports for "<id>"` | `Transitive Reports To <id>` |
| --- | --- | --- |
| The manager's id | in double quotes | bare |
| Who is in | the manager and their direct reports | the manager and everyone below, up to 99 levels |
| Combines with other expressions | no | yes |
| Rule builder | no | yes |
| Members | users | users only: no device property beside it |
| Updates | as directory changes are processed | twice a day |
| Tier | Entra ID P1, or Intune for Education | Entra ID Governance, Standard priority; preview |

(rules; advanced, read 2026-12-06.)

- **Both follow each user's Manager property**, so a gap breaks the
  chain: for Transitive Reports To, "If a user's manager isn't set or is
  wrong, that user and the people who report up through that user
  aren't included" (advanced). Measure how filled the manager is first;
  `org-data` does.
- **The id is the manager's object id**, never a name or a sign-in name.
- **One group per manager is what Direct Reports costs** past one
  level: "you need one group per manager or a script to cover the rest"
  (advanced).

## MemberOf

```text
user.memberOf -any (group.objectId -in ['<group id>', '<group id>'])
device.memberOf -any (group.objectId -in ['<group id>'])
```

In the admin center, in Graph and in the syntax it is still called
MemberOf; **MemberOf Next** is the name of the version that runs at
Standard priority. The earlier memberOf preview "Ended November 3,
2026" (advanced).

- **Source groups have assigned membership**: "A dynamic membership
  group can't be a source group", and one changed to dynamic later
  pauses the group that reads it.
- **Direct members only**: "If a source group contains another group,
  the members of that nested group aren't included."
- **It combines with other expressions**, in the text box, and at most
  50 source groups go in one rule: "If a rule has more than 50 source
  groups, you can't save it."
- **A source group or manager Entra cannot find stops the updates**:
  mistyped, deleted, or too new to have reached processing. A restored
  one resumes by itself; a wrong id needs the rule edited.
- **Moving a group from the earlier preview** needs no new rule: set
  its priority to Standard, after checking every source group still
  exists.

(All advanced, read 2026-12-06.)

## Tiers and licences

| | Attribute and Direct Reports rules | MemberOf and Transitive Reports To |
| --- | --- | --- |
| Licence | Microsoft Entra ID P1, or Intune for Education | Microsoft Entra ID Governance |
| Counted | each unique user who is a member of any dynamic group | each unique member user of these groups, and each administrator who creates or configures them |
| Assigned to people | not needed: the tenant must hold enough | not needed |
| Devices | no licence | not stated |
| Priority | High, the default | Standard, required |
| Preview | no | yes, and public cloud only |

(rules; advanced.)

- **The count is across all dynamic groups, each person once.** "if you
  have a total of 1,000 unique users in all dynamic membership groups in
  your organization, you need at least 1,000 licenses" (rules).
- **Check the tenant holds P1 by its service plan, not a product**: P1
  comes inside bundles such as Enterprise Mobility + Security E3, so
  look in `GET /v1.0/subscribedSkus` for a `servicePlans` entry
  `AAD_PREMIUM`, id `41781fb2-bc02-4b7c-bd55-b576c07bb09d`
  ([service plan reference](https://learn.microsoft.com/entra/identity/users/licensing-service-plan-reference),
  read 2026-12-08); an `az rest` read found it so in one tenant
  (observed 2026-12-08). `user-lifecycle`'s `licences` reads the same
  call for Entra ID Governance's plan.
- **No `AAD_PREMIUM` is not yet no licence**: Intune for Education
  serves too (rules, read 2026-12-08), and Learn names that licence but
  no service plan that carries the grant. The product is
  `skuPartNumber` `INTUNE_EDU`, `skuId`
  `d9d89b70-a645-4c24-b041-8d3cb1884ec7`, and its plans hold no
  `AAD_PREMIUM`. Other education products, such as Microsoft 365 A1,
  carry a service plan also named `INTUNE_EDU`, id
  `da24caf9-af8e-485c-b7c8-e73336da2693` (service plan reference, read
  2026-12-08). Where either shows, say the tenant may hold the licence
  and have its admin confirm, rather than refusing the group.
- **Without Governance licences, the two preview rules stop**: such
  groups "stop updating and show a processing error on the group's
  overview page" (advanced).
- **Standard priority is set on the group**, by **Group priority** in
  the admin center or `dynamicMembershipPriority` on Graph's beta
  endpoint (`graph.md`). "A rule that uses only user or device
  attributes can't use Standard priority" (advanced).
- **Not in national clouds**: "Available only in the Microsoft Entra
  public cloud" (advanced).
- **Roles**: Groups Administrator, User Administrator, Intune
  Administrator "for security groups only", or Global Administrator
  (advanced).

## Limits

| Limit | Value | Page |
| --- | --- | --- |
| Dynamic groups and dynamic administrative units per tenant, combined | 15,000 | limits |
| Groups and administrative units using MemberOf or Transitive Reports To, combined | 1,000, inside the 15,000 | advanced |
| Source groups in one MemberOf rule | 50 | advanced |
| Levels Transitive Reports To follows | 99 | advanced |
| A rule's body | 3,072 characters | rules |
| Owners of one group | 100 users | limits |
| Role-assignable groups per tenant | 500 | limits |
| Groups a non-admin user can create | 250, shared with other resources | limits |

(limits, read 2026-12-06.)

## Processing

- **Attribute and Direct Reports rules** are re-evaluated "When the
  attributes of a user or a device change"; "You can't manually add or
  remove a member of a dynamic membership group" (rules).
- **A first population or a rule change can take a day**: "the group
  could take up to 24 hours for populating for the first time or after
  a rule change" (troubleshoot, read 2026-12-06).
- **A rule change removes people**: "Existing members of the group are
  removed when a rule is enabled or changed", though "only users who no
  longer meet the new rule" (troubleshoot).
- **Standard priority groups** start processing when created, then
  update "twice a day", on a schedule nobody can change (advanced).
- **Status**, on the group's overview page: **Evaluating**,
  **Processing**, **Update complete**, **Processing error**, **Update
  paused** (create). "While the status is **Processing error**,
  membership isn't updated. Members from the last successful evaluation
  stay in the group, and no new members are added" (create).
- **Paused processing hides a bad rule**: with processing paused "the
  rule is saved anyway, and the error appears only after you resume
  processing" (create). So a file with `"processing": "paused"` can
  apply cleanly and still hold a rule that fails later.
- **Pausing takes at least a Groups Administrator**; a group's owners
  without the role cannot (create).

## What a consumer's limits are on Entra's side

A consumer's own rules for groups are its skill's or its page's. These
are the directory's (limits):

- **Group memberships per user**: Conditional Access "supports up to
  2,048 group memberships per user (direct and indirect)", and with
  SharePoint Online "a user can be a part of up to 2,047 security groups
  in total".
- **A nested group does not carry** app role assignment ("any groups
  nested within the directly assigned group won't have access"),
  group-based licensing, or Microsoft 365 group membership; it does
  carry a Conditional Access policy's group scope.
- **A group that grants access by a Standard priority rule is as
  current as its last twice-daily update**, so it is no way to revoke:
  "don't rely on a Standard priority group to immediately revoke a
  user's access" (advanced).
