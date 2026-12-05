# PIM for Azure roles: what the agent reads, what the user sends

Read 2026-10-30 from Learn's PIM REST pages, listed under Pages, unless
a line says otherwise. The live reads are a client repo session's of
2026-10-25, on `az` 2.90.0. This skill has sent no activation live; a
client repo's own skill sent two on 2026-11-20, after the refusal table.

## Read with `az rest`, never Az PowerShell

**Az PowerShell ignores `AZURE_CONFIG_DIR`**, so the tenant pin
(`SKILL.md` §1) cannot reach `New-AzRoleAssignmentScheduleRequest` or
its siblings. Every call below is `az rest` on Resource Manager.

**Pass `$filter` in a file.** From PowerShell, `asTarget()`'s
parentheses break `az.cmd` before az runs
(observed 2026-10-25, az 2.90.0). `--url-parameters @<file>`
appends the file's keys to
the URL's own query, `?api-version=2020-10-01&%24filter=asTarget%28%29`
(`az` 2.90.0, 2026-10-30, against a closed local port). Write the file
with the Write tool:

```json
{"$filter": "asTarget()"}
```

**Spell the URL in full**, from `https://management.azure.com/`: Git
Bash turns a bare `/subscriptions/…` argument into a path under its
install folder.

## Active roles

```bash
az rest --url "https://management.azure.com/subscriptions/<sub>/providers/Microsoft.Authorization/roleAssignmentScheduleInstances?api-version=2020-10-01" --url-parameters @<dir>/astarget.json --query "value[].properties.{role: expandedProperties.roleDefinition.displayName, scope: scope, type: assignmentType, member: memberType, ends: endDateTime}" -o table
```

- **`asTarget()` lists the signed-in caller's roles**, "including ones
  inherited from groups" (`memberType` `Group`).
- **It also reaches past the scope asked for.** At a subscription it
  returned child-scope roles and ones inherited from a management group,
  `memberType` `Inherited` (live, 2026-10-25). Filter on
  `properties.scope`.
- **`assignmentType` is `Activated` or `Assigned`**, Learn's two values.
  In the live read a permanent assignment had no `endDateTime` and an
  activation had one.
- **Instances are what is active now**; `roleAssignmentSchedules` adds
  what "will become active in the future".
- **A deactivation lingers in the instances.** A minute after a
  `SelfDeactivate`, `asTarget()` still listed the role, `Assigned`, its
  `endDateTime` null, which reads as permanent, while the permissions
  read (below) already showed it gone; a read minutes later listed
  nothing (observed 2026-12-04, az 2.90.0). Trust the permissions read.

## Eligible roles

The same call on `roleEligibilityScheduleInstances`, with the same
file. An eligibility is a schedule object, not a role assignment, so
`az role assignment list` (`SKILL.md` §7 step 3) shows none (derived:
Learn's PIM APIs page says an activation creates the assignment
objects).

**An eligibility at a parent can be activated at a child**, a resource
group under an eligible subscription: Learn's Just-Enough-Access, whose
`eligibleChildResources` API lists the children.

**The portal's Add role assignment offers an eligibility first** on a
PIM-managed scope: its Assignment type tab showed `Eligible
(Recommended)`, time-bound for a year (observed 2026-12-04). For a role
used routinely, choose `Active` and `Permanent`: "If you don't want to
use the PIM functionality, select the Active assignment type and
Permanent assignment duration options", and no eligibility can go to
"applications, service principals, or managed identities"
(role-assignments-portal, § "Step 6: Select assignment type", read
2026-12-04).

## Activation is the user's

**The agent drafts it and never sends it.** PIM records the activation
under the user's name and justification, and its policy may demand
MFA. So the agent writes the body and the command, and the user runs it
or activates on the portal's PIM page.

The body, in a file, its placeholders filled:

```json
{
  "properties": {
    "principalId": "<object id, from az ad signed-in-user show --query id -o tsv>",
    "roleDefinitionId": "/subscriptions/<sub>/providers/Microsoft.Authorization/roleDefinitions/<role id>",
    "requestType": "SelfActivate",
    "justification": "<the user's reason>",
    "scheduleInfo": {
      "startDateTime": "<now, UTC, ISO 8601>",
      "expiration": {"type": "AfterDuration", "duration": "PT4H"}
    }
  }
}
```

- **`roleDefinitionId`** comes from the eligibility read's
  `properties.roleDefinitionId`.
- **`linkedRoleEligibilityScheduleId`** is optional: "if not passed the
  system will pick a `RoleEligibilitySchedule`".
- **`ticketInfo`** (`ticketNumber`, `ticketSystem`) only where the
  policy asks for one, below.
- **A new GUID names each request**: "The name must be unique and
  different for each role assignment."

The command for the user, with `<scope>` the eligibility's
`properties.scope` or a child of it:

```powershell
$env:AZURE_CONFIG_DIR = '<the tenant pin>'; az rest --method put --url 'https://management.azure.com/<scope>/providers/Microsoft.Authorization/roleAssignmentScheduleRequests/<new guid>?api-version=2020-10-01' --body '@<dir>/pim-activate.json' --query properties.status -o tsv
```

**What comes back**: 201 with `properties.status`, `Provisioned` in
Learn's sample, or `Granted` or `PendingApproval` among its 22
values; `PendingApproval` waits for an approver. A refusal
is `RoleAssignmentRequestPolicyValidationFailed` naming the rule:

| Rule | Means | Then |
| --- | --- | --- |
| `ExpirationRule` | the duration passes the policy's maximum | ask for less |
| `JustificationRule` | no `justification` | add one |
| `TicketingRule` | no `ticketInfo` | add one |
| `MfaRule` | "complete Azure Multi-Factor Authentication to submit this request" | activate on the portal, which asks for MFA; whether a fresh `az login` clears it is *unverified* |
| `EligibilityRule` | no eligibility to activate | an admin creates one |

**An existing CLI sign-in has passed an MFA rule.** A client repo's
session sent two `SelfActivate` requests at subscription scope, `PT2H`
with a justification, under a policy requiring MFA and a justification:
both came back `Provisioned` with no new sign-in, and the roles worked a
minute later. Its token had carried `mfa` in `amr` from a Windows
sign-in the day before; neither that nor the policy was re-read on the
day (observed 2026-11-20, az 2.90.0). A policy with an authentication
context is untested.

`RoleAssignmentExists` means "A similar role assignment already
exists": the role is active, so read it rather than asking again.

## Wait until it works

**PIM assigns within seconds; callers may not see it at once.** Learn's
activation page: "Microsoft Entra PIM creates active assignment ...
within seconds", while an application "may not immediately reflect"
it, and "signing out and signing back in may help". `SKILL.md` §7
step 5 gives up to 10 minutes for a role change.

**Read what the caller can do at the target**, then test the action:

```bash
az rest --url "https://management.azure.com/subscriptions/<sub>/resourcegroups/<rg>/providers/Microsoft.Authorization/permissions?api-version=2022-04-01" -o json > <dir>/perms.json
jq -b --arg a 'Microsoft.Authorization/roleAssignments/write' 'def m($p): ($a | ascii_downcase) | test("^" + ($p | ascii_downcase | gsub("[.]"; "[.]") | gsub("[*]"; ".*")) + "$"); any(.value[]; any(.actions[]; m(.)) and (any(.notActions[]; m(.)) | not))' <dir>/perms.json
```

- **The response holds one entry per role** the caller has there, each
  with `actions`, `notActions`, `dataActions` and `notDataActions`.
- **An action is granted when one entry's `actions` match it and that
  entry's `notActions` do not**: "`NotActions` is not a deny rule", so
  a second role granting the action allows it. Permission strings are
  case-insensitive, and `*` matches anywhere in one. For a data action,
  run the filter on `dataActions` and `notDataActions`.
- **The filter printed `true` or `false` as expected** on two fixtures,
  Contributor beside a reader and beside User Access Administrator
  (`jq` 1.8.2, 2026-10-30), not on a live response.
- **The origin used it to wait out the lag**, polling until `true`.
  **It is no gate for a write at a child scope.** With User Access
  Administrator activated at a subscription, the read for a resource
  group listed `Microsoft.Authorization/*` from the first poll, while
  `az role definition create` scoped to that group was refused
  `AuthorizationFailed` at each try from 6 to 14 minutes after
  activation, and `az role assignment create --scope <group>` from 16
  to about 30, a fresh `az login` included. The same definition PUT by
  `az rest` at the subscription, the group its assignable scope, and the
  portal's Add role assignment on the group each went through at once
  (observed 2026-12-04, az 2.90.0, one activation; cause unknown). So
  under a fresh activation, write a custom role at the subscription and
  assign at a child scope from the portal, rather than wait on the CLI.

## Pages

- Use Azure PIM to manage active access with the REST API:
  https://learn.microsoft.com/rest/api/authorization/privileged-role-assignment-rest-sample
- Role Assignment Schedule Requests - Create:
  https://learn.microsoft.com/rest/api/authorization/role-assignment-schedule-requests/create
- Role Assignment and Role Eligibility Schedule Instances - List For
  Scope:
  https://learn.microsoft.com/rest/api/authorization/role-assignment-schedule-instances/list-for-scope
  and
  https://learn.microsoft.com/rest/api/authorization/role-eligibility-schedule-instances/list-for-scope
- Permissions - List For Resource Group, 2022-04-01:
  https://learn.microsoft.com/rest/api/authorization/permissions/list-for-resource-group
- Activate my Azure resource roles in PIM:
  https://learn.microsoft.com/entra/id-governance/privileged-identity-management/pim-resource-roles-activate-your-roles
- Privileged Identity Management APIs:
  https://learn.microsoft.com/entra/id-governance/privileged-identity-management/pim-apis
- Assign Azure roles using the Azure portal, § Step 6:
  https://learn.microsoft.com/azure/role-based-access-control/role-assignments-portal
- Role definitions, `NotActions`, and custom roles' case rule:
  https://learn.microsoft.com/azure/role-based-access-control/role-definitions
  and
  https://learn.microsoft.com/azure/role-based-access-control/custom-roles
