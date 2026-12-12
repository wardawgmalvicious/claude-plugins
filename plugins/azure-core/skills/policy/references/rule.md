# The policy rule: what a definition can say

The language of a definition's `policyRule`, for a Resource Manager
mode. Everything here is Microsoft Learn's
`governance/policy/concepts/definition-structure-policy-rule`, read
2026-12-11, unless a line names another page.

## Conditions

A condition compares a `field` or a `value` to what follows it.

| Condition | Takes | Case |
| --- | --- | --- |
| `equals`, `notEquals` | a string or a boolean | ignored |
| `like`, `notLike` | a string with a `*` wildcard, "shouldn't have more than one" | ignored |
| `match`, `notMatch` | a pattern: `#` a digit, `?` a letter, `.` any character, any other character itself | **sensitive** |
| `matchInsensitively`, `notMatchInsensitively` | the same pattern | ignored |
| `contains`, `notContains` | a string, no `*` | ignored |
| `in`, `notIn` | an array of strings | ignored |
| `containsKey`, `notContainsKey` | a key name | ignored |
| `less`, `lessOrEquals`, `greater`, `greaterOrEquals` | a date, a string or an integer | ignored |
| `exists` | a boolean | not a string |

Learn's sentence for the case column: "While `match` and `notMatch` are
case-sensitive, all other conditions that evaluate a `stringValue` are
case-insensitive." The four ordering conditions throw an error where
the property's type differs from the condition's.

`not`, `allOf` and `anyOf` combine conditions and nest.

## Fields

`name`, `fullName` (the name with its parents' names before it, as
`myServer/myDatabase`), `kind`, `type`, `location` (normalized, so
`East US 2` equals `eastus2`; `global` for a resource with no
location), `id`, `identity.type`, `identity.userAssignedIdentities`,
`extendedLocation` with its `name` and `type`, `tags`, and a resource
type's property aliases.

- **A tag is `tags['<name>']`**, the form that takes a name holding a
  hyphen, a period or a space. `tags.<name>` is accepted and not
  preferred.
- **A parameter can name the tag**:
  `"field": "[concat('tags[', parameters('tagName'), ']')]"`.
- **`"field": "type"` replaces the old `"source": "action"`**, which is
  "no longer supported".
- **A request that only changes tags is checked by tag rules only**:
  "`PATCH` requests that only modify `tags` related fields restricts
  policy evaluation to policies containing conditions that inspect
  `tags` related fields" (Learn, `concepts/effect-basics`, read
  2026-12-11).

## `value`, and the implicit deny

`value` puts a literal, a parameter or a template function's result on
the left of a condition, where `field` puts a property.

**A function that errors fails the evaluation, and "a failed evaluation
is an implicit `deny`"**, under any effect. Learn's example:

```json
{ "value": "[substring(field('name'), 0, 3)]", "equals": "abc" }
```

A name shorter than three characters makes `substring()` error, and the
audit rule denies the request. Its fix guards the call:

```json
{
  "value": "[if(greaterOrEquals(length(field('name')), 3), substring(field('name'), 0, 3), 'not starting with abc')]",
  "equals": "abc"
}
```

A rule that passes the evaluation limits below denies the same way: it
"will effectively become a `deny` policy". `ipRangeContains()` given an
empty range or mixed address families "results in evaluation failure".
Learn's own advice for a new definition is `enforcementMode`
`doNotEnforce` "while testing and validating".

## `count`

**A value count runs a condition once per member of an array**, a
literal or an array parameter, and compares how many were true:

```json
{
  "count": {
    "value": "[parameters('namePatterns')]",
    "name": "pattern",
    "where": { "field": "name", "like": "[current('pattern')]" }
  },
  "greater": 0
}
```

That is Learn's example 3, "Check if resource name matches any of the
given name patterns provided by an array parameter". `equals: 0` in
place of `greater: 0` reads "matches none".

- `count.name` is the index name, "composed of English letters and
  digits", and `current('<name>')` returns the member being tested;
  `current()` alone works only where the count is not nested in another.
- `current()` exists only inside `count.where`.
- A member that is an object takes property accessors:
  `current('rule').priority`.
- A field count has the same shape over an array alias,
  `"field": "<alias>[*]"`, for a resource's own array properties.

## Functions

Every Resource Manager template function works in a rule except these:
`copyIndex()`, `dateTimeAdd()`, `dateTimeFromEpoch`, `dateTimeToEpoch`,
`deployment()`, `environment()`, `extensionResourceId()`, `lambda()`,
`listAccountSas()`, `listKeys()`, `listSecrets()`, `list*`,
`managementGroup()`, `newGuid()`, `pickZones()`, `providers()`,
`reference()`, `resourceId()`, `subscriptionResourceId()`,
`tenantResourceId()`, `tenant()`, `variables()`, and user-defined
functions. `resourceGroup()` and `subscription()` are not on that list:
Learn's own example holds a name to its group's,
`"like": "[concat(resourceGroup().name,'*')]"`.

Only a rule has `field('<name>')`, `current()`, `policy()` (the
assignment, definition, set definition and reference IDs being
evaluated), `requestContext().apiVersion`, `requestContext().identity`,
`ipRangeContains()` and `addDays()`; `utcNow()` works outside a default
value.

## Parameters

Learn, `concepts/definition-structure-parameters`, read 2026-12-11.

- **Types**: `string`, `array`, `object`, `boolean`, `integer`, `float`
  and `dateTime`.
- **`allowedValues` is matched case-sensitively at assignment**, though
  the condition that later uses the value may ignore case.
- **A parameter added to an assigned definition "must include the
  `defaultValue` property"**, so existing assignments stay valid.
- **A parameter cannot be removed**: an assignment may still set it.
  The way out is a new definition without it.
- **`metadata.strongType`** gives the portal a pick list: a resource
  type, or `location`, `resourceTypes`, `storageSkus`, `vmSKUs` or
  `existingResourceGroups`.

## Effects, and the order they run in

Learn, `concepts/effect-basics`, read 2026-12-11. A definition has one
effect. On a create or update, in a Resource Manager mode:

1. `disabled` is checked first, and skips the rule.
2. `append` and `modify`, which may change the request.
3. `deny`, before audit, so one refused resource is not logged twice.
4. `audit`.
5. `manual`, `auditIfNotExists`, then `denyAction` last.

`audit`, `deny` and either `modify` or `append` "are often
interchangeable", and `disabled` "is interchangeable with any effect",
which is what lets one `effect` parameter carry `Audit`, `Deny` and
`Disabled`. `auditIfNotExists` and `deployIfNotExists` need details in
the rule that `audit` does not, so they are no drop-in.

**Assignments layer, and the strictest wins.** Each is evaluated on its
own, at its own scope: Learn calls the net result "cumulative most
restrictive".

## Limits

Enforced when the definition is written or assigned:

| Limit | Value |
| --- | --- |
| Condition expressions in `if` | 4096 |
| Policy functions per rule | 2048 |
| Nested function depth | 64 |
| Field counts per array | 5 |
| Value counts per rule | 10 |
| Value count iterations | 100, a nested count's parent included |

Enforced only at evaluation, since they depend on the resource: a
function's string result of 131,072 characters, and an object of 128
levels or 32,768 nodes. Past one, the rule denies.

`displayName` is at most 128 characters and `description` 512, on a
definition, an assignment and an exemption alike (Learn,
`concepts/definition-structure-basics`, `concepts/assignment-structure`
and `concepts/exemption-structure`, read 2026-12-11).
