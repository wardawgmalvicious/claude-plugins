# Roles for Azure access

Read 2026-10-17 from Learn's built-in roles pages,
`learn.microsoft.com/azure/role-based-access-control/built-in-roles/`,
unless a line names another page.

## Control plane and data plane

"Data plane actions are specified in the `DataActions` and
`NotDataActions` properties. By adding these data properties, the
separation between control plane and data plane is maintained." (Role
definitions.)

**Contributor** holds `Actions` `*`, no `DataActions`, and these eleven
`NotActions`:

```text
Microsoft.Authorization/*/Delete
Microsoft.Authorization/*/Write
Microsoft.Authorization/elevateAccess/Action
Microsoft.Blueprint/blueprintAssignments/write
Microsoft.Blueprint/blueprintAssignments/delete
Microsoft.Compute/galleries/share/action
Microsoft.Purview/consents/write
Microsoft.Purview/consents/delete
Microsoft.Resources/deploymentStacks/manageDenySetting/action
Microsoft.Subscription/cancel/action
Microsoft.Subscription/enable/action
```

Copy the list from the privileged built-in roles page: Learn's role
definitions page and its `az role definition list` example show older,
shorter lists. Anything not in `NotActions` is in Contributor's `*`,
which is how it holds the federated-credential write and `listKeys`.

## Data-plane roles

### Key Vault

Each data role's description ends "Only works for key vaults that use
the 'Azure role-based access control' permission model."

| Role | Grants |
| --- | --- |
| Key Vault Secrets User | "Read secret contents": `secrets/getSecret/action`, `secrets/readMetadata/action` |
| Key Vault Secrets Officer | "Perform any action on the secrets of a key vault, except manage permissions": `secrets/*` |
| Key Vault Reader | metadata only: "Cannot read sensitive values such as secret contents or key material" |
| Key Vault Contributor | control plane only: "does not allow you to access secrets, keys, or certificates" |
| Key Vault Data Access Administrator | assigns the Key Vault data roles only, by a built-in condition; cannot change the permission model |

**A caller that rotates a credential it keeps here writes it back each
run**, which Secrets User cannot: an OAuth refresh token the provider
replaces at each refresh, or any self-rotating secret. Give it a
standing Key Vault Secrets Officer on that secret alone,
`--scope <vault id>/secrets/<name>`, and Secrets User at the vault for
the static secrets beside it; an unattended caller never takes a PIM
eligibility, which lapses between runs. Learn calls a role on one secret
"not recommended", bar where "Individual secrets must be shared between
multiple applications" (rbac-guide, § "Best Practices for individual
keys, secrets, and certificates role assignments", read 2026-12-04), as
a token a wrapper and a pipeline both refresh is. **Learn disagrees
with itself on the write**: rbac-guide's walkthrough assigns Secrets
Officer at a secret's scope and tests editing that secret by it (§
"Secret scope role assignment"), where "Secure your Azure Key Vault"
says "Object-scope assignments only support read operations" (§
"Identity and access management"; both read 2026-12-04), and no write
at that scope was tested here. So test it on a scratch secret, never
the live one: give the caller Officer on a throwaway secret in the same
vault, under a name no real secret will take, write a test value there
by the caller's own identity, then remove that assignment and delete
the secret. A deleted secret stays soft-deleted, its name taken, for
the vault's retention, "90 days by default", and purge protection, where
on, bars purging it sooner (soft-delete-overview, § "Soft-delete
behavior"; key-vault-recovery; both read 2026-12-04). A 403 sends the token to a vault holding it alone
only once three causes Learn names are ruled out: a new assignment not
yet applied, which "periodic retry" outlasts; a caller "not using the
client ID that the customer thinks it is", so check the token's object
id against the assignee (rest-error-codes, § "HTTP 403: Insufficient
Permissions"); and the firewall, whose inner code is
`ForbiddenByFirewall` (private-link-diagnostics; both read 2026-12-04).
Compare before writing: one provider returned the same refresh token at each of seven
refreshes, so a write per run only stacked versions (observed
2026-12-04, a client repo).

**Deleting a vault deletes its role assignments, and recovering it
restores none**: redeploy them, which a template naming each assignment
by `guid()` of fixed IDs does (derived, not run). Deleting its resource
group soft-deletes the vault, its name reserved globally for the
retention, 7 to 90 days set at creation, 90 by default, and purge
protection bars purging it sooner (soft-delete-overview; the Bicep
quickstart's "Clean up resources"; both read 2026-12-15). So a vault
named from `uniqueString(resourceGroup().id)` blocks the next deploy
once the group is recreated: fix the template and redeploy, never
delete the group to start over.

### Storage

| Role | Grants |
| --- | --- |
| Storage Table Data Reader | "Allows for read access to Azure Storage tables and entities": `tables/entities/read` |
| Storage Table Data Contributor | read, write and delete: `entities/read`, `write`, `delete`, `add/action`, `update/action` |
| Storage Blob Data Reader | read blobs |
| Storage Blob Data Contributor | read and write blobs |
| Storage Blob Data Owner | "full access to Azure Storage blob containers and data, including assigning POSIX access control": `containers/blobs/*` |

Table operations themselves (read, write, delete a table) sit in
`Actions`, and entity operations in `DataActions`, all under
`Microsoft.Storage/storageAccounts/tableServices/`.

### Monitor

| Role | Grants |
| --- | --- |
| Monitoring Metrics Publisher | `Metrics/Write` and `Telemetry/Write` under `Microsoft.Insights`, both `DataActions`: "Although the Monitoring Metrics Publisher role says 'metrics,' it publishes all telemetry" (Application Insights Entra page) |

### Container Registry

| Registry mode | Pull | Push | Delete |
| --- | --- | --- | --- |
| RBAC Registry Permissions | AcrPull | AcrPush | AcrDelete |
| RBAC Registry + ABAC Repository Permissions (`rbac-abac`) | Container Registry Repository Reader, plus Catalog Lister to list | Container Registry Repository Writer | Container Registry Repository Contributor |

- AcrPull and AcrPush hold `registries/pull/read` and
  `registries/push/write` as `Actions`, with no `DataActions`, so
  Contributor's `*` covers them in RBAC-only mode.
- In ABAC mode the legacy roles "aren't honored", and Owner,
  Contributor and Reader "grant only control plane permissions to
  create, update, and delete the registry itself".
- An ABAC-enabled role assigned without a condition is registry-wide;
  Catalog Lister "doesn't support ABAC conditions".
- Migrating: keep the registry in RBAC-only mode, assign the equivalent
  ABAC-enabled roles, switch, verify, then remove the legacy
  assignments (ABAC repository permissions page).
- "ABAC-enabled mode (`rbac-abac`) will become the default role
  assignment permissions mode for Azure Container Registry in the
  future."

## A Functions app with no keys

Read 2026-10-30 from the Functions pages under Pages below. Each "Live"
line is one client repo's Flex Consumption app, Node 22 with HTTP
triggers only, on a user-assigned identity, 2026-10-25: one observation.

| Connection | Set | Role, and where |
| --- | --- | --- |
| Host storage | `AzureWebJobsStorage__accountName`, `AzureWebJobsStorage__credential` = `managedidentity`, `AzureWebJobsStorage__clientId` = the identity's client ID, in place of `AzureWebJobsStorage` | Storage Blob Data Owner and Storage Table Data Contributor, on the account |
| Flex deployment container | `functionAppConfig.deployment.storage.authentication`: `type: 'UserAssignedIdentity'` and `userAssignedIdentityResourceId`, dropping `DEPLOYMENT_STORAGE_CONNECTION_STRING` | Storage Blob Data Contributor, on the deployment account |
| Telemetry | `APPLICATIONINSIGHTS_AUTHENTICATION_STRING` = `Authorization=AAD;ClientId=<client ID>`, or `Authorization=AAD` for a system-assigned identity; `DisableLocalAuth: true` on the resource | Monitoring Metrics Publisher, on the Application Insights resource |

- **Host storage.** Blob Data Owner "provides the minimum storage account
  permissions" for the connection. Table Data Contributor holds the
  host's diagnostic events: "Without these extra permissions, you might
  see warnings in your logs". An HTTP-only app needs no queue role;
  Learn's Host-required storage column adds Storage Queue Data
  Contributor and Storage Account Contributor for a blob trigger, and
  Durable Functions needs Storage Queue Data Contributor. A role change
  takes "up to 10 minutes". Live: about 10 minutes from assignment to
  first use was enough.
- **Without `__clientId` or `__managedIdentityResourceId`**, "the
  system-assigned identity of the application is used", the `SKILL.md`
  §6 trap in another form. Setting both is invalid.
- **Flex Consumption's deployment container.** "By default, deployments
  use the same storage account (`AzureWebJobsStorage`) and connection
  string", so `allowSharedKeyAccess: false` leaves that setting no way
  in. Blob Data Owner covers the role when it is the same account. The
  CLI's form is `--deployment-storage-auth-type UserAssignedIdentity`
  and `--deployment-storage-auth-value <resource ID>` on
  `az functionapp create`. Live: `allowSharedKeyAccess` read `false`
  after the deploy, and `az functionapp deployment source config-zip`
  still worked. How that deploy signs in, and what follows it, is the
  `functions` skill's, where a repo has it.
- **Telemetry.** Keep `APPLICATIONINSIGHTS_CONNECTION_STRING`: it "is
  still required", and its instrumentation key is no secret, "Ikey unique
  identifiers aren't security tokens or security keys". Learn says to
  disable local auth alongside, which "requires Microsoft Entra
  authentication in order for telemetry to be ingested". Two costs, both
  Learn's: "no Microsoft Entra ID authentication support for local
  development", and on that resource "the JavaScript SDK can't
  authenticate directly from the browser". Live: ingestion continued
  with local auth off, 150 traces and 6 requests in four minutes, none
  at Warning or above.

## Who holds which write

| Permission | Held by | Note |
| --- | --- | --- |
| `Microsoft.Authorization/roleAssignments/write` | Owner, User Access Administrator, Role Based Access Control Administrator | unconstrained, RBAC Administrator can "Assign themselves or others the Owner role" |
| `Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials/write` | Managed Identity Contributor; Contributor and Owner through `*` | Managed Identity Operator holds read and `assign/action` only |
| `Microsoft.Storage/storageAccounts/listkeys/action` | Owner, Contributor, Storage Account Contributor, Storage Account Key Operator Service Role, Reader and Data Access, Virtual Machine Contributor, and others across the built-in-role categories, among them VM Restore Operator, Disk Snapshot Contributor and Log Analytics Contributor | User Access Administrator "permits a security principal to assign any permissions to themselves and others" |
| `Microsoft.Web/sites/config/list/Action` | Owner, Contributor, Website Contributor and Logic Apps Standard Contributor through `Microsoft.Web/sites/*`; Logic Apps Standard Developer by name | lists app settings and connection strings: Reader gets `AuthorizationFailed` from `az webapp config appsettings list`; a slot's is `sites/slots/config/list/Action` |
| `Microsoft.Web/sites/publish/Action` | Owner, Contributor, Website Contributor and Logic Apps Standard Contributor through `Microsoft.Web/sites/*`; Logic Apps Standard Developer by name | opens Kudu, the app's `.scm.` site, by Entra sign-in: Reader's `az rest` to its `/api/vfs/` answers `Forbidden` |
| `<namespace>/register/action` | Contributor and Owner, held on the subscription | |
| `Microsoft.Insights/actionGroups/write` | Monitoring Contributor and Monitoring Policy Contributor through `actiongroups/*`; Contributor and Owner through `*` | both Monitoring roles also hold `metricalerts/*`, the alert rules that name a group |
| A Key Vault's permission model | `Microsoft.KeyVault/vaults/write`, Contributor and Owner, per the default-model page, the portal also needing `roleAssignments/write`; the RBAC guide asks for unrestricted `roleAssignments/write` | the pages disagree, untested; Key Vault Data Access Administrator cannot |
| `Microsoft.Authorization/policyDefinitions/write`, `policySetDefinitions/write`, `policyAssignments/write`, `policyExemptions/write` | Resource Policy Contributor; User Access Administrator through `Microsoft.Authorization/*`; Owner through `*`; never Contributor, whose NotActions drop `Microsoft.Authorization/*/Write` | User Access Administrator lacks `Microsoft.Resources/deployments/*`, so its template deploy also needs Contributor; Resource Policy Contributor holds both, and no role assignments |

Role Based Access Control Administrator also reads "resources of all
types, except secrets" (delegation overview). The storage-key holders
come from the built-in-roles pages, which list more than the storage
authorization page does (2026-11-03). The App Service rows are from the
Web and Mobile permissions and built-in-roles pages, and the Kudu row
from the Kudu overview's RBAC section (2026-12-03); the action-group row
is from the Monitor built-in-roles page (2026-12-04). The policy row is
from the Privileged and the Management and governance built-in-roles
pages (2026-12-11), and Contributor with User Access Administrator on a
subscription deployed a definition, an initiative and an assignment by
`az deployment sub create` (observed 2026-12-11, az 2.90.0).

**A refused settings list has a read-only witness** where a template
set the values. Reader read each parameter's value from the deployment
record (observed 2026-12-03, azure-cli 2.90.0):

```bash
az deployment group show -g <resource-group> -n <deployment> --query properties.parameters
```

A `@secure()` or `securestring` parameter is missing from it: its value
"isn't saved to the deployment history" (Data types in Bicep, read 2026-12-03).
The record shows what that deployment wrote, not a later edit on the
App Service's page, so say which of the two an answer rests on.

**`az webapp show` fetches a credential, so Reader gets
`AuthorizationFailed`** on `Microsoft.Web/sites/publishxml/Action`
(observed 2026-12-03, azure-cli 2.90.0): that action gets the publishing
profile (Web and Mobile permissions, read 2026-12-03), and "a publish
profile is an app-level credential" (Deploy by using GitHub Actions,
read 2026-12-03). Read a site's properties through ARM instead, which
Reader may (observed 2026-12-03, azure-cli 2.90.0):

```bash
az resource show -g <resource-group> -n <app> --resource-type Microsoft.Web/sites --query properties.enabledHostNames -o tsv
```

The Kudu host is the `.scm.` name in that list. With a role holding the
Kudu row's action, `az rest --method get --url
"https://<scm-host>/api/vfs/site/wwwroot/" --resource
"https://management.azure.com/"` lists the site's files read-only
(observed 2026-12-03, azure-cli 2.90.0).

## Key Vault permission models

- **`enableRbacAuthorization`**: `true` is RBAC; `false` or `null` is
  access policies. "Vaults where `enableRbacAuthorization` is `null`
  (from older API versions) continue using access policies."
- **The RBAC default applies only on create**, with API version
  `2026-02-01` or later. Control-plane API versions before it retire on
  2027-02-27; Azure CLI 2.90.0 and Azure PowerShell 16.3.0 support the
  new one.
- **Switching to RBAC** "invalidates all access policies permissions.
  It can cause outages when equivalent Azure roles aren't assigned."
- **An ARM redeploy of an access-policy vault** "deletes any access
  policy in Key Vault and replaces them with access policy in ARM
  template" (access-issue troubleshooting).
- Learn's Key Vault security page: "Legacy access policies have known
  security vulnerabilities and lack support for Privileged Identity
  Management (PIM). Don't use them for critical data and workloads."

## Pages

- Built-in roles, privileged, security, storage, containers, identity,
  monitor:
  `learn.microsoft.com/azure/role-based-access-control/built-in-roles/`
- Role definitions:
  https://learn.microsoft.com/azure/role-based-access-control/role-definitions
- Web permissions and the Website Contributor role:
  https://learn.microsoft.com/azure/role-based-access-control/permissions/web-and-mobile#microsoftweb and
  https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/web-and-mobile#website-contributor
- Kudu's RBAC permissions, and the publish profile as a credential:
  https://learn.microsoft.com/azure/app-service/resources-kudu#rbac-permissions-required-to-access-kudu and
  https://learn.microsoft.com/azure/app-service/deploy-github-actions
- Secure parameters and deployment history:
  https://learn.microsoft.com/azure/azure-resource-manager/bicep/data-types#secure-strings-and-objects
- Delegating role assignment management:
  https://learn.microsoft.com/azure/role-based-access-control/delegate-role-assignments-overview
- Container Registry ABAC repository permissions:
  https://learn.microsoft.com/azure/container-registry/container-registry-rbac-abac-repository-permissions
- Storage management roles and keys:
  https://learn.microsoft.com/azure/storage/common/authorization-resource-provider
- Key Vault RBAC guide and default model:
  https://learn.microsoft.com/azure/key-vault/general/rbac-guide and
  https://learn.microsoft.com/azure/key-vault/general/access-control-default
- Functions connections and app settings:
  https://learn.microsoft.com/azure/azure-functions/manage-connections and
  https://learn.microsoft.com/azure/azure-functions/functions-app-settings
- Flex Consumption deployment settings, and its continuous deployment:
  https://learn.microsoft.com/azure/azure-functions/flex-consumption-how-to#configure-deployment-settings and
  https://learn.microsoft.com/azure/azure-functions/functions-continuous-deployment?pivots=flex-consumption-plan#enable-basic-authentication-for-deployments
- Functions monitoring:
  https://learn.microsoft.com/azure/azure-functions/configure-monitoring
- Application Insights Entra authentication, connection strings and FAQ:
  https://learn.microsoft.com/azure/azure-monitor/app/azure-ad-authentication,
  https://learn.microsoft.com/azure/azure-monitor/app/connection-strings and
  https://learn.microsoft.com/azure/azure-monitor/app/application-insights-faq
