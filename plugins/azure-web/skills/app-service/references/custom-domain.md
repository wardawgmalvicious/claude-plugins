# A custom domain and its free managed certificate, from Bicep

Read from `SKILL.md` § 5. What DNS and the plan must hold first, the
three-valued parameter that issues the certificate once and keeps it
after, the Bicep, and what each mode costs.

Pages behind the cited lines, read 2026-12-15:
[configure-ssl-certificate](https://learn.microsoft.com/azure/app-service/configure-ssl-certificate),
[app-service-web-tutorial-custom-domain](https://learn.microsoft.com/azure/app-service/app-service-web-tutorial-custom-domain),
[app-service-managed-certificate-changes-july-2025](https://learn.microsoft.com/azure/app-service/app-service-managed-certificate-changes-july-2025)
and the template reference for
[hostNameBindings](https://learn.microsoft.com/azure/templates/microsoft.web/sites/hostnamebindings),
[certificates](https://learn.microsoft.com/azure/templates/microsoft.web/certificates)
and [sites](https://learn.microsoft.com/azure/templates/microsoft.web/sites).

**The bind, certificate, bind-again order is on no Learn page read**:
the certificate pages describe the portal, the template reference lists
properties, and the one managed-certificate quickstart it links declares
a certificate and no binding (read 2026-12-15). The order below is one
client's template, on two apps (observed 2026-11-13 and 2026-11-19, Bicep CLI 0.48.1).
**This file's spelling of it has compiled and linted clean and has
deployed nowhere** (observed 2026-12-15, Bicep CLI 0.49.2): read the
first what-if of each mode before trusting it.

## What must hold first

- **The plan is Basic or higher.** "The app's App Service plan must be
  in the Basic, Standard, Premium, or Isolated tier"
  (configure-ssl-certificate § Prerequisites, read 2026-12-15); Shared
  takes a custom domain and no certificate.
- **The domain is mapped to the app before the certificate exists**:
  for a free certificate, "Map the domain where you want the
  certificate to App Service" (the same section). That is why the
  first bind carries no TLS.
- **A subdomain's CNAME points straight at the app**: it "Must have a
  CNAME record mapped directly to `<app-name>.azurewebsites.net` or
  trafficmanager.net. Mapping to an intermediate CNAME value blocks
  certificate issuance and renewal" (configure-ssl-certificate
  § "Create a free managed certificate", read 2026-12-15). So a CNAME
  to a name that is itself a CNAME, a proxy's or a CDN's, breaks the
  renewal months after the issue worked. A root domain takes an A
  record to the app's IP address instead.
- **A TXT record proves the domain is yours**: `asuid.<subdomain>`,
  as `asuid.www`, holding the app's domain verification ID, or `asuid`
  for a root domain (app-service-web-tutorial-custom-domain § "Create
  the DNS records", read 2026-12-15). The ID is the site's
  `customDomainVerificationId`, "Unique identifier that verifies the
  custom domains assigned to the app. Customer will add this id to a
  txt record for verification" (sites template reference, read
  2026-12-15), so a template can output it beside `defaultHostName`
  for whoever edits DNS.
- **The hostname resolves in public DNS.** Since 2025-07-28 the
  certificate is validated by an HTTP token for subdomains too:
  "DigiCert must reach
  `https://<hostname>/.well-known/pki-validation/fileauth.txt`", a
  token App Service places itself. Since November 2025 its front ends
  answer that request even where the site blocks public access, by IP
  restriction, private endpoint or App Service Authentication, but "a
  public DNS record is still required": a custom domain on private DNS
  gets no certificate. A site behind Traffic Manager as a nested or
  external endpoint gets none either
  (app-service-managed-certificate-changes-july-2025, read
  2026-12-15).
- **A CAA record, where the domain has one, allows DigiCert**: "you
  must explicitly allow DigiCert as a certificate issuer by creating a
  DNS Certification Authority Authorization with the value `0 issue
  digicert.com`" (configure-ssl-certificate, read 2026-12-15).
- **The free certificate's limits**: no wildcard, not exportable, no
  private DNS, not in an App Service Environment, a domain of at most
  64 characters, and one managed certificate per custom domain (the
  same page, read 2026-12-15).

## Three modes, one parameter

| `customDomainMode` | When | Declares |
| --- | --- | --- |
| `none` | until DNS holds the CNAME and the TXT record | nothing |
| `issue` | once, the first deploy after DNS is right | the hostname bound without TLS, the certificate, then the hostname bound again `SniEnabled` with its thumbprint |
| `keep` | every deploy after | the certificate read as `existing`, and the hostname bound once with its thumbprint |

**`issue` runs once, and the hostname has no TLS for a few minutes
while it does** (observed 2026-11-13, Bicep CLI 0.48.1): between the
first bind and the last, HTTPS to the custom name fails its
certificate check, so run it before the name carries traffic.

**`keep` never redeploys the certificate.** App Service renews it and
moves the bindings itself: the certificate "is automatically renewed,
as long as the prerequisites that you set up stay the same. All the
associated bindings are updated with the renewed certificate"
(configure-ssl-certificate, read 2026-12-15). "Certificate renewals
change both public and private key parts" (the same page), so the
thumbprint is read from the live certificate at each deploy and kept
in no parameter file.

**A `hostNameBindings` PUT is the whole binding**, so one with
`sslState: 'Disabled'` replaces an SNI binding and takes the
certificate off the hostname: a second `issue` run does that for its
minutes, and a template that always declared the plain binding would
do it on every deploy. In `keep`, what-if showed both apps' bindings
unchanged, and the first `keep` deploy left both `SniEnabled`
(observed 2026-11-19, Bicep CLI 0.48.1).

**Going back to `none` removes nothing**: it declares no binding, and
an incremental deploy leaves a resource the template stops declaring.

## The Bicep

The binding is a module, so each bind is a nested deployment of its
own and `issue` can put one hostname twice in a run. Resource-group
scope, in the plan's resource group. `hostname-binding.bicep`:

```bicep
@description('The web app the hostname binds to.')
param siteName string

@description('The custom hostname, as DNS serves it.')
param hostname string

@description('Disabled for the first bind, SniEnabled once a certificate exists.')
@allowed(['Disabled', 'SniEnabled'])
param sslState string

@description('The certificate thumbprint; empty with Disabled.')
param thumbprint string = ''

resource site 'Microsoft.Web/sites@2024-04-01' existing = {
  name: siteName
}

// A PUT is the whole binding: this one replaces whatever the hostname held.
resource binding 'Microsoft.Web/sites/hostNameBindings@2024-04-01' = {
  parent: site
  name: hostname
  properties: {
    siteName: siteName
    hostNameType: 'Verified'
    sslState: sslState
    thumbprint: sslState == 'SniEnabled' ? thumbprint : null
  }
}
```

And the file that calls it:

```bicep
@description('none: no custom hostname yet. issue: the first bind and the certificate, run once. keep: every deploy after.')
@allowed(['none', 'issue', 'keep'])
param customDomainMode string = 'none'

@description('The custom hostname, such as app.contoso.com; unused with none.')
param customHostname string = ''

param siteName string
param planName string
param location string = resourceGroup().location

var certificateName = 'cert-${replace(customHostname, '.', '-')}'

resource plan 'Microsoft.Web/serverfarms@2024-04-01' existing = {
  name: planName
}

// issue, step 1: bind the hostname with no TLS, since the certificate needs the binding.
module bindFirst 'hostname-binding.bicep' = if (customDomainMode == 'issue') {
  name: 'hostname-bind-first'
  params: {
    siteName: siteName
    hostname: customHostname
    sslState: 'Disabled'
  }
}

// issue, step 2: the free managed certificate, in the plan's resource group and region.
resource certificate 'Microsoft.Web/certificates@2024-04-01' = if (customDomainMode == 'issue') {
  name: certificateName
  location: location
  dependsOn: [
    bindFirst
  ]
  properties: {
    serverFarmId: plan.id
    canonicalName: customHostname
  }
}

// issue, step 3: bind again, now with the certificate's thumbprint.
module bindSni 'hostname-binding.bicep' = if (customDomainMode == 'issue') {
  name: 'hostname-bind-sni'
  params: {
    siteName: siteName
    hostname: customHostname
    sslState: 'SniEnabled'
    thumbprint: certificate!.properties.thumbprint
  }
}

// keep: never redeploy the certificate; read the one App Service renews.
resource issuedCertificate 'Microsoft.Web/certificates@2024-04-01' existing = if (customDomainMode == 'keep') {
  name: certificateName
}

module bindKeep 'hostname-binding.bicep' = if (customDomainMode == 'keep') {
  name: 'hostname-bind-keep'
  params: {
    siteName: siteName
    hostname: customHostname
    sslState: 'SniEnabled'
    thumbprint: issuedCertificate!.properties.thumbprint
  }
}
```

`canonicalName` is the "CNAME of the certificate to be issued via free
certificate" and `serverFarmId` the "Resource ID of the associated App
Service plan"; a binding's `sslState` takes `Disabled`, `SniEnabled`
or `IpBasedEnabled`, and its `hostNameType` `Verified` or `Managed`
(the two template reference pages, read 2026-12-15, which list
`2025-03-01` as the latest API version).

## Checking it

```bash
az resource show -g <resource-group> -n <app> --resource-type Microsoft.Web/sites --query "properties.hostNameSslStates[].{name:name, ssl:sslState, thumbprint:thumbprint}" -o table
az deployment group what-if -g <resource-group> --template-file <file>.bicep --parameters <file>.bicepparam
```

The first reads each hostname's binding through Resource Manager, the
read `access` gives for a site, since `az webapp show` fetches a
credential a Reader is refused. In `keep`, a what-if that lists the
binding as a change is the thing to stop on: an `sslState` going to
`Disabled`, or a thumbprint that is not the live certificate's. The
`hostNameSslStates` path is the site's own property, not run against
an app in this drill (2026-12-15).

**A certificate that stops renewing** is usually a requirement above
that stopped holding, the CNAME gaining a hop or a CAA record
appearing: the certificate renews only "as long as the prerequisites
that you set up stay the same". Learn gives no renewal lead time for
the free certificate; a certificate under an unsupported configuration
stays "valid until expiration (up to six months)" and then lapses
(app-service-managed-certificate-changes-july-2025, read 2026-12-15).
