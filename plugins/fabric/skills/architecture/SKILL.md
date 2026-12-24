---
name: architecture
description: "Decides how a Microsoft Fabric environment should be laid out, and audits one already built. Asks an ordered set of design questions, hardest to undo first: region, disaster recovery, network isolation, how many workspaces and capacities and what splits them, how data gets in (mirroring, shortcut, Copy job, pipeline, eventstream, notebook or own code), which store holds it (lakehouse, warehouse, eventhouse, SQL database), where bronze, silver and gold sit, how reports read them and how changes reach production. Gives the options, what each choice hinges on and where Microsoft's own pages disagree, and offers each as a dated decision record. An audit is read-only: the repo's decision records first, then the live workspaces, each finding sorted as standing, reason gone, never decided or drifted, no settled choice re-raised. Not what a capacity costs (capacity), who may read what (security), tenant-wide governance (catalog-governance), running a deployment (deploy), or a diagram of a repo (draw-architecture)."
when_to_use: "Use when planning a Fabric environment or asked whether one is built right: 'lakehouse or warehouse for this?', 'do we need an eventhouse?', 'mirroring or a pipeline for this source?', 'how many workspaces should we have?', 'should each medallion layer get its own workspace?', 'can dev and prod share a capacity?', 'review our Fabric architecture', 'what happens to us if the region goes down?', 'what should we decide before we build?'. Not to build, deploy or fix an item already chosen."
model: inherit
# effort: medium   # unset = inherit session effort; there is no 'effort: inherit'
disable-model-invocation: false
---

# Fabric architecture: decide it, or audit it

One ordered list of questions serves two jobs: laying out a Fabric
environment, or a part being added to one, and checking one that exists.
The order is by what undoing the answer costs, so the choices that are
cheap only on the first day come first.

Detail lives in `references/`: [platform.md](references/platform.md)
(region to capacities, and what is logged),
[data-path.md](references/data-path.md) (source to report) and
[audit.md](references/audit.md) (the audit's order, calls and report).
Past them, Learn, by `microsoft-learn-mcp` (`microsoft_docs_search`, then
`microsoft_docs_fetch`), or with no server,
`curl -sL -H 'Accept: text/markdown' <page URL>` (undocumented, read
2026-11-07). A live page that contradicts a line here wins: say so, act on
the page, and route the fix by `capture-learning`, bar a dated measured
line that names the page it overrules and the call that measured it, which
a page changed since its date sends back to re-measure. An observed claim
is cited or marked pending a doc check, and stands, marked observed, only
where no page covers it.

**Dated: Learn's pages, read on 2026-12-23. Nothing here was run against a
tenant.** A line marked derived is worked out from those pages and stated
by none of them.

## 1. Which job

| Asked | Do |
| --- | --- |
| One question: "lakehouse or warehouse?" | Answer it now from § 4 and its reference. Don't walk the list |
| What to decide before building, or before adding a part | § 2, then § 3 in order, then § 6 |
| Is what we have right? | [audit.md](references/audit.md), start to finish |

## 2. What to know first

Ask once, in one message, and only for what the repo and the request do
not already say:

1. What the data is for, and how fresh it must be when read.
2. Each source: where it sits, what can reach it, how much and how often.
3. Who builds, in which language, and who only reads.
4. Where the data may lawfully be stored.
5. If the region went down: how much recent data may be lost, and how long
   may it be out? "Nobody has said" is an answer. Record it as open.
6. **What is already imposed**, and by whom: a landing, a tenant, a
   capacity, a region. Record it as imposed, with its owner and what
   working round it costs. Don't argue for it as if it were chosen.

## 3. The questions, hardest to undo first

| # | Question | Hinges on | Undoing it | Read |
| --- | --- | --- | --- | --- |
| 1 | Which region, and is it the tenant's home region? | Where data may be stored; where sources and readers are | A tenant remap deletes everything in it; a workspace changes region only with its Fabric items deleted | [platform.md](references/platform.md) § 1 |
| 2 | What must survive losing the region? | The two answers to item 5 above | The switch waits 30 days between changes; an eventhouse needs a second feed built | platform.md § 2 |
| 3 | How closed is the network? | Policy, and whether sources are private | Outbound protection cannot go on over an unsupported item | platform.md § 3 |
| 4 | What earns a workspace of its own? | Who reads, who builds, what is released together | Items redeployed, data reloaded, references re-pointed (derived) | platform.md § 4 |
| 5 | Which workspaces share a capacity? | Whether one's load may slow another | Cheap in one region: a move cancels running jobs | platform.md § 5 |
| 6 | How does each source get in? | Whether a connector reaches it, then freshness | The landing, and its readers where its shape or store changes (derived) | [data-path.md](references/data-path.md) § 1 |
| 7 | Which store, for each use? | Language, transactions, shape of the data | Code rewritten in another language (derived) | data-path.md § 2 |
| 8 | Where do bronze, silver and gold sit? | Whether different people own or read them | As question 4, for each layer moved | data-path.md § 3 |
| 9 | How do reports reach gold? | Size, freshness, where security is enforced | The model, and its security rules (derived) | data-path.md § 4 |
| 10 | How does a change reach production? | Whether git or the workspace is the truth | The pipeline, not the data (derived) | data-path.md § 5 |
| 11 | What is logged, and for how long? | How far back someone will need to look | What was not kept is gone | [platform.md](references/platform.md) § 6 |

Two rows sit by what they feed, not by their own cost: 2's answer can rule
out a region, and 5's can force a workspace.

**Take 1 to 3 to the user before anything is created**, however small the
start. Take 4 to 11 as they come up, and leave one open when its answer is
not yet known: an open question on record beats a guess.

For each: the options that fit, one pick, what it hinges on, and what
would change it.

## 4. First answers

Give the answer, then the fact that would change it.

- **"Lakehouse or warehouse?"** A warehouse if the team builds in T-SQL or
  needs a transaction across tables; a lakehouse if it builds in Spark,
  holds anything unstructured, or is not sure
  ([guide](https://learn.microsoft.com/fabric/fundamentals/decision-guide-lakehouse-warehouse)).
  T-SQL *readers* don't decide it: a lakehouse has a read-only SQL
  endpoint.
- **"Do we need an eventhouse?"** For events or telemetry queried within
  seconds, or at fine grain over time
  ([data-path.md](references/data-path.md) § 2). Not because a source is
  called "real-time" when its readers open a report each morning.
- **"How many workspaces?"** One per stage, then another only where who
  reads, who builds or what is released together differs
  ([platform.md](references/platform.md) § 4).
- **"A workspace per medallion layer?"** Only if different people own or
  read the layers. Microsoft's pages differ: § 5.
- **"Can dev and prod share a capacity?"** Yes while a slow production is
  tolerable; the test is then functional only. Split them once production
  has a time it must finish by or readers who would notice
  ([platform.md](references/platform.md) § 5). Microsoft's pages differ:
  § 5.
- **"What if the region goes down?"** By default OneLake data has no copy
  elsewhere, Power BI items stay readable where the region is paired, and
  an eventhouse is on its own. The capacity's recovery switch changes the
  first alone
  ([platform.md](references/platform.md) § 2).

## 5. Where Microsoft's pages disagree

A reader who opens one page meets one side. Give both, and what decides:

- **Medallion layers.** The
  [medallion page](https://learn.microsoft.com/fabric/onelake/onelake-medallion-lakehouse-architecture)
  recommends each lakehouse "in its own, separate workspace", for control
  and governance by layer. The
  [deployment patterns page](https://learn.microsoft.com/azure/architecture/data-guide/technology-choices/fabric-deployment-patterns)
  puts separate lakehouses in one workspace where teams share permissions,
  and splits off gold where another team runs it. **Decide by who owns and
  reads each layer**: with one team, the extra workspaces buy nothing it
  uses.
- **A capacity per stage.** The
  [CI/CD best practices page](https://learn.microsoft.com/fabric/fundamentals/understand-best-practices-fabric-cicd)
  says "the recommended practice is to isolate environments by creating a
  separate Fabric capacity for each one". The deployment patterns page
  also offers every stage on one capacity, "cost effective" without
  "performance isolation between environments", and "a shared capacity for
  dev/test with a separate production capacity". **Decide by whether a
  slow production is tolerable**: with no time it must finish by and no
  readers who would notice, a second capacity isolates nothing that
  needs it.
- **Code as an ingestion route.** The
  [data movement guide](https://learn.microsoft.com/fabric/data-factory/decision-guide-data-movement)
  compares mirroring, Copy job, copy activity and eventstreams, and no
  notebook; the
  [pipeline, dataflow and Spark guide](https://learn.microsoft.com/fabric/fundamentals/decision-guide-pipeline-dataflow-spark)
  lists Spark. Neither names streaming ingestion straight into an
  eventhouse. **Decide by whether a connector reaches the source**: one
  that none reaches needs code, a notebook into a lakehouse or streaming
  ingestion into an eventhouse, whichever guide is open.
- **Moving the home region.** The
  [tenant setup page](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-setup)
  says you can move it, with "some downtime". The
  [tenant move page](https://learn.microsoft.com/power-bi/support/service-admin-region-move)
  says the remap deletes all data and metadata in the tenant. **Plan by
  the second**, the page for the move itself.

## 6. Record each decision

Offer a record for each answer, and write it on the user's yes.

- **The repo's own convention wins**: its folder, its template, its rule on
  editing or superseding. Look for `docs/decisions/`, `docs/adr/` or a rule
  that names one.
- With none, one short file per decision, from Learn's
  [advice](https://learn.microsoft.com/azure/well-architected/architect-role/architecture-decision-record):
  the date, status, the problem, the options and why each lost, the
  outcome, the confidence, and what would reopen it. A changed decision
  gets a new record that supersedes the old one.
- **Low confidence is worth writing down**: it is the one to look at first
  when something changes.
- An imposed choice gets a record too, saying who imposed it.
- For an environment already built, record past decisions only from
  evidence, a commit, a document or the user's word. Never reconstruct a
  reason.

## 7. What other skills own

| Question | Skill |
| --- | --- |
| What size, what it costs, throttling, pausing, moving one | `capacity` |
| Roles, OneLake security, row- and column-level rules | `security` |
| Domains, labels, endorsement, every workspace's capacity | `catalog-governance` |
| A tenant setting that blocks a design, private link's among them | `tenant-settings`, where the plugin carries it, else `catalog-governance` |
| Choosing and running the release route | `deploy` |
| Values that differ by stage | `variable-library` |
| A token, a call's form, a refusal, a `429` | `rest-api` |
| Building the item once chosen | `data-items`, `rti-items`, `pbi-items`, `iq-items` |
| Whether a semantic model is well built | `pbi-items` |
| A diagram of the repo | `draw-architecture`, where the `meta` plugin is on |

## 8. Constraints

- **A pick is a recommendation.** The user decides, and an answer they have
  given stands until what it rested on changes.
- **Invent no requirement.** A recovery target, a budget, a residency rule
  or a deadline comes from the user or stays open.
- **An audit changes nothing**, in the repo or the tenant. A fix is a
  separate request, to the skill that owns it.
- **No score and no grade.** A missing record means undecided, not wrong.
- **Name a preview as a preview**, and don't rest questions 1 to 3 on one.
- **An audit's findings stay in the organization's own repo or the scratch
  folder**: they name its workspaces, its gaps and its people.
