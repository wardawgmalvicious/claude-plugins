# Auditing an environment

Read-only from start to finish: no file in the repo, no setting in the
tenant. The calls are Learn's REST pages, read on 2026-12-23 and not run.

## 1. Agree the scope

Name the workspaces before reading any. **Default to those this repo
manages**, never the whole tenant: every workspace's governance is
`catalog-governance`'s. Say which stages are in, and who is signed in, since
their role bounds what can be seen.

## 2. Read what was decided

Before any live call, read the decision records, the architecture document,
the README and the agent instructions. For each of the skill's eleven
questions write down the answer, its date, its reason and what it says would
reopen it. "No record found" is an entry too: name where you looked.

**A record that says a finding stands is an instruction to this audit.**
Such a line, as "an audit that reports this needs no fix", is honoured and
counted, not argued with.

## 3. Read what is there

Take tokens and call forms from `rest-api`. All are `GET` under
`https://api.fabric.microsoft.com/v1`:

| For question | Call | Caller needs |
| --- | --- | --- |
| 1, 5 | `/workspaces/{id}`: `capacityId`, `capacityRegion`, `domainId` | viewer |
| 1, 5 | `/capacities`: `sku`, `region` | admin or contributor of the capacity |
| 3 | `/workspaces/{id}/networking/communicationPolicy`: `defaultAction`, inbound and outbound | viewer |
| 3 | `/workspaces/{id}/networking/communicationPolicy/inbound/firewall` (preview): the IP rules, in force only where inbound is `Deny` | viewer |
| 3 | `/workspaces/{id}/managedPrivateEndpoints` | viewer |
| 4, 6, 7 | `/workspaces/{id}/items`: count by `type` | viewer |
| 4 | `/workspaces/{id}/roleAssignments` | member |
| 6, 8 | `/workspaces/{id}/items/{itemId}/shortcuts` | contributor, or read on the item plus OneLake security read |
| 7, 8 | `/workspaces/{id}/lakehouses/{lakehouseId}`: `defaultSchema` comes back only where schemas are on | read on the item |
| 10 | `/workspaces/{id}/git/connection`: `gitConnectionState` | contributor |
| 10 | `/deploymentPipelines`: only those the caller can open | access to each |
| 11 | `/workspaces/{id}/items?type=Monitoring`, then `/workspaces/{id}/monitoringItems/{monitoringId}` (preview): `properties.dataCollectionState`, `Enabled` or `Disabled` | viewer, then read on the item |

**Two questions have no row, so no record on them is standing by the
calls above.** For 2, ask for the disaster recovery switch, below. For 9,
`pbi-items` reads a model's storage mode and source from its definition, in
git or by its call. What no route answered goes under *What was not seen*.

**For 11 the calls say only whether workspace monitoring collects.** An
item whose collection is `Disabled` logs nothing, and one may send its logs
to another workspace's eventhouse, so neither the item nor a missing
eventhouse settles it. No `Monitoring` item can still be the older set-up,
an eventhouse named `Monitoring Eventhouse` in `/items`: `rti-items`'
`references/eventhouse/references/workspace-monitoring.md` tells the two
apart. Ask a person what else is kept, and for how long.

**A refusal is a gap in the audit, not a finding**: say which role would
have answered. So is a capacity or a pipeline missing from `/capacities` or
`/deploymentPipelines`, which list only what the caller can open: match the
first against each workspace's `capacityId`. Elsewhere, an empty list from a
caller with the role above means there are none (derived). For shortcuts, a
caller below contributor needs
[OneLake security read](https://learn.microsoft.com/fabric/onelake/onelake-shortcut-security)
on each shortcut's own path too, and a role can cover only some tables or
folders. No page says whether the call then refuses or leaves those out, so
from such a caller a list of any length is a gap (derived): a
contributor's is the whole one.

**No Fabric call was found for these.** Ask a person to look, and say why:

| What | Who | Where |
| --- | --- | --- |
| The disaster recovery switch | A capacity admin | The capacity's settings, *Disaster Recovery*; *OneLake Geo-replication* there shows each workspace. Fabric's REST specification names neither (observed 2026-12-23) |
| The home region | Anyone | **?**, **About Microsoft Fabric** |
| Conditional Access policies | An Entra administrator, a Security Reader or a Global Reader | The Entra admin center, or Microsoft Graph's `GET /identity/conditionalAccess/policies` with `Policy.Read.All` |

**Ask for the first two always**: each is one screen. Ask for the third
only where a record or a policy rests on it, or the user can read it
themselves; otherwise list it under what was not seen.

Tenant private link is a tenant setting, which a Fabric administrator reads:
by `tenant-settings` where the plugin carries it, else by List Tenant
Settings in `catalog-governance`. With no administrator to hand, it goes
under what was not seen. Whether the capacity is throttled is `capacity`'s.
The semantic model's own audit is `pbi-items`'.

## 4. Ask what nobody else knows

One message, after both reads, with only what is still open: the two
recovery numbers, any residency or network policy, who reads each layer,
what was imposed. Put § 3's look-ups in the same message where the user is
the one to look. "Not decided" is a good answer and becomes a finding.

## 5. Sort each finding

| Class | Test | Say |
| --- | --- | --- |
| **Standing** | A record the live state matches, and its reason still holds | A count and a list of names. No argument |
| **Reason gone** | A record the live state matches, and something it rested on has changed | What changed, with the evidence for both |
| **Never decided** | No record, wherever you looked | What happens today by default, and the question to settle. Not a fault |
| **Drifted** | A record, and the live state differs, whatever became of its reason | Both, that either may be the right one, and any reason that changed |

- **Each finding takes one class**: the live state is compared first, so a
  record that has both drifted and lost its reason is drifted.
- **"I would have chosen otherwise" is no class.** Without a changed
  reason, the choice stands.
- **A decision the user states in § 4 counts as a record**, sorted like any
  other, with a written one offered for it. A record that gives no reason
  is sorted as if its reason held: ask for it, and supply none.
- **A finding that fits no class is about no decision**: a fault in
  something built, as a load that fails. Leave it unsorted, one line under
  the skill that owns it.
- A reason is gone only on evidence: a limit lifted on a live Learn page, a
  source replaced, a load measured. Read the page now, since a record may
  rest on a limit that has moved.
- An imposed choice is standing while its owner still imposes it. Ask
  whether they do.

## 6. Report

Order by what undoing would cost, not by class. The skill's own order
gives it, bar questions 2 and 5, which sit there by what they feed:

1. **What to decide first**: up to three, each with what happens if nothing
   is done.
2. The other findings, one row each: question, class, evidence, what it
   hinges on, and which skill would act on it. Then any fault § 5 left
   unsorted, a line each.
3. Standing decisions, counted, with the names.
4. **What was not seen**: calls refused, questions unanswered, checks left
   to a person.

No score. Then offer, and do nothing until the user picks:

- a decision record for each never-decided item, by the skill's § 6;
- an issue or task for each item they want changed, where the repo keeps
  them.
