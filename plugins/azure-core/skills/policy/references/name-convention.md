# A naming convention as an initiative

What one audit-only naming initiative, deployed to a client tenant with
a single subscription, settled and left open. Each line is graded: a
Learn citation, an observation from that deploy, or *unverified*.

## What the rule holds a name to

**A prefix, a suffix or a fixed shape, and little more.** `like` takes
one `*` and ignores case;
`match` is case-sensitive and spells a fixed shape; no condition is a
regular expression (the skill's `references/rule.md` § "Conditions").
So `rg-*` can be required, and `rg-<workload>-<env>` with its allowed
environments cannot be, short of one pattern per environment,
`rg-*-prod`, `rg-*-dev`, in the rule's array.

**Keep the whole pattern where names are built.** That tenant's design
put the convention in one Bicep naming function every deploy calls,
which builds a correct name, and left Policy to catch what does not go
through the templates: a portal create, a script. It is a design, not
Learn's guidance (one client repo, 2026-12-11). What argues for it is
the paragraph above: the rule cannot check most of a pattern, so a
second copy of the pattern in the rule would promise more than it
enforces.

**One reference per resource type, each with its own effect**, as the
skill's step on initiatives has it, with the patterns a type's entry
lists.

## Names Azure makes itself

A rule on names meets names nobody chose. Under Audit they are noise in
the compliance list; under Deny, Azure's own create is refused, as
Learn shows for AKS, whose cluster create fails
`RequestDisallowedByPolicy` on "Resource 'MC\_clustername'" where a
policy disallows it (Learn,
`troubleshoot/azure/azure-kubernetes/error-codes/requestdisallowedbypolicy-error`,
read 2026-12-11). Each goes in the type's excluded patterns.

| Name | What makes it | Standing |
| --- | --- | --- |
| `NetworkWatcherRG` | the resource group Network Watcher's instance "is created in", made "if it doesn't already exist" (Learn, `network-watcher/network-watcher-create`, read 2026-12-11) | excluded, and not flagged by the first scan (observed 2026-12-11, az 2.90.0) |
| `Application Insights Smart Detection` | an action group | excluded, and not flagged by the first scan (observed 2026-12-11, az 2.90.0) |
| `master` | SQL's database of that name | excluded, *unverified*: none in that tenant |
| `DefaultResourceGroup-*` | not read on a page | excluded, *unverified*: none in that tenant |
| `MC_*` | AKS, per Learn's page above | excluded, *unverified*: none in that tenant |
| `cloud-shell-storage-*` | Cloud Shell's resource group, as `cloud-shell-storage-southcentralus` (Learn, `cloud-shell/persisting-shell-storage`, read 2026-12-11) | excluded, *unverified*: none in that tenant |

Network Watcher's instance is itself named `NetworkWatcher_<region>` on
that page, which matters once network watchers join the checked types.

**Portal-made metric alerts fail a prefix check.** The portal names one
for its signal and target, `Percentage CPU - <vm>` (that run's report,
2026-12-11; how it was seen is not recorded). Exclude the alert type's
portal shape, or leave alerts out of the convention.

The list is one tenant's. A tenant with other services has other such
names, so the first scan's list, below, is where the rest turn up.

## Types left out

**VM networking was left out of the checked types.** The reasoning: the
portal's VM wizard names the network interface, public IP address and
network security group itself, so a Deny on those types would block a
portal VM create. *Unverified*: the wizard was not opened, and no create
was tried. Before adding those types, create a VM in the portal under
Audit and read what the scan says of its children.

## Reading the first scan

Before anyone acts on the first compliance list, read it for what should
not be there:

1. **Names Azure made**: anything in the table above, or shaped like
   it. Add the pattern to the type's exclusions.
2. **Types the rule was never meant for**: a child resource that shares
   a parent's type prefix, or a kind sharing a resource type that needs
   its own pattern.
3. **Resources that predate the convention.** They stay non-compliant
   under Audit, which is the honest record. Each needs a rename, which
   most types refuse, a replacement, or an exemption before its type
   moves to Deny.
4. **Nothing at all for a type**: check the definition's `mode`. Learn
   puts a resource-group rule under `all`, and a definition the CLI
   made with no mode is `indexed` (the skill's step 2).

Then scan again after each change: an updated assignment starts its own
evaluation in about five minutes, or run the on-demand scan in the
background (the skill's step 7).
