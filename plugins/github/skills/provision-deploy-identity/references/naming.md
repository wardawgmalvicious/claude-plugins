# Naming Azure resources and Entra objects

The names a skill proposes for a new resource or Entra object, in its
plan, before anything is made.

## Before any name

1. **An existing object keeps its name.** Most Azure resource names
   "can't be changed after creation" (Learn, CAF `resource-naming`,
   read 2026-11-17), and an existing object's name is its tenant's
   choice, not a plan's. A rename the user asks for is § "Renaming".
2. **The tenant's own pattern wins** for a new object of a type where
   one shows (the user's word, 2026-11-17). List the type's existing
   names first; where most follow one pattern, propose that one and say
   so in the plan. This file's pattern is the default where none shows.
3. **Check that the name is free.** Entra accepts two app registrations
   with one name (Learn, `quickstart-register-app`, read 2026-11-17),
   and `az ad group create` without `--force` updates a group with the
   same display name and mail nickname instead of creating one
   (`cli/azure/ad/group`, read 2026-11-17).

```bash
az ad group list --display-name <prefix> --query "[].displayName" -o tsv   # a prefix narrows a large tenant
az ad app list --all --query "[].displayName" -o tsv                       # without --all or a filter, the first 100
az ad app list --filter "displayName eq '<name>'" --query "[].appId" -o tsv   # anything printed: the name is taken; --display-name matches a prefix
az identity list --query "[].name" -o tsv
az group list --query "[].name" -o tsv
az resource list --resource-type <namespace>/<type> --query "[].name" -o tsv
```

`az ad app list` and `az ad sp list` return only the first 100 unless
given a filter or `--all` (`cli/azure/ad/app` and `cli/azure/ad/sp`,
read 2026-11-17). **What these print is the tenant's**: it stays in the
conversation, never in a file outside the tenant's own repo.

## The patterns

| Object | Pattern | Example |
| --- | --- | --- |
| Azure resource | `<abbr>-<workload>[-<component>]-<env>[-<region>][-<###>]` | `rg-billing-prod` |
| A type that refuses hyphens | `<abbr><workload><env>[<###>]` | `stbillingprod001` |
| Managed identity | `id-<workload>-<purpose>-<env>` | `id-billing-deploy-prod` |
| App registration | `app-<workload>-<purpose>[-<env>]` | `app-billing-deploy-prod` |
| Federated credential | `github-<repo>-<env>` | `github-billing-prod` |
| Security group | `<Product>-<Audience>-<Role>` | `Billing-Finance-Readers` |

A deploy identity's `<workload>` is the repo's name and its `<purpose>`
`deploy`, so `id-<repo>-deploy-<env>` and `app-<repo>-deploy-<env>`.

### Azure resources

- **CAF's components, in CAF's order**: resource type, workload,
  environment, region and instance, the type an abbreviation from its
  table (Learn, CAF `resource-naming` and `resource-abbreviations`, read
  2026-11-17): `rg` a resource group, `id` a user-assigned managed
  identity, `kv` a key vault, `st` a storage account, `app` a web app,
  `func` a function app. CAF says every organization tailors its own;
  the lines below are this file's tailoring.
- **Lowercase, a hyphen between components.**
- **A region only where the workload spans regions**, or a global name
  needs it to be unique, and an instance number only where two would
  otherwise share a name. CAF's own managed identity example carries
  both, `id-<app or service name>-<environment>-<region name>-<###>`.
- **A type that refuses hyphens drops them and keeps the order**, as
  CAF's storage account and container registry examples do. Each type's
  length, scope and characters are Learn's `resource-name-rules`.
- **No personal, sensitive or confidential information** in a name or a
  tag: CAF's page says that data "isn't considered customer data".

### Entra objects

- **CAF names none of them**: its table lists Resource Manager types, and
  an app registration, a service principal and a group are not one
  (Learn, CAF `resource-abbreviations`, read 2026-11-17). No Learn page
  found gives a standard for app names; for groups, pages give examples
  (below), not a standard (searched 2026-11-17).
- **An app registration** is lowercase kebab, `<env>` dropped for an app
  not made per environment. CAF's `app` is a web app's abbreviation; the
  two never share a list, so the overlap stands. Its users can see the
  name, and it "can change at any time" (`quickstart-register-app`).
- **Its service principal takes the app's name** and followed a rename
  of it (observed 2026-11-17, a client tenant). Graph lets its
  `displayName` be set on its own, but its properties resync from the
  app (Learn, `graph/api/serviceprincipal-update`, read 2026-11-17), so
  a plan proposes none.
- **A federated credential's subject carries the binding**, so its name
  only tells one identity's credentials apart. It is 3 to 120
  characters, alphanumeric, dash or underscore, the first alphanumeric,
  and "immutable once created" (Learn,
  `workload-identity-federation-create-trust`, read 2026-11-17).
- **A managed identity is an Azure resource**, named by the first table;
  `<purpose>` is this file's component, such as `deploy`.
- **A security group is hyphenated PascalCase**, as CAF's examples are,
  `Finance-Readers`, `Subscription-Owners`, `AI-Developer-Dev` (Learn,
  CAF `ready/azure-setup-guide/manage-access`, read 2026-11-17), and as
  one client tenant's most consistent groups were (2026-11-17); it is
  the type a tenant's own pattern most often outranks. Learn gives a group one
  function and recommends "a security-group naming convention that makes
  the purpose clear", such as `Secure_access_finance_apps` (Learn,
  `entra/architecture/4-secure-access-groups`, read 2026-11-17).

### Environment tokens

`dev`, `test`, `prod` and `sbx`, so a GitHub environment named
`production` is `prod` in a name (the user's word, 2026-11-17). CAF's
examples are `prod`, `dev`, `qa`, `stage` and `test` (`resource-naming`).
An existing resource named `-prd` keeps it.

### Names nobody here chooses

- **Vendor and gallery apps**, and Microsoft's own, keep theirs.
- **A Fabric workspace identity** is always named for its workspace, and
  its app registration takes no change: "No modifications should be made
  there, as this will cause the workspace identity to stop working"
  (Learn, `fabric/security/workspace-identity`, read 2026-11-17).

## Renaming

- **An app registration's display name**, by `az ad app update --id
  <app-id> --display-name <name>`: its service principal's name
  followed with no update of its own; the app IDs, federated
  credentials, group membership and GitHub environment variables read
  back unchanged; and Fabric's role-assignment listing still showed the
  old name against the same object IDs, a cached copy (observed
  2026-11-17, once, a client tenant).
- **A federated credential is never renamed**, since its name is
  immutable: a new name is a new credential, and the old one is deleted
  once a sign-in through the new one works.

## Enforcement is the tenant's admins'

No hook here checks a name: the plan proposing it is the check (the
user's word, 2026-11-17). A tenant can enforce its own:

- **Azure Policy** matches a resource's `name` field with `match` or
  `like`, under an audit or a deny effect (Learn,
  `governance/policy/samples/pattern-logical-operators` and
  `concepts/definition-structure-policy-rule`, read 2026-11-17). It
  holds a name to a prefix, a suffix or a fixed shape, never a regular
  expression: `like` takes one `*` and
  ignores case, and `match` is case-sensitive, `#` a digit, `?` a
  letter and `.` any character, each one character wide (Learn, the
  policy-rule page § Conditions, read 2026-12-11). Writing one, as a
  definition, an initiative and its assignment, is the `policy` skill's
  where a repo has `azure-core`'s skills.
- **Entra's group naming policy covers Microsoft 365 groups only**, not
  security groups; it needs an Entra ID P1 license for each unique
  member, and Global Administrator and User Administrator are exempt
  (Learn, `entra/identity/users/groups-naming-policy`, read 2026-11-17).
- **Entra resource policy (preview)** evaluates a Graph write before it
  happens, report-only (`doNotEnforce`) or `enforce`. Its built-in
  *Require a department prefix for application names* refuses an app
  whose name lacks an allowed prefix, `403` `DeniedByResourcePolicy`
  (Learn, `entra/id-governance/tenant-governance/resource-policy-concepts`
  and its quickstart and tutorial, read 2026-11-17). An `app-…` name
  then fails: the tenant's prefix is its pattern, which wins.
