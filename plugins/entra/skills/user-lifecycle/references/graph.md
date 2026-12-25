# The Graph calls behind a joiner and a leaver

Every call the bundled script sends, with the permission and role Learn
gives for it, what it answers and where it is refused. Each line was
read in Microsoft Learn on 2026-12-06; none was run against a tenant,
bar where a line says observed. The script is the one `SKILL.md` runs in
its sections 2, 4 and 5, and its docstring holds the same commands.

A permission is the least privileged one Learn lists, with a higher one
where the Azure CLI's token was seen to carry it. A role is what a
delegated call also needs of the signed-in user.

## Reads

| Call | For | Least permission | Notes |
| --- | --- | --- | --- |
| `GET /users/{id or UPN}?$select=…` | who the person is, licences, account state | `User.Read.All` | `accountEnabled`, `usageLocation`, `userType`, `onPremisesSyncEnabled`, `assignedLicenses` and `licenseAssignmentStates` each need `$select` |
| `GET /users/{id}/memberOf` | direct memberships | `User.Read.All` delegated, `Directory.Read.All` for an app | groups, directory roles and administrative units, told apart by `@odata.type` |
| `GET /groups/{id}?$select=…` | what kind of group | `Group.Read.All` | `assignedLicenses` needs `$select` |
| `GET /users/{id}/ownedObjects` | what a leaver owns | delegated only | "Application: Not supported" |
| `GET /groups/{id}/owners?$select=id` | how many owners an owned group has | `GroupMember.Read.All` | higher: `Group.Read.All` |
| `GET /subscribedSkus?$select=…` | the tenant's licences | `LicenseAssignment.Read.All` | higher: `Directory.Read.All`, `Organization.Read.All`; only `$select` is supported |

- **`memberOf` is read with no cast and no filter.** A cast, `$filter`,
  `$search` or `$orderby` there needs `ConsistencyLevel: eventual` and
  `$count`, and reads an index that "might not be up-to-date"
  ([List a user's direct memberships](https://learn.microsoft.com/graph/api/user-list-memberof), read 2026-12-06).
  So the script takes each group's id from the plain list and reads the
  group itself.
- **`assignedLicenses` on a user "doesn't differentiate"** a direct
  licence from one a group assigns; `licenseAssignmentStates` does: its
  `assignedByGroup` is `null` for a direct licence and the group's id
  otherwise
  ([licenseAssignmentState](https://learn.microsoft.com/graph/api/resources/licenseassignmentstate), read 2026-12-06).
  A licence with no state either way is left, with a note.
- **`ownedObjects` has no application permission**
  ([List ownedObjects](https://learn.microsoft.com/graph/api/user-list-ownedobjects), read 2026-12-06),
  so with an app's token in `GRAPH_TOKEN` a `400` or `403` there
  becomes a note and the plan goes on.
- **A subscription's `appliesTo` says who can hold it**: "Only SKUs
  with target class `User` are assignable"
  ([subscribedSku](https://learn.microsoft.com/graph/api/resources/subscribedsku), read 2026-12-06).
  Free units are `prepaidUnits.enabled` less `consumedUnits`.

## Writes

| Call | Does | Least permission | Higher, on the Azure CLI's token | Delegated role |
| --- | --- | --- | --- | --- |
| `POST /groups/{id}/members/$ref` | adds a member | `GroupMember.ReadWrite.All` | `Group.ReadWrite.All` | Groups Administrator, User Administrator, or the group's owner |
| `DELETE /groups/{id}/members/{id}/$ref` | removes a member | `GroupMember.ReadWrite.All` | `Group.ReadWrite.All` | the same |
| `POST /users/{id}/assignLicense` | adds and removes direct licences | `LicenseAssignment.ReadWrite.All` | `User.ReadWrite.All` | License Administrator, User Administrator, Directory Writers |
| `PATCH /users/{id}` with `usageLocation` | sets the country a licence needs | `User.ReadUpdate.All` | `User.ReadWrite.All` | |
| `PATCH /users/{id}` with `accountEnabled: false` | blocks sign-in | `User.EnableDisableAccount.All` with `User.Read.All` | `User.ReadWrite.All` | User Administrator for a user with no admin role; Privileged Authentication Administrator for any admin |
| `POST /users/{id}/revokeSignInSessions` | invalidates refresh tokens and session cookies | `User.RevokeSessions.All` | `User.ReadWrite.All` | |

The Azure CLI's token carried `User.Read.All`, `User.ReadWrite.All` and
`Group.ReadWrite.All` (observed 2026-12-06, az 2.90.0, one tenant). None
of those is a permission Learn lists for `subscribedSkus`, yet the read
answered on a token holding them and `Directory.AccessAsUser.All`, for an
active Global Reader (observed 2026-12-24, az 2.90.0, one tenant), so it
likely follows the user's own role (inferred).

### Members

- **The body is one reference**:
  `{"@odata.id": "https://graph.microsoft.com/v1.0/directoryObjects/{id}"}`,
  answered `204`
  ([Add members](https://learn.microsoft.com/graph/api/group-post-members), read 2026-12-06).
  A `PATCH` with `members@odata.bind` takes 20 at once, but "If an
  error condition exists in the request body, no members are added", so
  the script sends one call a member.
- **`400`** "when the object is already a member of the group, is
  unsupported as a group member, or when the group was recently created
  and hasn't fully replicated"; **`404`** when the object does not
  exist; **`403`** for a group Graph cannot manage ("This API supports
  only security and Microsoft 365 groups"), a missing permission, or a
  role-assignable group, which takes
  `RoleManagement.ReadWrite.Directory` and the Privileged Role
  Administrator role (Add members).
- **A removal names the member and ends in `/$ref`.** "If `/$ref` is
  not appended to the request and the calling app has permissions to
  manage the member object type, the member object will also be deleted
  from Microsoft Entra ID"
  ([Remove member](https://learn.microsoft.com/graph/api/group-delete-members), read 2026-12-06).
  With `User.ReadWrite.All` on the token, that deletes the user. Inside
  double quotes Git Bash and PowerShell both empty `$ref`, which sends
  that shorter URL: single-quote it, or write `\$ref` in Bash (run
  2026-12-24). An owner with no role that writes groups removed a member
  of an assigned security group by `az rest`
  (observed 2026-12-24, az 2.90.0, one tenant).
- **"You can't remove a member from groups with dynamic memberships"**
  (Remove member): the rule decides, so the script leaves the group and
  says so.
- **A team's members are its Microsoft 365 group's.** Learn adds
  members through the group, recommends "adding a 1 second delay
  between add operations", and says the change reaches Teams by "a
  background sync mechanism that typically takes 24 hours (or more in
  some cases)"
  ([Create teams and manage members](https://learn.microsoft.com/graph/teams-create-group-and-team), read 2026-12-06).
  The Teams call that adds a member at once takes
  `TeamMember.ReadWriteNonOwnerRole.All`
  ([Add member to team](https://learn.microsoft.com/graph/api/team-post-members), read 2026-12-06),
  which the script does not send.

### Licences

- **The body always holds both lists**:
  `{"addLicenses": [{"skuId": "…", "disabledPlans": []}], "removeLicenses": []}`
  to add, `{"addLicenses": [], "removeLicenses": ["…"]}` to remove;
  `removeLicenses` is "Required. Can be an empty collection.", and the
  answer is `200` with the user
  ([user: assignLicense](https://learn.microsoft.com/graph/api/user-assignlicense), read 2026-12-06).
  The script disables no service plan within a product.
- **A licence needs `usageLocation`**: "Required for users that will be
  assigned licenses due to legal requirement to check for availability
  of services in countries/regions", a two-letter ISO 3166 code, "Not
  nullable"
  ([Update user](https://learn.microsoft.com/graph/api/user-update), read 2026-12-06).
- **A group can assign licences instead**: the group's
  `assignedLicenses`, kept in the Microsoft 365 admin center, where
  "any users without a specific location inherit the location of the
  tenant"
  ([Assign or unassign licenses to a group](https://learn.microsoft.com/microsoft-365/admin/manage/manage-group-licenses), read 2026-12-06).
  The script writes no group's licences. Putting one on a group,
  `POST /groups/{id}/assignLicense`, takes
  `LicenseAssignment.ReadWrite.All`, or the higher
  `Group.ReadWrite.All`, and one of Directory Writers, Groups
  Administrator, License Administrator and User Administrator
  ([group: assignLicense](https://learn.microsoft.com/graph/api/group-assignlicense), read 2026-12-24).
  The licensing page's step 1 asks for a License Administrator, where
  its "Before you begin" takes any of the three administrators
  (read 2026-12-24).
- **What removing a group-assigned licence directly does was not
  found on a page**, so the script never tries: it removes only a
  licence whose state says direct.

### The account

- **Disabling is a sensitive action.** User Administrator may disable a
  user with no admin role and holders of a short list of low-privilege
  roles; an Authentication Administrator, Global Administrator,
  Privileged Authentication Administrator, Privileged Role
  Administrator, or a member or owner of a role-assignable group takes
  a Privileged Authentication Administrator or Global Administrator
  ([Who can perform sensitive actions](https://learn.microsoft.com/graph/api/resources/users#who-can-perform-sensitive-actions), read 2026-12-06).
  A `403` on the disable most likely means that.
- **Revoking has a delay and a limit**: "there might be a small delay
  of a few minutes before tokens are revoked", and "This API doesn't
  revoke sign-in sessions for external users, because external users
  sign in through their home tenant"
  ([user: revokeSignInSessions](https://learn.microsoft.com/graph/api/user-revokesigninsessions), read 2026-12-06).
- **An access token already issued still works until it expires**: "By
  default, access tokens issued by Microsoft Entra ID last for 1 hour"
  ([Revoke user access](https://learn.microsoft.com/entra/identity/users/users-revoke-access), read 2026-12-06).
- **An account synced from on-premises Active Directory is disabled
  there** (Revoke user access, its hybrid section); the script plans no
  disable for one.

## The role file

One JSON object per role, kept in a repo:

| Key | Holds |
| --- | --- |
| `groups` | object ids of the groups the role is a member of |
| `licences` | SKU part numbers, as `licences` prints them |
| `notes` | anything for the reader; never sent |

Any other key is a problem, as is a group written by name. A file holds
no person: who gets the role is in the request.

## The Entra ID Governance service plan

`licences` reports the plan as held where a subscription whose
`capabilityStatus` is `Enabled` or `Warning` carries, in its
`servicePlans`, `e866a266-3cff-43a3-acca-0c90a7e00c8b`, which
Learn names `Entra_Identity_Governance` and lists under the products
`Microsoft_Entra_ID_Governance`,
`Microsoft_Entra_Suite_Step_Up_for_Microsoft_Entra_ID_P2` and
`MICROSOFT_365_E7`
([Product names and service plan identifiers](https://learn.microsoft.com/entra/identity/users/licensing-service-plan-reference), read 2026-12-06).
That page may trail a new product, so "not held" means no subscription
that is `Enabled` or in `Warning` carries that plan, not that no
licence could cover the feature.

## Exit codes

| Code | Means |
| --- | --- |
| 0 | done, or nothing to change |
| 1 | Graph refused or failed a call |
| 2 | a bad argument or role file, a plan with problems, or a digest that is not the plan's |
| 3 | no token |
