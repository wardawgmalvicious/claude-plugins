# The baseline a site deploys with, and the deploy

Read from `SKILL.md` §§ 2 and 7. The template, what each line is for,
the code deploy over OIDC, how a first deploy misreports, and a setting
the portal owns.

**The settings are one client's, on two Linux Node 24 apps, and held**
(observed 2026-11-13, Linux Node 24). **The Bicep is this file's
spelling of them: it compiled and linted clean and has deployed
nowhere** (observed 2026-12-15, Bicep CLI 0.49.2). Not all of it is
that deploy's. Those apps ran one instance each then, and
`capacity: 2` came after the host moves in `health-and-scale.md`. The
notes behind it do not say which kind of identity the apps run as, nor
where their template kept app settings: the user-assigned identity
and the settings' own resource are Learn's advice
(`key-vault-references.md`).

Pages behind the cited lines, read 2026-12-15:
[configure-basic-auth-disable](https://learn.microsoft.com/azure/app-service/configure-basic-auth-disable),
[deploy-zip](https://learn.microsoft.com/azure/app-service/deploy-zip),
[deploy-github-actions](https://learn.microsoft.com/azure/app-service/deploy-github-actions),
[configure-common](https://learn.microsoft.com/azure/app-service/configure-common),
[configure-language-nodejs](https://learn.microsoft.com/azure/app-service/configure-language-nodejs),
[quickstart-arm-template](https://learn.microsoft.com/azure/app-service/quickstart-arm-template),
[reference-app-settings](https://learn.microsoft.com/azure/app-service/reference-app-settings),
[azure-subscription-service-limits](https://learn.microsoft.com/azure/azure-resource-manager/management/azure-subscription-service-limits),
[bicep-functions-parameters-file](https://learn.microsoft.com/azure/azure-resource-manager/bicep/bicep-functions-parameters-file)
and the template reference for
[sites](https://learn.microsoft.com/azure/templates/microsoft.web/sites).

## The template

Resource-group scope. The app's identity exists first, already holding
Key Vault Secrets User on the app's vault.

```bicep
param location string = resourceGroup().location
param planName string
param siteName string

@description('A user-assigned identity made before the app, already holding Key Vault Secrets User on the app\'s vault.')
param appIdentityName string

@description('The app\'s own vault, one per app.')
param vaultName string

@description('Checked against az webapp list-runtimes --os linux before each change.')
param linuxFxVersion string = 'NODE|24-lts'

@description('A path the app answers 200 to 299 on, with no sign-in and no redirect.')
param healthCheckPath string = '/health'

resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: appIdentityName
}

resource plan 'Microsoft.Web/serverfarms@2024-04-01' = {
  name: planName
  location: location
  kind: 'linux'
  sku: {
    name: 'B1'
    tier: 'Basic'
    capacity: 2
  }
  properties: {
    reserved: true
  }
}

resource site 'Microsoft.Web/sites@2024-04-01' = {
  name: siteName
  location: location
  kind: 'app,linux'
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${appIdentity.id}': {}
    }
  }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    clientAffinityEnabled: false
    keyVaultReferenceIdentity: appIdentity.id
    siteConfig: {
      linuxFxVersion: linuxFxVersion
      alwaysOn: true
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      healthCheckPath: healthCheckPath
    }
  }
}

// App settings are a resource of their own, and its PUT is the whole list:
// a name left out here is removed from the app.
resource appSettings 'Microsoft.Web/sites/config@2024-04-01' = {
  parent: site
  name: 'appsettings'
  properties: {
    SCM_DO_BUILD_DURING_DEPLOYMENT: 'false'
    EXAMPLE_SECRET: '@Microsoft.KeyVault(VaultName=${vaultName};SecretName=example-secret)'
  }
}

resource ftpCredentials 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2024-04-01' = {
  parent: site
  name: 'ftp'
  properties: {
    allow: false
  }
}

resource scmCredentials 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2024-04-01' = {
  parent: site
  name: 'scm'
  properties: {
    allow: false
  }
}

output defaultHostName string = site.properties.defaultHostName
output customDomainVerificationId string = site.properties.customDomainVerificationId
```

## What each line is for

- **`B1` is the floor.** Always On is offered from Basic up, blank for
  Free and Shared in the App Service limits table
  (azure-subscription-service-limits, read 2026-12-15); the free
  managed certificate and a health check that reroutes need Basic too
  (`custom-domain.md`, `health-and-scale.md`). `capacity: 2` is
  `health-and-scale.md`'s.
- **Both publishing-credential policies at `allow: false`** turn off
  basic authentication for FTP and for the SCM site. "Starting with ARM
  API version 2024-11-01, sites are created with basic authentication
  disabled by default" (quickstart-arm-template, read 2026-12-15), so
  under an older version the template has to say it, and saying it
  under any version keeps a portal change from standing. "SCM basic
  authentication is required for enabling FTP basic authentication"
  (configure-basic-auth-disable, read 2026-12-15). What stops working
  is a publish profile: "Existing GitHub Actions workflows that use
  basic authentication don't work" (the same page).
- **`httpsOnly: true`** redirects HTTP, and decides how the health
  check calls: its requests "are sent via HTTPS when HTTPS Only is
  enabled on the site. Otherwise, they're sent over HTTP"
  (monitor-instances-health-check, read 2026-12-15).
- **`ftpsState: 'Disabled'` and `minTlsVersion: '1.2'`**: the first
  takes `AllAllowed`, `Disabled` or `FtpsOnly`, the second `1.0` to
  `1.3` (sites template reference, read 2026-12-15).
- **`alwaysOn: true`**: "When Always On is turned off (default), the
  app is unloaded after 20 minutes without any incoming requests", and
  with it on "the front-end load balancer sends a `GET` request to the
  application root every five minutes" (configure-common, read
  2026-12-15), so the root path sees that traffic.
- **`healthCheckPath`** has no default, "There's no default Health
  check path", and changing it restarts the app, "Health check
  configuration changes restart your app"
  (monitor-instances-health-check, read 2026-12-15).
  `health-and-scale.md` has what the path must answer.
- **`clientAffinityEnabled: false`** for a stateless app: the property
  is "Default is true" (sites template reference, read 2026-12-15).
- **`linuxFxVersion`** is checked before each change against
  `az webapp list-runtimes --os linux`, which the Node page gives and
  whose `--os` is also spelled `--os-type` (its `-h`, azure-cli
  2.90.0). A runtime App Service does not carry showed up only as a
  health check that never passed (observed 2026-11-13, Linux Node 24).
  "When an outdated runtime is hidden from the portal, any app that's
  still using that runtime continues to run"
  (configure-language-nodejs, read 2026-12-15).
- **App settings as one resource, never also in `siteConfig`**: the
  Key Vault page says to "define your app settings as their own
  resource, rather than using a `siteConfig` property in the app
  definition" (app-service-key-vault-references, read 2026-12-15), and
  a second home would have each deploy write the list twice.
- **`SCM_DO_BUILD_DURING_DEPLOYMENT: 'false'`** states the zip
  default: "By default, the deployment engine assumes that a ZIP
  package is ready to run as-is and doesn't run any build automation"
  (deploy-zip, read 2026-12-15). The build happens in the pipeline, and
  the zip holds the output with its packages.

## The code deploy

Infrastructure and code deploy apart: the template above by
`az deployment group create`, the app's files by a pipeline that holds
no secret.

- **The pipeline signs in by OIDC as a user-assigned identity** with a
  federated credential, holding Website Contributor on its own site
  and nothing wider. Learn's grant is scoped the same way: `--role
  "Website Contributor"` with the site's own resource ID as `--scope`
  (deploy-github-actions, read 2026-12-15). The identity, its federated
  credential and the grant are `access`'s.
- **`az webapp deploy` works with both policies off**: "In Azure CLI
  2.48.1 or higher, the following commands fall back to Microsoft
  Entra authentication", `az webapp deploy` among them
  (configure-basic-auth-disable, read 2026-12-15), and one client's
  pipeline ran it so (observed 2026-11-13, Linux Node 24). For a
  GitHub Actions workflow the same page says "If the existing GitHub
  Actions deployment is manually configured, try using a service
  principal or OpenID Connect instead", and "For new GitHub Actions
  workflows, use the **User-assigned identity** option". Learn's own
  OIDC workflow uses `azure/login@v2` then `azure/webapps-deploy@v3`
  (deploy-github-actions, read 2026-12-15); that action was not run
  here.

```bash
az webapp deploy -g <resource-group> -n <app> --src-path app.zip --type zip
```

"This command restarts the app after deploying the ZIP package", and
the zip holds the app's files at its top level: "don't include the
root directory" (deploy-zip, read 2026-12-15). On a Node site the
platform still unpacks a module archive at each start, which reads in
the console as a stale build: `log-analytics`' App Service reference
has that reading.

## A first deploy that reports a failure

- **`Site failed to start` can be false.** `az webapp deploy` polled
  `Starting the site…` for about 10 minutes, then printed `Site failed
  to start`, while the log stream showed the app started: the
  container status still held `ContainerStartupFailure` from restarts
  made before the app had any code. A rerun against the running app
  passed (observed 2026-11-13, Linux Node 24). So ask the app before
  believing the command: its health path, over HTTPS. The polling is
  `--track-status`, on by default (its `-h`, azure-cli 2.90.0); a
  deploy with it off was not tried.
- **An app that refuses to start reads as a health check that never
  passes** (observed 2026-11-13, Linux Node 24): read the log stream
  for the app's own message before the platform's.
- **The platform waits 230 seconds for a start**:
  `WEBSITES_CONTAINER_START_TIME_LIMIT` is the "Amount of time (in
  seconds) that the platform waits for a container to become ready on
  startup", for "both code-based and container-based apps on App
  Service for Linux", and "The default value is `230`", settable from
  10 to 1800 (reference-app-settings, read 2026-12-15).

## A setting the portal owns

A template is the whole of each resource it declares, so the next
deploy removes an app setting someone added in the portal and resets
one they changed, and exits 0. Azure Functions' page says it of the
same resource type: "Because these APIs replace the existing
application settings, you must include all existing settings when
adding or modifying settings using REST APIs or ARM templates"
([functions-app-settings](https://learn.microsoft.com/azure/azure-functions/functions-app-settings),
read 2026-12-15). **What-if will not warn**: Resource Manager's read of
a site leaves app settings out, so a setting the template adds or
drops goes unlisted (observed 2026-10-25, azure-cli 2.90.0).

Where a value must stay the portal's, read it from the live app before
each deploy and write it back (observed 2026-12-03, one client's app).
The value joins the one `appsettings` resource of the template above,
never a second template's: the PUT is the whole list, so each of two
would remove the other's settings at its deploy. In that template, add
the parameter and the last line of the resource:

```bicep
@description('A setting someone edits in the portal: read from the live app before each deploy, never kept in the repo.')
@secure()
param portalOwnedValue string

// The template's own appsettings resource, with one name more.
resource appSettings 'Microsoft.Web/sites/config@2024-04-01' = {
  parent: site
  name: 'appsettings'
  properties: {
    SCM_DO_BUILD_DURING_DEPLOYMENT: 'false'
    EXAMPLE_SECRET: '@Microsoft.KeyVault(VaultName=${vaultName};SecretName=example-secret)'
    PORTAL_OWNED_SETTING: portalOwnedValue
  }
}
```

The parameter file beside it, with the template saved as `main.bicep`:

```bicep
using './main.bicep'

param planName = '<plan>'
param siteName = '<app>'
param appIdentityName = '<identity>'
param vaultName = '<vault>'
param portalOwnedValue = readEnvironmentVariable('PORTAL_OWNED_SETTING')
```

1. **Read the one value, into the variable, printing nothing**:

   ```bash
   MSYS2_ARG_CONV_EXCL='/subscriptions' az rest --method post --url "<site id>/config/appsettings/list?api-version=2024-04-01" --query "properties.PORTAL_OWNED_SETTING" -o tsv
   ```

   From Git Bash, a site ID opening `/subscriptions/` is rewritten
   into a path under the Git install unless `MSYS2_ARG_CONV_EXCL` names
   it, as `access` says for a resource ID; PowerShell needs no prefix.

   Assign that command's output to a variable, never the screen:
   `$env:PORTAL_OWNED_SETTING = az rest …` in PowerShell; in Bash,
   `value="$(MSYS2_ARG_CONV_EXCL='/subscriptions' az rest …)" || exit 1`,
   exported only after step 2.
   **Never `export PORTAL_OWNED_SETTING="$(az rest …)"`**: `export`
   returns 0 whatever `az` did, so a script under `set -e` runs on past
   the failure (observed 2026-12-15, GNU bash 5.3.20). The call
   returns every setting's value, so always pass the `--query`, and
   never run it bare into a transcript. A URL with no host is taken as
   a resource ID on the current cloud's Resource Manager endpoint (its
   `-h`, azure-cli 2.90.0). It needs
   `Microsoft.Web/sites/config/list/Action`, "List Web App's security
   sensitive settings, such as publishing credentials, app settings and
   connection strings"
   ([permissions/web-and-mobile](https://learn.microsoft.com/azure/role-based-access-control/permissions/web-and-mobile),
   read 2026-12-15), which Reader lacks; `access` lists who holds it.
2. **Stop on an empty answer**: the name is wrong, or the setting is
   gone, and a deploy would write it empty. In Bash,
   `[ -n "$value" ] || exit 1`, then
   `export PORTAL_OWNED_SETTING="$value"`. An app not made yet has
   nothing to read: for its first deploy, set the variable by hand.
3. **Deploy with the parameter file**, `--parameters
   main.bicepparam`.

**`readEnvironmentVariable()` takes no default here, on purpose.** With
the variable unset the build fails before anything deploys: `Error
BCP427: Environment variable "PORTAL_OWNED_SETTING" does not exist and
there's no default value set.` (observed 2026-12-15, Bicep CLI 0.49.2).
Learn's diagnostics table gives that message the same code
([bicep-core-diagnostics](https://learn.microsoft.com/azure/azure-resource-manager/bicep/bicep-core-diagnostics),
read 2026-12-15). A default would turn a forgotten read into a deploy
that overwrites the value.

**The built parameters hold the value in clear**: `az bicep
build-params` printed it into its JSON (observed 2026-12-15, Bicep CLI 0.49.2),
so build to no file. `@secure()` keeps it out of the deployment's
history.

The list call's page shows `2026-09-01` as its latest API version
([list-application-settings](https://learn.microsoft.com/rest/api/appservice/web-apps/list-application-settings),
read 2026-12-15); `2024-04-01` is the one that client's deploy ran.
