# Key Vault references in app settings

Read from `SKILL.md` § 6. The reference's two forms, which identity
resolves it and when, what an unresolved one looks like from inside
the app, and the cache that holds a failure after the fix.

Pages behind the cited lines, read 2026-12-15:
[app-service-key-vault-references](https://learn.microsoft.com/azure/app-service/app-service-key-vault-references)
and
[reference-app-settings](https://learn.microsoft.com/azure/app-service/reference-app-settings).

## The reference

An app setting whose value is a reference; the app reads the secret
under the setting's name, with no code change. "A Key Vault reference
is of the form `@Microsoft.KeyVault({referenceString})`", one of:

```text
@Microsoft.KeyVault(SecretUri=https://<vault>.vault.azure.net/secrets/<secret>)
@Microsoft.KeyVault(VaultName=<vault>;SecretName=<secret>)
```

A version is optional in both, `SecretVersion=<version>` in the
second. With none, "the app uses the latest version that exists in the
key vault".

## Which identity resolves it, and when

- **The identity needs Key Vault Secrets User on the vault**, where
  the vault uses role-based access, or the Get secrets permission
  under an access policy. `access` has the grant and the two
  permission models.
- **A system-assigned identity cannot resolve a reference at
  creation**: "Some apps need to refer to secrets at creation time,
  when a system-assigned identity isn't available yet. In these cases,
  create a user-assigned identity, and give it access to the vault in
  advance". The identity then has to be both assigned to the app and
  named: "setting the `keyVaultReferenceIdentity` property to the
  resource ID of the user-assigned identity", which "applies to all
  Key Vault references for the app". Nobody here ran a creation both
  ways; it is Learn's account, and `access` makes the wider case for a
  user-assigned identity.
- **With a system-assigned identity, order the template**: "Be sure to
  define your app settings as their own resource, rather than using a
  `siteConfig` property in the app definition. The app needs to be
  defined first so that the system-assigned identity is created with
  it and can be used in the access policy".
- **A vault behind a network rule is reached through the app's virtual
  network**, never its outbound addresses: "Vaults shouldn't depend on
  the app's public outbound IP addresses because the origin IP address
  of the secret request could be different". That route was not
  drilled further here.

## An unresolved reference is the app's secret

**The app receives the reference's own text as the value**: "If a
reference isn't resolved properly, the reference string is used
instead. Here's an example, `@Microsoft.KeyVault(...)`. This situation
might cause the application to throw errors, because it's expecting a
secret of a different value". From inside the app that reads as a bad
secret: a sign-in that fails, a connection string that will not parse.

1. **Test the value's start, never print it**: does the setting the
   app read begin `@Microsoft.KeyVault(`? A log line that says yes or
   no is enough, and safe.
2. **Read the status.** In the portal, the setting's Edit dialog
   "shows status information, including any errors. If you don't see
   the status message, it means that the syntax is invalid and not
   recognized as a Key Vault reference". The detector is under
   Diagnose and solve problems, Availability and Performance, Web app
   down: **Key Vault Application Settings Diagnostics**. The app also
   carries `WEBSITE_KEYVAULT_REFERENCES`, "Read-only. Contains
   information (including statuses) for all key vault references that
   are currently configured in the app" (reference-app-settings, read
   2026-12-15). The detector and that setting were not tried here.
3. **Fix the cause**: "commonly due to a misconfiguration of the Key
   Vault access policy. However, the reason could also be that a
   secret no longer exists, or the reference contains a syntax error".
4. **Then refresh**, below: the fix alone may not show.

## The cache holds a failure

"App Service caches the values of the Key Vault references and
refetches them every 24 hours. Any configuration change to the app
causes an app restart and an immediate refetch of all referenced
secrets."

**A reference can still read as failed after its cause is gone.**
Right after the secrets were set and the apps restarted, two apps'
references still read `SecretNotFound` (observed 2026-11-13, Linux Node 24).
The call Learn gives forces a fetch, "an authenticated POST request to
the API endpoint
`https://management.azure.com/[Resource ID]/config/configreferences/appsettings/refresh?api-version=2022-03-01`":

```bash
MSYS2_ARG_CONV_EXCL='/subscriptions' az rest --method post --url "<site id>/config/configreferences/appsettings/refresh?api-version=2022-03-01"
```

The prefix keeps Git Bash from rewriting a site ID that opens
`/subscriptions/`; PowerShell needs none.

It is a write to the app, and was not run in this drill: run it on
the user's word. A rotated secret
reaches the app the same way, within 24 hours unpinned, or at once by
that call.
