# The package, the deploy and the template on Flex Consumption

Read from `SKILL.md` §§ 6 to 8. What the zip holds, how it reaches the
app, why the app stops answering for a while once it has, and what a
Flex Consumption site's template drops that an App Service one carries.

Pages behind the cited lines, read 2026-12-15:
[deployment-zip-push](https://learn.microsoft.com/azure/azure-functions/deployment-zip-push),
[functions-node-upgrade-v4](https://learn.microsoft.com/azure/azure-functions/functions-node-upgrade-v4),
[typescript-build-options](https://learn.microsoft.com/azure/azure-functions/typescript-build-options),
[functions-node-troubleshoot](https://learn.microsoft.com/azure/azure-functions/functions-node-troubleshoot?pivots=nodejs-model-v4),
[flex-consumption-how-to](https://learn.microsoft.com/azure/azure-functions/flex-consumption-how-to),
[flex-consumption-plan](https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan),
[functions-continuous-deployment](https://learn.microsoft.com/azure/azure-functions/functions-continuous-deployment?pivots=flex-consumption-plan),
[flex-consumption-site-updates](https://learn.microsoft.com/azure/azure-functions/flex-consumption-site-updates),
[functions-rollback-deployments](https://learn.microsoft.com/azure/azure-functions/functions-rollback-deployments),
[functions-app-settings](https://learn.microsoft.com/azure/azure-functions/functions-app-settings),
[functions-infrastructure-as-code](https://learn.microsoft.com/azure/azure-functions/functions-infrastructure-as-code?pivots=flex-consumption-plan),
[functions-host-json](https://learn.microsoft.com/azure/azure-functions/functions-host-json),
[configure-monitoring](https://learn.microsoft.com/azure/azure-functions/configure-monitoring),
[app-service-key-vault-references](https://learn.microsoft.com/azure/app-service/app-service-key-vault-references)
and
[deploy-what-if](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if).

## The package

**`host.json` and `package.json` sit at the zip's root.**
deployment-zip-push: "The archive must include the host.json file at
the root of the extracted folder." On the Node.js v4 model, "The only
files that you need at the root of your app are *host.json* and
*package.json*", and the functions are whatever the `main` field of
`package.json` loads, a file or a glob such as `src/functions/*.js`.
The build page says it of a compiled project too: "Ensure a single
`host.json` file is at the root of the deployment package, not nested
in a subfolder." So the zip is made of the folder's contents: one made
of the folder itself has `host.json` a level down.

**The dependencies go in, or the platform installs them.** A package
takes one route:

- **Prebuilt.** The zip carries `node_modules`, and the deploy asks
  for no build. One client's package is `host.json`, `package.json`,
  the code and the `node_modules` of `npm ci --omit=dev` (observed 2026-12-15, one client's Flex Consumption app, Node 22).
  That command is on no Learn page read. Learn's list for a "Cannot
  find module" error has "Check `node_modules` folder exists in
  deployment package", and its build page wants dependencies with
  native binaries "built for Linux x64 architecture".
- **Remote build**, which Learn's own Node.js steps use: "For projects
  with a large number of libraries, package the root of your project
  file and request a remote build", by `--build-remote true` on the
  deploy. The package is then smaller, "because you don't need to
  include `node_modules` or compiled JavaScript files", and of a
  TypeScript project "The platform installs both `dependencies` and
  `devDependencies`". The build "has timeout limits".

**No backslash in an entry name.** Of one folder, Windows PowerShell
5.1's `Compress-Archive` wrote the entry `src\functions\a.js`, and
PowerShell 7's wrote `src/functions/a.js` (observed 2026-12-15, Windows PowerShell 5.1.26100 and PowerShell 7.7.1).
What the Linux host makes of the first is on no page read, and the
client whose deploy script refuses such a zip has seen no failure from
one (observed 2026-12-15, one client's Flex Consumption app, Node 22).
The check is cheap, and it catches a `host.json` that is not at the
root in the same pass:

```powershell
param([Parameter(Mandatory)][string]$Path)

Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path $Path).Path)
try { $names = @($zip.Entries.FullName) } finally { $zip.Dispose() }

$bad = @($names | Where-Object { $_.Contains('\') })
if ($bad) { throw "backslash in $($bad.Count) entry name(s), first: $($bad[0])" }
foreach ($need in 'host.json', 'package.json') {
    if ($names -cnotcontains $need) { throw "$need is not at the zip's root" }
}
"ok: $($names.Count) entries"
```

Run as a script over those two zips, it answered `ok: 3 entries` for
PowerShell 7's and threw `backslash in 1 entry name(s), first:
src\functions\a.js` for 5.1's (observed 2026-12-15, PowerShell 7.7.1).
`Compress-Archive -Path <folder>/* -DestinationPath <package>.zip`
under PowerShell 7 made the zip that passed.

## The deploy

```bash
az functionapp deployment source config-zip --src <package>.zip --name <app> --resource-group <resource-group>
```

Learn's command, a write to the app, and not run in this drill: its
flags are from `-h` (observed 2026-12-15, azure-cli 2.90.0). Learn's
Node.js steps add `--build-remote true`; a prebuilt package leaves it
off, as one client's deploy does (observed 2026-12-15, one client's Flex Consumption app, Node 22).
`--timeout` is the seconds the command waits on the deployment's
status.

- **The zip goes to the app's `scm` host, and the storage container is
  where it ends up**: "For Flex Consumption, these clients send the
  package to `/api/publish` on the app's `scm` host." and "The
  deployment service stores the processed package in the configured
  deployment container; directly uploading a package to this container
  doesn't deploy it." A runner that cannot reach the `scm` host cannot
  deploy this way.
- **It runs from that package**: "Don't set the
  `WEBSITE_RUN_FROM_PACKAGE` app setting."
- **No publishing credential is involved**: "SCM basic authentication
  doesn't apply to Flex Consumption package deployments. By default,
  Azure Pipelines uses a Microsoft Entra bearer token from its required
  Azure service connection; workload identity federation is
  recommended. For GitHub Actions, use the recommended OpenID Connect
  (OIDC) authentication." So basic publishing credentials turned off
  should not stop this deploy; no run with them off has been made.
- **The page names no role for the identity that pushes.** Its
  pivot for the other plans has the portal grant a new identity
  Website Contributor; the Flex pivot says nothing. `access` has which
  role holds each `Microsoft.Web/sites` action, and the role the app's
  own identity needs on the deployment container.
- **There is no history to roll back to**: "Each deployment overwrites
  the current package, and the deployment container doesn't provide
  deployment history." Learn's rollback is the pipeline run again at a
  known good commit: "Your Git history and CI/CD process provide the
  only way to track code deployments at a given point in time."
- **A failed deploy has a portal view**: "Open your Flex Consumption
  app, select **Diagnose and solve problems**, and search for `Flex
  Consumption Deployment`."

## The site update after it

**A deploy takes the app down, by default.** "A site update occurs
whenever you deploy code, modify application settings, or change other
configuration properties", and the default strategy, `Recreate`,
"Restarts all running instances after updating your app with the
latest changes." Under it, Learn's words: "Your app is unavailable
while instances restart and scale out", "In-progress executions are
terminated immediately", and there is "No completion signal".

One client's app takes up to about two minutes to answer after a
deploy (observed 2026-10-21, one client's Flex Consumption app, Node 22).
What follows from it:

- **A smoke test retries, for minutes, before it fails the run.**
  Learn asks for the test itself: "Add a postdeploy step that calls a
  health check endpoint in your app and verifies a positive response."
  One request made as the deploy returns reads a restart as a bad
  release.
- **A template and then code is two site updates**: "By default, this
  deployment process produces at least two site updates: first when
  settings are applied and then when code is deployed." Learn puts a
  wait between them: "Add steps to deploy the Bicep template
  **before** the code deployment, with a 30-second wait in between.
  Updating app settings through Bicep is asynchronous. The app
  restarts to pick up the new values, and deploying code during the
  restart can fail."
- **A setting changed by hand is one too**: "Changing application
  settings causes your function app to restart by default across all
  hosting plans."
- **A request in flight dies with its instance**, so a long HTTP call
  made during a deploy fails whatever its own deadline.

### Rolling updates

`RollingUpdate` "Provides zero-downtime deployments by draining and
replacing instances in batches. In-progress executions complete
naturally without forced termination." It is opt-in:

```bash
az functionapp update-strategy config set --resource-group <resource-group> --name <app> --type RollingUpdate
```

```bicep
functionAppConfig: {
  siteUpdateStrategy: {
    type: 'RollingUpdate'
  }
}
```

Learn's limits on it:

- "Apps running on one instance experience brief downtime similar to
  recreate, though in-progress executions still complete."
- "Deploying code and configuration changes together triggers multiple
  rolling updates that might overlap."
- "Make sure that your changes work with the previous version during
  the rolling update transition period."
- "There's currently no visibility into how many instances are
  draining, how many batches remain, or current progress percentages."

**The pages disagree on where it stands, and the tools lag them.**

- flex-consumption-site-updates: "You can configure this setting by
  using Azure CLI 2.87.0 or later, Bicep, or ARM templates with API
  version `2023-12-01` or later", and it speaks of "regions where
  rolling updates are generally available" and regions where they "are
  still rolling out". In the second kind a change of strategy "triggers
  a site update that uses the *previous* strategy; the new strategy
  applies starting with the next deployment."
- flex-consumption-plan: "Zero-downtime deployments for code-package
  apps by using rolling updates are currently in public preview."
- flex-consumption-how-to: "Site update strategy configuration is
  currently in public preview and is only available through Bicep or
  ARM templates. You can't configure this setting by using the Azure
  CLI, Azure portal, or Visual Studio Code."
- The CLI command above exists, read from its `-h` (observed 2026-12-15, azure-cli 2.90.0).
- `az bicep build` warns on the property and exits 0: `Warning BCP037:
  The property "siteUpdateStrategy" is not allowed on objects of type
  "FunctionAppConfig"`, at API `2025-03-01` (observed 2026-12-15, Bicep CLI 0.49.2).

Neither route was run against an app here or by the client. Set it on
an app that can be broken first, deploy twice, and watch whether the
second deploy still drops requests.

**There are no slots to swap instead**: "Deployment slots aren't
currently supported." Learn's stand-in for a staging slot is "a
separate Flex Consumption plan app".

## `host.json`: keep every request in Application Insights

"Log sampling may cause some executions to not show up in the
Application Insights monitor blade. To avoid log sampling, add
`excludedTypes: "Request"` to the `samplingSettings` value."

```json
{
  "version": "2.0",
  "logging": {
    "applicationInsights": {
      "samplingSettings": {
        "isEnabled": true,
        "excludedTypes": "Request"
      }
    }
  }
}
```

- **What it does**: "All instances of the specified types are
  transmitted; the types that aren't specified are sampled." The
  setting's default is `null`, so with nothing set a request can be
  sampled away, and a count of requests from the logs reads low.
- **Sampling is per instance**: `maxTelemetryItemsPerSecond` is 20 by
  default, "on each server host", and Flex adds hosts under load.
- **More than one type is a semicolon list**: the monitoring page's
  own sample has `"excludedTypes": "Request;Exception"`.
- One client's `host.json` excludes `Request` (observed 2026-12-15, one client's Flex Consumption app, Node 22).

The queries over those rows are `log-analytics`'.

## The template

### What a Flex Consumption site does not take

"In the Flex Consumption plan, these site properties and application
settings are deprecated and shouldn't be used when creating function
app resources". The rows a template copied from an App Service site, or
from another Functions plan, most often carries:

| Setting or property | Learn's reason |
| --- | --- |
| `properties.alwaysOn` | "Not valid" |
| `properties.ftpsState` | "FTPS not supported" |
| `properties.LinuxFxVersion` | "Replaced by `properties.functionAppConfig.runtime`" |
| `SCM_DO_BUILD_DURING_DEPLOYMENT`, `ENABLE_ORYX_BUILD` | "Replaced by the `remoteBuild` parameter when deploying in Flex Consumption" |
| `WEBSITE_RUN_FROM_PACKAGE` | "Not used for deployments in Flex Consumption" |
| `FUNCTIONS_WORKER_RUNTIME` | "Replaced by `name` in `properties.functionAppConfig.runtime`" |
| `WEBSITE_NODE_DEFAULT_VERSION` | "Replaced by `version` in `properties.functionAppConfig.runtime`" |
| `FUNCTIONS_EXTENSION_VERSION` | "App setting is managed by the platform and shouldn't be set manually." |
| `FUNCTIONS_MAX_HTTP_CONCURRENCY` | "Replaced by scale and concurrency's trigger section" |
| `FUNCTIONS_WORKER_PROCESS_COUNT` | "Setting not valid" |
| `WEBSITE_MAX_DYNAMIC_APPLICATION_SCALE_OUT` | "Replaced by `maximumInstanceCount` in `properties.functionAppConfig.scaleAndConcurrency`" |
| `properties.siteConfig.preWarmedInstanceCount` | "Renamed as `alwaysReadyInstances`" |
| `WEBSITE_CONTENTAZUREFILECONNECTIONSTRING`, `WEBSITE_CONTENTSHARE` | "Replaced by functionAppConfig's deployment section" |
| `properties.vnetRouteAllEnabled`, `WEBSITE_VNET_ROUTE_ALL` | "Not used for networking in Flex Consumption" |

The page's table is longer: read it whole before a first template.
`app-service`'s baseline sets the first four rows, so a Function app's
template is not that one with a `kind` changed. Nothing read says what
the platform does with a deprecated property it is sent: one client's
Flex template still sets `ftpsState` (observed 2026-12-15, one client's Flex Consumption app, Node 22),
which shows only that its deploys go through. The plan page adds two
settings that do nothing: "`WEBSITE_TIME_ZONE` and `TZ` app settings
aren't currently supported".

### `functionAppConfig`

What replaces them, at API `2025-03-01`:

```bicep
resource app 'Microsoft.Web/sites@2025-03-01' = {
  name: appName
  location: location
  kind: 'functionapp,linux'
  properties: {
    serverFarmId: planId
    httpsOnly: true
    functionAppConfig: {
      deployment: {
        storage: {
          type: 'blobContainer'
          value: deploymentContainerUrl
          authentication: {
            type: 'SystemAssignedIdentity'
          }
        }
      }
      runtime: {
        name: 'node'
        version: '22'
      }
      scaleAndConcurrency: {
        instanceMemoryMB: 512
        maximumInstanceCount: 40
        alwaysReady: [
          {
            name: 'http'
            instanceCount: 1
          }
        ]
        triggers: {
          http: {
            perInstanceConcurrency: 4
          }
        }
      }
    }
  }
}
```

**This compiled and was deployed nowhere**: `az bicep build` gave no
diagnostic on these properties (observed 2026-12-15, Bicep CLI 0.49.2).
It is a map of where each value lives, not a site: it has no identity,
no app settings and no plan, and its numbers are placeholders. `access`
has the deployment container's `UserAssignedIdentity` form and the role
behind it. `alwaysReady` and `perInstanceConcurrency` are optional;
leave the second out to keep the default that follows memory.

### App settings sit in the site

**The Functions page and the Key Vault page pull opposite ways.**
functions-infrastructure-as-code: "Always define your application
settings as a `siteConfig/appSettings` collection of the
`Microsoft.Web/sites` resource you're creating, as shown in the
examples in this article. This definition guarantees the settings your
function app needs to run are available on initial startup." The Key
Vault references page, which `app-service` follows: "Be sure to define
your app settings as their own resource, rather than using a
`siteConfig` property in the app definition. The app needs to be
defined first so that the system-assigned identity is created with it
and can be used in the access policy."

The second page's reason is a system-assigned identity that does not
exist until the site does. Where references resolve by a user-assigned
identity granted beforehand, that reason is gone and the Functions
page's stands: put the settings in the site.

**Either way the template is the whole list**: "make sure that you
include all existing settings with the update. You must do this
because the underlying update REST API calls replace the entire
`/config/appsettings` resource. If you remove the existing settings,
your function app won't run." And what-if lists none of a site's app
settings (observed 2026-10-25, azure-cli 2.90.0), so a setting the
template drops goes unshown: compare the names by hand, never the
values.

### What-if noise on an unchanged template

Two kinds are Learn's own. A property the template does not set and
the platform fills in: "Properties can be incorrectly reported as
deleted when they aren't in the Bicep file, but are automatically set
during deployment as default values. This result is considered "noise"
in the what-if response." And a value read from another resource: "The
what-if operation can't resolve the reference function. Every time you
set a property to a template expression that includes the reference
function, what-if reports the property will change."

What one client's Flex template shows on every run, with nothing
changed (observed 2026-10-21, one client's Flex Consumption template):

- `Flow_Type` and `Request_Source` on the Application Insights
  component;
- `deleteRetentionPolicy` on the storage account's blob service;
- the deployment container's encryption scope;
- `siteConfig` defaults on the site, and each site property set from a
  `reference()`.

**Call a line noise only when it is one of the two kinds**: a property
the template never sets, or one whose value comes from `reference()`.
A change to a property the template sets with a literal or a parameter
is a change. Another estate's list will differ: read the first what-if
whole, write its noise down beside the template, and compare later
runs to that.
