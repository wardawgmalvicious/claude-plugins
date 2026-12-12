# Policy in Bicep, at subscription scope

One file that defines a rule, groups it into an initiative and assigns
it, for a tenant whose policy lives in one subscription.

## What was and was not run

The skeleton below compiles with no warning (observed 2026-12-11, Bicep
CLI 0.49.2). It was not deployed. Its parts stand on different ground:

- **The resource types and `targetScope`** are Learn's:
  `policyDefinitions`, `policySetDefinitions` and `policyAssignments`
  deploy at subscription level, and its own example writes a
  `policyRule` as a Bicep object with `@2025-03-01` (Learn,
  `azure-resource-manager/bicep/deploy-to-subscription` § "Azure
  Policy", read 2026-12-11).
- **The rule's shape and the `map()` array** are what one client
  tenant's naming initiative deployed (observed 2026-12-11, Bicep CLI
  0.48.1, az 2.90.0).
- **The rest is assembled from the property pages** the skill's steps
  cite. So its first deploy is its test, at `Audit`.

## The skeleton

```bicep
targetScope = 'subscription'

// One entry per resource type the convention covers. Kinds that share a
// resource type share an entry, with a pattern each.
var types = [
  {
    id: 'rg'
    resourceType: 'Microsoft.Resources/subscriptions/resourceGroups'
    allowed: ['rg-*']
    excluded: ['NetworkWatcherRG']
  }
  {
    id: 'site'
    resourceType: 'Microsoft.Web/sites'
    allowed: ['app-*', 'func-*']
    excluded: []
  }
]

var effects = ['Audit', 'Deny', 'Disabled']

resource nameRule 'Microsoft.Authorization/policyDefinitions@2025-03-01' = {
  name: 'name-matches-pattern'
  properties: {
    policyType: 'Custom'
    mode: 'All'
    displayName: 'A resource name matches an allowed pattern'
    parameters: {
      effect: { type: 'String', allowedValues: effects, defaultValue: 'Audit' }
      resourceType: { type: 'String' }
      allowedPatterns: { type: 'Array' }
      excludedPatterns: { type: 'Array', defaultValue: [] }
    }
    policyRule: {
      if: {
        allOf: [
          { field: 'type', equals: '[parameters(\'resourceType\')]' }
          {
            count: {
              value: '[parameters(\'allowedPatterns\')]'
              name: 'pattern'
              where: { field: 'name', like: '[current(\'pattern\')]' }
            }
            equals: 0
          }
          {
            count: {
              value: '[parameters(\'excludedPatterns\')]'
              name: 'excluded'
              where: { field: 'name', like: '[current(\'excluded\')]' }
            }
            equals: 0
          }
        ]
      }
      then: { effect: '[parameters(\'effect\')]' }
    }
  }
}

resource naming 'Microsoft.Authorization/policySetDefinitions@2025-03-01' = {
  name: 'naming-convention'
  properties: {
    policyType: 'Custom'
    displayName: 'Naming convention'
    parameters: {
      effect_rg: { type: 'String', allowedValues: effects, defaultValue: 'Audit' }
      effect_site: { type: 'String', allowedValues: effects, defaultValue: 'Audit' }
    }
    // map(), not a for loop: see "Bracket strings" below.
    policyDefinitions: map(types, t => {
      policyDefinitionId: nameRule.id
      policyDefinitionReferenceId: t.id
      parameters: {
        effect: { value: '[parameters(\'effect_${t.id}\')]' }
        resourceType: { value: t.resourceType }
        allowedPatterns: { value: t.allowed }
        excludedPatterns: { value: t.excluded }
      }
    })
  }
}

resource assignment 'Microsoft.Authorization/policyAssignments@2025-03-01' = {
  name: 'naming-convention'
  properties: {
    displayName: 'Naming convention'
    policyDefinitionId: naming.id
    enforcementMode: 'Default'
    parameters: {
      effect_rg: { value: 'Audit' }
      effect_site: { value: 'Audit' }
    }
    nonComplianceMessages: [
      { message: 'The name does not follow the naming convention.' }
      { message: 'A resource group is named rg-<workload>-<env>.', policyDefinitionReferenceId: 'rg' }
    ]
  }
}
```

**Moving a type to Deny is one value**: `effect_rg: { value: 'Deny' }`
in the assignment, in the case `allowedValues` spells it, after the
checks the skill's step for it lists.

**Adding a type is an entry in `types`, an initiative parameter and an
assignment value.** The initiative parameter carries a `defaultValue`,
which an assigned initiative's new parameter needs.

## Bracket strings

A policy rule and an initiative hold text such as
`[parameters('effect')]` that the Policy service resolves later.
Resource Manager must store it, not evaluate it as a template
expression.

**A literal is safe outside a loop.** Bicep compiles
`'[parameters(\'effect\')]'` to `"[[parameters('effect')]"` (observed
2026-12-11, Bicep CLI 0.49.2), the escape Learn gives for a string that
starts with a bracket and is not an expression: "add an extra bracket to
start the string with `[[`" (Learn,
`azure-resource-manager/templates/template-expressions` § "Escape
characters", read 2026-12-11). A rule whose bracket strings were
literals, as above, deployed
(observed 2026-12-11, Bicep CLI 0.48.1, az 2.90.0).

**An interpolated one inside a `for` loop fails at deploy, after a
clean what-if.** Written as

```bicep
policyDefinitions: [for t in types: {
  policyDefinitionId: nameRule.id
  policyDefinitionReferenceId: t.id
  parameters: { effect: { value: '[parameters(\'effect_${t.id}\')]' } }
}]
```

it compiles to a property `copy` whose `input` holds
`[format('[parameters(''effect_{0}'')]', …)]`
(observed 2026-12-11, Bicep CLI 0.49.2). The deploy read the formatted
result as an expression of its own and failed `InvalidTemplate`, "The
template parameter '<name>' is not found", with the definition declared
before it already created
(observed 2026-12-11, Bicep CLI 0.48.1, az 2.90.0).

**`map()` builds the same array in one expression**, and that deployed
(same run). It compiles to a single
`[map(variables('types'), lambda('t', createObject(…)))]`.

**Not settled**: a literal bracket string inside a `for` loop, which
compiles to `[[` in the copy's input, was never deployed. Learn's
nearest text is the same section's "In resource definition,
double-escape values within an expression" and "With languageVersion
2.0, double-escape is no longer needed"; it describes no loop's second
evaluation. That sentence is no way out: under `languageVersion` 2.0
the loop's interpolated value compiles to the same `format(...)`
(observed 2026-12-11, Bicep CLI 0.49.2),
and whether Resource Manager evaluates it a second time there is
untested too. So any bracket string a loop or an interpolation builds
is proven by a deploy, never by a what-if.

## Deploying

```bash
az deployment sub what-if --subscription <subscription-id> --location <region> --template-file <file>.bicep
az deployment sub create --subscription <subscription-id> --name <deployment-name> --location <region> --template-file <file>.bicep
```

- **`--location` is required and stores the deployment's record**, not
  the policy: a subscription-level deployment "must provide a location",
  and "for each deployment name, the location is immutable", a second
  location failing `InvalidDeploymentLocation` (the
  subscription-deployments page above, § "Deployment location and
  name").
- **A failed deploy can leave the definition created** and the
  initiative not, as the loop failure did: read what exists before the
  rerun.
- **The deployer needs policy writes and deployment writes together**:
  the skill's step 1 names the role.
- **The three deploy in order**: the compiled template gives the
  initiative a `dependsOn` on the definition and the assignment one on
  the initiative, from `nameRule.id` and `naming.id` (observed
  2026-12-11, Bicep CLI 0.49.2).

## A definition in a management group

Not drilled in Bicep. The rule that decides it: a definition saved in a
subscription can be assigned only inside it, and one several
subscriptions share is saved in a management group containing each
(Learn, `governance/policy/concepts/definition-structure-basics`
§ "Definition location", read 2026-12-11).
