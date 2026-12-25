# Tenant Configuration Management: what an admin sets up

Read from `SKILL.md` step 1 when a check there fails, or when the user
asks what an admin must do before the calls work. **Every step here is
an admin's, by hand or by their own call**: the skill hands over the
step and its page, and runs none of them. Every line is from the Learn
page it links, read 2026-12-06 unless a line gives another date, bar
those marked observed, each dated.

## Two sign-ins, three grants

"Two levels of authentication are required": the caller's, to Graph,
and the service's own, to each workload it reads
([authentication setup](https://learn.microsoft.com/graph/utcm-authentication-setup)).

| What | Who holds it | Lets |
| --- | --- | --- |
| The **Tenant Configuration Management** service principal, application ID `03b07b79-c5bc-4b5e-9bfa-13acf4a99998` | the tenant, once added | the service run at all |
| Read permissions and roles per workload | that service principal | a snapshot or a monitor read the workload |
| `ConfigurationMonitoring.Read.All` or `.ReadWrite.All` | the user or app that calls Graph | the calls in `graph.md` |

- **The service runs as its own principal, not as the caller**: "when a
  monitor in `monitorOnly` mode executes, it impersonates the
  TCM-specified principal" (authentication setup). So a caller who can
  read a policy proves nothing about a snapshot of it.
- **A second principal should be there too**: "Customers should ensure
  that the **M365 Admin Services** service principal with **appId**
  `6b91db1b-f05b-405a-a0b2-e3f60b28d645` is also provisioned in their
  tenant", by hand where it is missing (authentication setup).

## Adding the service principal

Learn gives two ways, the Graph PowerShell module and this call
(authentication setup); only the call fits a setup that keeps to REST:

```http
POST https://graph.microsoft.com/v1.0/servicePrincipals
Content-Type: application/json

{"appId": "03b07b79-c5bc-4b5e-9bfa-13acf4a99998"}
```

- **Reading whether it is there takes `Application.Read.All`**, or
  more, of a user and an app alike
  ([List servicePrincipals](https://learn.microsoft.com/graph/api/serviceprincipal-list),
  read 2026-12-24), so an app holding `ConfigurationMonitoring` alone
  should be refused it, a refusal not yet seen here. That says nothing
  of the principal, so report it as unread and go on to step 1's read of
  the monitors. **Once that or a later call is refused, or a snapshot
  job or a monitor's run fails**, have the user run the principal's read
  on their own sign-in, or an admin where the user is refused: the page
  lists a member "with default user permissions" among those it serves.
  That sign-in takes an `AZURE_CONFIG_DIR` of its own, since an
  `az login` over the app's sends the later calls out as the Azure CLI.
- **Added, it is named "Unified Tenant Configuration Management"**, not
  the name Learn gives it, so find it by its application ID (observed 2026-12-08, az 2.90.0).
- **Whether the admin center adds it is still open.** Its permissions
  page grants permissions and roles "to the service principal" and does
  not say it creates one
  ([service permissions](https://learn.microsoft.com/entra/id-governance/tenant-governance/how-to-set-up-permissions-tenant-monitoring)).
  With the principal missing, the page loaded, listing no permissions,
  with **Add permissions** enabled and no warning or offer to add the
  principal; what Add permissions would do was not tried (observed 2026-12-08).
- Learn's PowerShell route connects with `Application.ReadWrite.All`
  and `AppRoleAssignment.ReadWrite.All`, which is the size of the
  admin's sign-in this takes.

## Granting it each workload

**In the admin center**: sign in to the Microsoft Entra admin center
"as at least a Privileged Role Administrator", then **Tenant
Governance** > **Configuration management permissions** (service
permissions). Microsoft Graph application permissions take that role:
a Cloud Application Administrator can consent to any other permission,
but not those
([built-in roles](https://learn.microsoft.com/entra/identity/role-based-access-control/permissions-reference#cloud-application-administrator),
read 2026-12-08). The page loads for a Cloud Application Administrator
too; whether one can grant there was not tried (observed 2026-12-08).
Its third tab, **Delegated permissions**, serves configuration
deployments, which act as the signed-in admin: a snapshot or a
`monitorOnly` monitor needs only the two the table names (service permissions, read
2026-12-08).

| Workload | Resource types | Grant | Where |
| --- | --- | --- | --- |
| Microsoft Entra | [`microsoft.entra.*`](https://learn.microsoft.com/graph/utcm-entra-resources) | the Graph application permissions each type's section lists | **Application permissions** tab |
| Intune | [`microsoft.intune.*`](https://learn.microsoft.com/graph/utcm-intune-resources) | the same, per type | **Application permissions** tab |
| Teams | [`microsoft.teams.*`](https://learn.microsoft.com/graph/utcm-teams-resources) | the **Teams Reader** role | **Entra roles** tab |
| Exchange Online | [`microsoft.exchange.*`](https://learn.microsoft.com/graph/utcm-exchange-resources) | `Exchange.ManageAsApp`, then Exchange roles | the tab, then **Exchange Online PowerShell only** |
| Defender and Purview | [`microsoft.securityandcompliance.*`](https://learn.microsoft.com/graph/utcm-securityandcompliance-resources) | `Exchange.ManageAsApp`, then Security and Compliance roles | the tab, then **Security & Compliance PowerShell only** |
| Copilot and Agent, preview | [`microsoft.copilot.*`](https://learn.microsoft.com/graph/utcm-copilot-resources), [`microsoft.agent.*`](https://learn.microsoft.com/graph/utcm-agent-resources) | `CopilotPolicySettings.Read`, application (authentication setup) | not named on the permissions page |

- **A type's own section says what reading it takes.** A conditional
  access policy's read lists `Policy.Read.All` among seven application
  permissions, where the authorization policy's lists that one alone
  ([Entra resources](https://learn.microsoft.com/graph/utcm-entra-resources)).
  Grant by the sections of the types in the body, least first.
- **Learn also names an Entra role per Entra type** that "can be granted
  to the TCM (Tenant Configuration Management) service principal", on the
  **Entra roles** tab: for Read, Security Reader on 21 types, the
  conditional access policy among them, Global Reader on three and `None`
  on twelve, such as `authorizationPolicy` (the same page, read
  2026-12-22). One role against several broad Graph permissions, but
  untried here, and the page does not say whether it is enough alone.
- **TCM has no type for Intune Endpoint Privilege Management**: none of
  the 68 on its Intune page is an elevation rule or the reusable settings
  a rule points to (read 2026-12-21). The generic
  `settingCatalogCustomPolicyWindows10` lists EPM's template family among
  its values; whether it captures EPM, Learn does not say. Export it by
  Graph beta instead: `deviceManagement/configurationPolicies` where
  `templateReference.templateFamily` is
  `endpointSecurityEndpointPrivilegeManagement`, each one's `/settings`
  and `/assignments`, and the `reusablePolicySettings/{id}` its rules
  name, with `DeviceManagementConfiguration.Read.All`. That family held
  the rules and the settings policies alike (observed 2026-12-21, one tenant).
- **The portal cannot finish Exchange, Defender or Purview.** Their
  roles are assigned to the service principal in Exchange Online
  PowerShell or Security & Compliance PowerShell, and the permissions
  page "doesn't show workload permissions that are assigned to the
  service within Exchange Online, Defender, or Purview" (service
  permissions). An admin who works only in the admin centers cannot do
  this step: say so plainly, and start with the workloads the portal
  does reach.
- **The wizard's permission check is not proof.** In the snapshot and
  monitor wizards the **Permissions** step is read-only, "doesn't
  evaluate whether the user is authorized", and does not see the roles
  held inside Exchange Online, Defender or Purview
  ([create a monitor](https://learn.microsoft.com/entra/id-governance/tenant-governance/how-to-create-monitor)).
  A job's `errorDetails` is the proof.

**By Graph**, an app role is assigned to the service principal with
`POST /servicePrincipals/{resource principal's id}/appRoleAssignedTo`,
its body the id of the resource principal's `appRoles` entry whose
`value` is the permission as `appRoleId`, the resource principal's id
again as `resourceId`, and the TCM principal's id as `principalId`:
the URL's `{id}` and `resourceId` "would both be the `id` of the
resource service principal"
([grant an appRoleAssignment for a service principal](https://learn.microsoft.com/graph/api/serviceprincipal-post-approleassignedto),
read 2026-12-18). Graph recommends this form "as a best practice" over
the client's `appRoleAssignments`
([grant an appRoleAssignment to a service principal](https://learn.microsoft.com/graph/api/serviceprincipal-post-approleassignments),
read 2026-12-18). The ids are object ids in that tenant, not
application ids.

- **The resource is the API that defines the role**: Microsoft Graph
  for a Graph permission, and **Office 365 Exchange Online** for
  `Exchange.ManageAsApp`, under which TCM's Exchange and Security and
  Compliance pages each list it
  ([Exchange resources](https://learn.microsoft.com/graph/utcm-exchange-resources),
  [Security and Compliance resources](https://learn.microsoft.com/graph/utcm-securityandcompliance-resources),
  read 2026-12-18). Exchange's app-only page puts an app's own
  Security & Compliance PowerShell sign-in under **Microsoft Exchange
  Online Protection** instead
  ([app-only authentication](https://learn.microsoft.com/powershell/exchange/app-only-auth-powershell-v2),
  read 2026-12-18): that split is not TCM's.
- **The setup page gives two other forms** (authentication setup, read
  2026-12-18). Its PowerShell route,
  `New-MgServicePrincipalAppRoleAssignment -ServicePrincipalId $TCM.Id`,
  sends the client's `appRoleAssignments`, which Graph documents. Its
  HTTP sample posts the same body to the TCM principal's
  `appRoleAssignedTo`, a form Graph's reference does not give.
- **No app-role assignment POST has been sent here**, by any form: the
  one assignment read back below was an admin's, its route not
  recorded.
- **A grant lists under the client's `appRoleAssignments`**, "granted
  to a service principal", and under the resource's
  `appRoleAssignedTo`, which retrieves "all clients ... that have an
  appRoleAssignment for a given resource service principal"
  ([list appRoleAssignments](https://learn.microsoft.com/graph/api/serviceprincipal-list-approleassignments),
  [list appRoleAssignedTo](https://learn.microsoft.com/graph/api/serviceprincipal-list-approleassignedto),
  read 2026-12-18). The TCM principal's `Policy.Read.All` listed under
  its own `appRoleAssignments`, and its `appRoleAssignedTo` held none
  (observed 2026-12-18, az 2.90.0).

## The caller's permission

Both `ConfigurationMonitoring` permissions need an admin's consent
([permissions reference](https://learn.microsoft.com/graph/permissions-reference)),
for a signed-in user's app or for an app on its own. A Cloud
Application Administrator can consent to the delegated one, and the
application one takes a Privileged Role Administrator
([grant admin consent](https://learn.microsoft.com/entra/identity/enterprise-apps/grant-admin-consent),
read 2026-12-08).

- **Never the Azure CLI's app.** It is a Microsoft first-party app, and
  a first-party client asking a first-party resource for a scope it was
  not preauthorized for gets `AADSTS65002`: such an app "must get
  approval from the API owner before requesting tokens for that API",
  and a caller "must move to another app ID they register"
  ([error codes](https://learn.microsoft.com/entra/identity-platform/reference-error-codes#aadsts-error-codes),
  read 2026-12-08). A grant in the tenant changes nothing: a `Principal`
  grant of `ConfigurationMonitoring.ReadWrite.All` to its principal
  returned `201`, and `az account get-access-token --scope https://graph.microsoft.com/ConfigurationMonitoring.ReadWrite.All`
  still failed with `AADSTS65002` (observed 2026-12-08, az 2.90.0).
  Remove such a grant.
- **A scheduled job calls as an app**: a registration or managed
  identity the admin granted `ConfigurationMonitoring.ReadWrite.All`
  as an application permission, signed in to `az` without a secret
  where the pipeline can federate.
- **Remediation and `applyOnce` never run as an app**: their row reads
  "Not supported" for a service principal (authentication setup).

## Doing the same work in the admin center

Each how-to signs in "as a Global Administrator"; all are under
**Tenant Governance** in the Microsoft Entra admin center.

| Task | Path | Page |
| --- | --- | --- |
| Take a snapshot | **Snapshots** > **New snapshot** | [create snapshots](https://learn.microsoft.com/entra/id-governance/tenant-governance/how-to-create-snapshots) |
| Download its JSON | the snapshot, then **Configuration baseline** | create snapshots |
| Make a monitor from it | the snapshot, then **Create as monitor** | create snapshots |
| Create a monitor | under **Tenant management**, **Monitors** > **New monitor**; upload the baseline JSON, or **Import from snapshot** | [create a monitor](https://learn.microsoft.com/entra/id-governance/tenant-governance/how-to-create-monitor) |
| Read runs | **Monitors**, the **Monitor results** tab | [monitor results](https://learn.microsoft.com/entra/id-governance/tenant-governance/how-to-see-monitor-results) |
| Read drifts | **Monitors**, the **Configuration drifts** tab; a record shows current and expected values | monitor results |
| View, edit or download a baseline | a monitor, then **Baseline** | monitor results |

- **The file in git still leads.** A baseline edited in the admin
  center is a change nobody reviewed: download it and commit it, or
  the next update from git undoes it.
- **A snapshot made there expires the same**: "Snapshot jobs and their
  generated snapshots are retained for 7 days. Download and store the
  baseline JSON before expiration" (create snapshots).

## Licences

Microsoft Entra ID P1 or P2 gives the base capacity, which Learn's
scenarios call Tenant Governance Basic; Microsoft 365 E3 and Business
Premium include P1, and E5 includes P2. Each Microsoft Entra ID
Governance licence adds to it, as Premium, and Microsoft Entra Suite
and Microsoft 365 E7 include that licence
([licensing](https://learn.microsoft.com/entra/id-governance/tenant-governance/licensing)).
The numbers are in `SKILL.md` step 2.
