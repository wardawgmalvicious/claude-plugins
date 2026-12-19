---
name: policy
description: "Writes, deploys and audits Azure Policy as code: a custom policy definition's rule, an initiative (policySetDefinition), its assignment and its exemptions, from Bicep at subscription scope or az. Covers what a name condition can check (like, match, matchInsensitively), several allowed patterns in one rule by a value count over an array parameter, mode All for resource groups, the template-function error that becomes an implicit deny, one initiative reference per resource type with its own effect parameter so each type moves from Audit to Deny alone, enforcementMode DoNotEnforce, overrides, notScopes, nonComplianceMessages, Waiver and Mitigated exemptions, the names Azure makes itself, when compliance results refresh, az policy state trigger-scan and summarize, listing the assignments a subscription inherits from management groups, and the bracket strings a Bicep loop builds. Not for modify or deployIfNotExists remediation, Kubernetes or Key Vault data modes, or regulatory compliance initiatives."
when_to_use: "Use when asked to write, change, deploy or review an Azure Policy definition, initiative, assignment or exemption; to enforce or audit a naming convention, required tags or allowed locations by policy; to move a policy from Audit to Deny; to run or read a compliance scan; to list which policies apply to a subscription; or when a deploy fails RequestDisallowedByPolicy. Not for who may write policy or a role assignment (access), Entra Conditional Access or resource policy, or a Fabric tenant setting."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Azure Policy: write it, deploy it, read its compliance

Azure Policy kept as code: a custom definition's rule, the initiative
that groups definitions, the assignment that puts one on a scope, and
the exemptions against it, deployed from Bicep at subscription scope
and checked with `az`. The steps run in the order of the work: read
what already applies, decide what a rule can check, write it
audit-only, deploy, scan, and only then move a type to Deny.

**Drilled from Microsoft Learn, local `az` 2.90.0 help and a Bicep CLI
0.49.2 compile on 2026-12-11.** That drill reached no tenant. A line
marked observed comes from one deploy of a naming initiative to a
client tenant with a single subscription, the same day; a line marked
*unverified* says what nobody checked.

Detail lives in `references/`: `rule.md` (conditions and their case
rules, fields, `value` and `count`, the functions a rule may not call,
parameters, effects and their order, the limits), `bicep.md` (a
definition, an initiative and an assignment in one subscription-scope
file, how a bracket string compiles, the deploy) and
`name-convention.md` (a naming convention as an initiative: what a rule
can hold a name to, the names Azure makes itself, what the first scan
should show). Each cites the Learn page behind its claims. Past them,
Learn, by `microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no server,
`curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read
2026-12-11). A live page that contradicts a line here wins: say so, act
on the page, and route the fix by `capture-learning` where installed,
else tell the user, bar a dated measured line that names the page it
overrules and the call that measured it, which a page changed since its
date sends back to re-measure. An observed claim is cited or marked
pending a doc check, and stands, marked observed, only where no page
covers it.

**Not here.** `modify`, `append`, `deployIfNotExists` and
`auditIfNotExists` policies, with the managed identity and remediation
tasks they need. Resource Provider modes, Kubernetes and Key Vault data
among them. Regulatory Compliance initiatives and
`policyDefinitionGroups`. Machine configuration. Definition versions
and enrollments. A deployment at management-group scope: where a
definition may live is cited in §2, its Bicep was not drilled. Who may
write policy, which is `access`' (`references/roles.md` § "Who holds
which write").

## 1. Pin the tenant, then read what already applies

**Pin the tenant before any `az` call**, as `access` says: set
`AZURE_CONFIG_DIR` to the directory kept for that tenant, since unset it
is the shared `~/.azure`, then check `az account show`. Where a
user-scope `CLAUDE.md` names a directory per tenant, take that one.
**Get the subscription confirmed, then name it on every command below
that takes no full resource ID**, by `--subscription
<subscription-id>`: `az account show` gives only the directory's
default, which in a tenant with more than one subscription may be
another, so show the user its `id` and `name` and take the ID they
confirm or give instead, as §1's REST URL needs the ID. `az account
set` would move the default for every session sharing that directory.

**List every assignment that reaches the subscription, inherited ones
included, before writing one.** An assignment applies to "all resources
at that scope and below" (Learn, `concepts/definition-structure-basics`,
read 2026-12-11), so a management group's reach each subscription under
it, and each is evaluated on its own: the net result is "cumulative most
restrictive" (Learn, `concepts/effect-basics` § "Layering policy
definitions", read 2026-12-11). A Deny above still denies what a new
assignment allows. The REST list with `$filter=atScope()` returns "all
policy assignments that apply to the subscription", where no filter adds
those on objects inside it and `atExactScope()` keeps only the
subscription's own (Learn, REST `policy-assignments/list`, read
2026-12-11):

```bash
MSYS2_ARG_CONV_EXCL='*' az rest --method get --url "https://management.azure.com/subscriptions/<subscription-id>/providers/Microsoft.Authorization/policyAssignments?api-version=2023-04-01&\$filter=atScope()" --query "value[].properties.displayName" -o tsv
```

The variable is Git Bash's, kept as the call was run. It returned five
assignments, the subscription's two and three Microsoft-managed ones on
the root management group, where
`az policy assignment list --disable-scope-strict-match` at the same
subscription returned the two alone (observed 2026-12-11, az 2.90.0).
`az`'s own help gives `az policy assignment list --filter "atScope()"`,
here with `--subscription <subscription-id>`, for "policy assignments
that apply to a subscription" (az 2.90.0 help, read 2026-12-11):
*unverified* against a tenant, so compare its count with the REST
list's before relying on it.

**Check that whoever deploys can write policy.** Contributor cannot;
Resource Policy Contributor is the least-privilege role, as `access`'
`references/roles.md` has it. An exemption needs more than its own
write: "the creator of an exemption must have the `exempt/Action` verb
on the target assignment" (Learn, `concepts/exemption-structure`
§ "Required permissions", read 2026-12-11).

## 2. Decide what the rule can check, and where it lives

**A name condition checks a prefix, a suffix or a fixed shape, never a
regular expression.** `like` and `notLike` take a `*` and "shouldn't
have more than one"; `match` and `notMatch` take `#` for a digit, `?`
for a letter and `.` for any character, and are case-sensitive, where
"all other conditions that evaluate a stringValue are case-insensitive";
`matchInsensitively` and `notMatchInsensitively` are the
case-insensitive pair (Learn, `concepts/definition-structure-policy-rule`
§ "Conditions", read 2026-12-11). The list holds no regular-expression
condition. So `like` cannot tell `rg-Billing-prod` from
`rg-billing-prod`, and a `match` pattern, one character per symbol,
fixes the name's length.
`references/rule.md` has every condition; `references/name-convention.md`
says where the rest of a convention is better held.

**Always write `mode`.** `all` evaluates "resource groups,
subscriptions, and all resource types"; `indexed` evaluates "only
resource types that support tags and location". Learn recommends `all`
"in most cases" and `indexed` for a policy that enforces tags or
locations, so that types with neither do not show as non-compliant. A
definition created by Azure CLI with no mode gets `null`, which "is the
same as using `indexed`" (Learn, `concepts/definition-structure-basics`
§ "Mode", read 2026-12-11): a missing `mode` narrows what is evaluated,
with no error.

**A resource group is a type of its own under `all`.** A rule on a
group's name, tags or location sets `mode` to `all` and targets
`Microsoft.Resources/subscriptions/resourceGroups` (same section).
Nothing else under `Microsoft.Resources` is evaluated: "Azure Policy
exempts from policy evaluation all resources under the
`Microsoft.Resources` resource provider except for subscriptions and
resource groups" (Learn, `how-to/get-compliance-data`, read 2026-12-11).

**Start every rule at `audit`, with the effect a parameter, unless the
user asks for Deny (§10).** `audit`
"doesn't stop the request": on a create or update it writes a
`Microsoft.Authorization/policies/audit/action` operation to the
activity log and marks the resource non-compliant. `deny` fails the
request before the resource provider sees it, "returned as a `403
(Forbidden)`" (Learn, `concepts/effect-audit` and `concepts/effect-deny`,
read 2026-12-11). Learn calls `audit` and `deny` "often interchangeable"
and `disabled` "interchangeable with any effect"
(`concepts/effect-basics`), so one `effect` parameter with those three
`allowedValues` carries a rule from its first scan to enforcement.

**The definition's location bounds where it can be assigned.** A
definition saved in a subscription can be assigned only inside that
subscription; one that several subscriptions share is saved in a
management group that contains each (Learn,
`concepts/definition-structure-basics` § "Definition location", read
2026-12-11).

## 3. Write the rule

**Several allowed patterns go in one rule, by a value count over an
array parameter.** Learn's own example counts the patterns a name
matches (the policy-rule page § "Value count examples", example 3, read
2026-12-11). Turned around, a name that matches none is the
non-compliant one, and a second count keeps out the names nobody chose:

```json
{
  "if": {
    "allOf": [
      { "field": "type", "equals": "[parameters('resourceType')]" },
      {
        "count": {
          "value": "[parameters('allowedPatterns')]",
          "name": "pattern",
          "where": { "field": "name", "like": "[current('pattern')]" }
        },
        "equals": 0
      },
      {
        "count": {
          "value": "[parameters('excludedPatterns')]",
          "name": "excluded",
          "where": { "field": "name", "like": "[current('excluded')]" }
        },
        "equals": 0
      }
    ]
  },
  "then": { "effect": "[parameters('effect')]" }
}
```

One client tenant's naming initiative deployed and scanned a rule of
that shape (observed 2026-12-11, az 2.90.0); the JSON above is written
from Learn's example to the same shape and was compiled, not deployed.
A rule takes at most 10 value counts, each of at most 100 iterations
(same page, § "Policy rule limits").

**A template function that errors inside `value` denies the request,
whatever the effect.** "If the result of a template function is an
error, policy evaluation fails. A failed evaluation is an implicit
`deny`" (same page, § "Value", read 2026-12-11). Learn's example is
`substring(field('name'), 0, 3)` under `audit`: a two-character name
makes it a deny. Prefer a `field` condition with `equals`, `like` or
`in`, for which Learn names no error; where a function is needed, guard
it with `if()` as that section does, and give the rule its first run
under `enforcementMode` `DoNotEnforce` (§5).

**An ordering condition counts as a function here, on `field` too.**
For `less`, `lessOrEquals`, `greater` and `greaterOrEquals`, "if the
property type doesn't match the condition type, an error is thrown"
(same page, § "Conditions", read 2026-12-11). Learn does not say
whether that error is the implicit deny, so assume it is: compare a
property only with a value of its own type, a date with a date, and
give the rule the same `DoNotEnforce` first run.

**A tag rule reads `tags['<name>']`** with `exists`, `equals` or
`like`, under `indexed`, bar the resource-group case in §2
(`references/rule.md` § "Fields").

**An assignment's parameter value must match `allowedValues` in case.**
"Allowed value comparisons are case-sensitive when assigning a policy"
(Learn, `concepts/definition-structure-parameters`, read 2026-12-11),
so `audit` is refused where the definition lists `Audit`.

## 4. Group definitions into an initiative

**An initiative is a `policySetDefinition`: an array of references to
definitions, each passing it parameters.** Each element holds a
`policyDefinitionId`, a `policyDefinitionReferenceId` and the
`parameters` it passes, an initiative parameter written
`"[parameters('<name>')]"` (Learn,
`concepts/initiative-definition-structure`, read 2026-12-11). One
definition may be referenced many times with different values, as
Learn's own example does.

**Reference the rule once per resource type, and give each reference
its own effect parameter.** Storage accounts then move to Deny while
virtual networks stay at Audit, by one parameter's value. Kinds that
share a resource type, a web app and a function app on
`Microsoft.Web/sites`, share one reference with two patterns, since the
rule sees only the type. This is one client tenant's design, deployed
audit-only (observed 2026-12-11, az 2.90.0), not Learn's.

**The reference ID is what everything later names.** An exemption's
`policyDefinitionReferenceId` list, an override's selector and a
per-definition `nonComplianceMessages` entry each address a definition
by it, and an exemption's values "must match the values in the
initiative definition" (Learn, `concepts/exemption-structure` and
`concepts/assignment-structure`, read 2026-12-11). Choose IDs to last,
such as the type's abbreviation.

**Every initiative parameter takes a `defaultValue`.** "Once an
initiative is assigned, initiative level parameters can't be altered",
so Learn recommends one (the initiative page § "Parameters"); a
parameter added to an assigned definition "must include the
`defaultValue` property", and none can be removed (Learn,
`concepts/definition-structure-parameters`, read 2026-12-11). An
effect parameter per type, defaulting to `Audit`, satisfies both.

## 5. Assign it

**An assignment names one definition or initiative, a scope and the
parameter values.** `policyDefinitionId` is "a string and not an
array", and the assigned definition's latest content "is retrieved each
time the policy assignment is evaluated", so a redeployed definition
needs no new assignment (Learn, `concepts/assignment-structure`, read
2026-12-11). The properties that matter here, all from that page:

| Property | Does | Limits |
| --- | --- | --- |
| `enforcementMode` | `Default` enforces the effect on create and update; `DoNotEnforce` evaluates compliance and enforces nothing, with no activity-log entry | the default is `Default` |
| `notScopes` | excludes a child container or resource from evaluation | changeable after creation |
| `nonComplianceMessages` | a message shown "in addition to the default error message", one default and one per `policyDefinitionReferenceId` | Resource Manager modes only |
| `overrides` | changes an effect from the assignment, by reference ID, with no edit to the definition | 10 per assignment, 50 reference IDs each |
| `resourceSelectors` | narrows evaluation by location or resource type, for a staged rollout | 10 per assignment, 50 values each |
| `identity`, `location` | the managed identity a `modify` or `deployIfNotExists` effect needs | not needed for `audit` or `deny` |

**`DoNotEnforce` and an `audit` effect both report without blocking,
and differ in what a failure does.** Under `DoNotEnforce` a rule whose
function errors denies nothing, which is why Learn names it for
"testing and validating a new policy definition" (the policy-rule page
§ "Value"). Under `Default`, `audit` is the steady state per type. Use
`DoNotEnforce` for a rule's first assignment where it calls a function
or uses an ordering condition (§3), then `Default` with every effect at
`Audit`.

**Excluded is not exempt.** A `notScopes` entry is never evaluated. An
exempt resource still counts toward compliance, with the state `Exempt`,
a category and an optional expiry (§9). Use `notScopes` for a container
the policy was never meant for, an exemption for a resource that should
comply and cannot yet.

**Write a non-compliance message for every Deny**, naming the
convention and where it is written down: it is the one line of the
refusal the tenant's own people wrote.

## 6. Deploy from Bicep at subscription scope

**One file with `targetScope = 'subscription'` holds the definition,
the initiative and the assignment**: `policyDefinitions`,
`policySetDefinitions` and `policyAssignments` are all
subscription-level types (Learn,
`azure-resource-manager/bicep/deploy-to-subscription`, read 2026-12-11).
`references/bicep.md` has a skeleton and the reasons below in full.

```bash
az deployment sub what-if --subscription <subscription-id> --location <region> --template-file <file>.bicep
az deployment sub create --subscription <subscription-id> --name <deployment-name> --location <region> --template-file <file>.bicep
```

**The location is where the deployment's record is kept, and is fixed
per deployment name**: the same name at another location fails
`InvalidDeploymentLocation` (same page).

**Build an array of bracket strings with `map()`, never a `for` loop,
and treat the first deploy as the test.** A policy rule and an
initiative carry `[parameters('…')]` text that Resource Manager must
store, not evaluate. A literal one Bicep escapes to `[[…]`. One built
by interpolation inside a `for` loop, `'[parameters(\'effect_${t.id}\')]'`,
compiles to a `copy` whose input is
`[format('[parameters(''effect_{0}'')]', …)]`
(observed 2026-12-11, Bicep CLI 0.49.2). The deploy read that result as
an expression and failed `InvalidTemplate`, "The template parameter
'<name>' is not found", after a clean what-if, with the definition
before it already created
(observed 2026-12-11, Bicep CLI 0.48.1, az 2.90.0). The same array from
`map(types, t => {…})` deployed (same run). A literal bracket string
inside a loop is *unverified*.

**What-if as a Contributor says less than it seems**: `access` §4 has
what a what-if skips and the role that can run one.

## 7. Scan, then read compliance

**Results arrive on Azure's clock** (Learn, `how-to/get-compliance-data`
§ "Evaluation triggers", read 2026-12-11):

| Event | When results show |
| --- | --- |
| A new or updated assignment | about five minutes to apply, then a cycle with "no predefined expectation of when" it completes |
| A resource created or updated | that resource alone, "around 15 minutes later" |
| An exemption created, updated or deleted | the assignment is evaluated for the exemption's scope |
| Nothing | "Once every 24 hours, assignments are automatically reevaluated" |
| An on-demand scan | when the scan ends |

**Run `az policy state trigger-scan` in the background, or with
`--no-wait`.** It waits for the scan by default and blocked for several
minutes in that tenant (observed 2026-12-11, az 2.90.0);
Learn calls the scan "an asynchronous process that takes a long time to
run because resources are evaluated against all assigned policies".
`-g <resource-group>` scans one group. A scope already scanning starts
no second scan (same page, § "On-demand evaluation scan").

```bash
az policy state trigger-scan --subscription <subscription-id> --no-wait
az policy state summarize --subscription <subscription-id> --policy-assignment <assignment-name>
az policy state list --subscription <subscription-id> --policy-assignment <assignment-name> --filter "ComplianceState eq 'NonCompliant'"
```

`summarize` gives the non-compliant counts per assignment and
definition, and `list` one record per resource and definition. The
flags are `az` 2.90.0's help's and the filter's field is Learn's (same
page, § "Query for resources"); the three were not run against a
tenant in the drill, so read a record's field names before writing a
`--query` over them.

**Read the first scan for what it should not flag** before anyone acts
on it: the names Azure made, and types the rule was never meant for
(`references/name-convention.md` § "Reading the first scan").

## 8. Move a type from Audit to Deny

Each step rules out a way Deny breaks someone else's deploy.

1. **Empty the type's non-compliant list, or exempt what is left.**
   Deny applies "when creating or updating a matched resource" (Learn,
   `concepts/effect-deny`), so an existing misnamed resource fails its
   next update with a 403, and most types cannot be renamed, as
   `access`' `references/naming.md` has it. Existing resources are
   otherwise only "marked as non-compliant": Deny deletes and changes
   nothing.
2. **Exclude the names Azure makes itself**, or its own creates are
   refused (`references/name-convention.md` § "Names Azure makes
   itself").
3. **Think through who creates the type outside the templates**: a
   portal wizard that names child resources itself would be refused
   too (*unverified*, `references/name-convention.md` § "Types left
   out").
4. **Check that no `value` function and no ordering condition can
   error** (§3), a `less`, `lessOrEquals`, `greater` or
   `greaterOrEquals` on a property of another type: under Deny a failed
   evaluation and a real violation look the same to the caller.
5. **Change that type's effect value alone, redeploy, and test both
   ways**: one create that must be refused and one that must pass.
   Learn's safe-deployment page has the same order, audit first, then
   `deny` with "automated tests" that "check whether enforcement is
   taking place as expected", and adds `resourceSelectors` to stage a
   large estate by region (Learn,
   `how-to/policy-safe-deployment-practices`, read 2026-12-11).
6. **Tell deployers what a refusal looks like.** The deploy fails
   `RequestDisallowedByPolicy`, and "the error message includes the
   names of the policy definition and policy assignment that caused the
   error", each the last segment of an `id` in the message (Learn,
   `azure-resource-manager/troubleshooting/error-policy-requestdisallowedbypolicy`,
   read 2026-12-11).

**An override moves an effect without a redeploy of the definitions**:
`kind: policyEffect`, the value, and a selector of reference IDs on the
assignment (§5). Kept as code, the effect parameter is the simpler
record; an override suits a change that must not wait for a deploy.

## 9. Exempt what cannot comply

**An exemption is a child object of the resource or container it
exempts**, and goes when that parent is deleted. It names the
assignment's full ID in `policyAssignmentId` and, for an initiative,
may list in `policyDefinitionReferenceId` the definitions it exempts
from (Learn, `concepts/exemption-structure`, read 2026-12-11).

- **`exemptionCategory` is `Waiver` or `Mitigated`**: a waiver accepts
  the non-compliance for now, a mitigation says the policy's intent is
  met another way.
- **`expiresOn` ends it without deleting it**: "The object is preserved
  for record-keeping, but the exemption is no longer honored." Give
  every waiver a date.
- **An exempt resource shows as `Exempt`**, and counts toward overall
  compliance.

```bash
az policy exemption create --name <exemption-name> --scope <resource-or-group-id> --policy-assignment <assignment-id> --policy-definition-reference-ids <reference-id> --exemption-category Waiver --expires-on <ISO-8601-time> --description "<why>"
```

The flags are `az` 2.90.0's help's (read 2026-12-11), not run against a
tenant. From Git Bash an ID opening `/subscriptions/` needs
`MSYS2_ARG_CONV_EXCL='/subscriptions'` on the command, as `access` §7
says. An exemption kept in Bicep is a
`Microsoft.Authorization/policyExemptions` resource scoped to its
target; its template reference was not drilled.

## 10. Constraints

- **Read before you write**: list what already reaches the scope (§1).
- **Never ship a new rule at Deny unasked.** Audit, scan and read first,
  under `DoNotEnforce` where the rule calls a function or uses an
  ordering condition, `less`, `lessOrEquals`, `greater` or
  `greaterOrEquals`. A user's explicit request for Deny is the yes the
  assignment bullet below waits for: give the Deny, name what Audit
  first would catch (§8: an existing non-compliant resource failing its
  next update, a name Azure makes itself, a function or ordering
  condition that errors into an implicit deny), and leave the choice to
  the user.
- **Never move a type from Audit to Deny** with non-compliant resources
  unexempted, or with the names Azure makes unexcluded (§8). A new rule
  the user asks for at Deny is the bullet above's.
- **A new assignment, a move to Deny and an exemption each wait for the
  user's yes**, naming the scope, the type and the effect: each changes
  what other people can deploy.
- **Always write `mode`**, and `all` for anything about resource groups.
- **Never take a clean what-if as proof of a bracket string** a loop or
  an interpolation built: the first deploy is the test (§6).
- **Never run `trigger-scan` in the foreground of a turn** (§7).
- **Pin the tenant before any `az` call, and get the subscription
  confirmed** (§1).
