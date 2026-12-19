# The GitHub half: plans, reads, writes, findings

Read at the skill's steps 2, 4, 5 and 6. Each line was read on
docs.github.com by its article-body API on the date beside it, else on
2026-11-17; each section names its page, under
`https://docs.github.com/en/`.

## What the plan allows

From `actions/reference/workflows-and-actions/deployments-and-environments`
and `actions/how-tos/deploy/configure-and-manage-deployments/manage-environments`:

| Feature | Public repo | Private, Free | Private, Pro or Team | Private, Enterprise |
| --- | --- | --- | --- | --- |
| Environments | yes | no | yes | yes |
| Deployment branches and tags | yes | no | yes | yes |
| Environment variables | yes | no | yes | yes |
| Required reviewers, wait timer | yes | no | no | yes |
| Disallowing the admin bypass | yes | no | no | yes |

- **On a private repo under Pro or Team, the branch policy is the only
  gate**: required reviewers "are only available for public
  repositories" on Free, Pro and Team. It holds no more than the refs
  it names do: [§ The ref test](#the-ref-test).
- **Making a Free repo private silences its environments**: "any
  configured protection rules or environment secrets will be ignored",
  and they return when it is public again.
- **Administrators bypass by default**: "By default, administrators can
  bypass the protection rules and force deployments". The REST
  environment page documents no field for it, so turning it off is the
  environment's Settings page, where the plan allows.

## Reads

Each runs as the account step 1 printed; a private repo needs the
token's `repo` scope (`rest/deployments/environments`).

```bash
gh api repos/<owner>/<repo> -q '{visibility, owner_type: .owner.type, admin: .permissions.admin, default_branch}'
gh api 'repos/<owner>/<repo>/environments?per_page=100' --paginate -q '.environments[] | {name, rules: [.protection_rules[]? | {type, prevent_self_review, reviewers: [.reviewers[]? | {type, who: (.reviewer.login // .reviewer.slug)}]}], branch_policy: .deployment_branch_policy}'
gh api 'repos/<owner>/<repo>/environments/<environment>/deployment-branch-policies?per_page=100' --paginate -q '.branch_policies[] | {name, type}'
gh api 'repos/<owner>/<repo>/environments/<environment>/variables?per_page=30' --paginate -q '.variables[].name'
gh api 'repos/<owner>/<repo>/actions/variables?per_page=30' --paginate -q '.variables[].name'
gh api repos/<owner>/<repo>/actions/oidc/customization/sub
```

**Each ref a branch policy names is then read by
[§ The ref test](#the-ref-test)**, whose reads are its own.

- **Each list is read whole**, by `--paginate` at its page's largest
  size: unpaged, the environments and branch-policy reads stop at 30
  and the variables reads at 10, their defaults, so a pattern past them
  is never tested (`rest/deployments/environments`,
  `rest/deployments/branch-policies` and `rest/actions/variables`, read
  2026-12-17; the variables reads take 30 at most).
- **`deployment_branch_policy` reads `null` for no restriction**: "To
  allow all branches to deploy, set to null" (`rest/deployments/environments`).
- **An environment name is URL-encoded in a path**: "any slashes in the
  name must be replaced with %2F".
- **The branch-policy list answers 404** while the environment's
  `custom_branch_policies` is false (`rest/deployments/branch-policies`):
  that is "no patterns", not "no environment".
- **The subject read is `coding-ci-workflows.md`'s** § "OIDC subject
  claims", which loads with any workflow file: `use_immutable_subject`
  says which form every credential must spell.

The workflows that name an environment come from a clone of the default
branch: each one's triggers, then its jobs' environments, calls and
any checkout of a pull request's code:

```bash
awk 'FNR==1{p=0} /^[^[:space:]#]/{p=/^.?on.?:/} p{print FILENAME":"FNR":"$0}' .github/workflows/*.y*ml   # each workflow's on: block, whole
grep -n -E '^\s*environment:|^\s*(name|url):|head[._](sha|ref|repo)|github\.event\.(comment|issue|discussion|pull_request|review)|pull/|gh pr checkout|git fetch|download-artifact|^\s*(- )?uses:' .github/workflows/*.y*ml
```

**The triggers are read whole**, never by a list of event names here,
which misses each event it leaves out: the `awk` prints a top-level
`on:` block, quoted or not, inline or nested, to the next top-level key
(observed 2026-12-17, on three scratch workflows and one repo's three).

A job naming an environment in a workflow on an event whose
`GITHUB_REF` is the default branch is [§ Findings](#findings)'
default-branch event to judge. **So is one in
a called workflow, `on: workflow_call`, that such a workflow calls**,
by a job's `uses: ./.github/workflows/<file>`: "the `github` context is
always associated with the caller workflow"
(`actions/reference/workflows-and-actions/reusable-workflows`, read
2026-12-12), so the called job runs under its caller's event and
`GITHUB_REF`. Judge each called workflow by the top-level triggers of
every chain that reaches it, following each caller that is itself
`on: workflow_call` up to its own callers, as calls nest up to ten
levels (same page). A job calling another repo's workflow,
`uses: <owner>/<repo>/.github/workflows/<file>@<ref>`, is not read
here: name any such call under a default-branch event as unread.

## The ref test

**A branch policy holds no more than the refs it names**: it matches
the run's `GITHUB_REF`, never who put the commit there. So for each
`{name, type}` a policy lists, and each pattern step 4 plans, read who
can land a commit on a matching ref unaided, with no second person's
act. **An admin is left out**, as one bypasses the environment's own
rules by default ([§ What the plan allows](#what-the-plan-allows)), so
a repo only admins push to has nothing to find.

**Under `protected_branches: true` a policy lists no pattern**: "Only
branches with branch protection rules enabled can deploy"
(`deployments-and-environments`, read 2026-12-17). Its refs are each
branch
`gh api 'repos/<owner>/<repo>/branches?protected=true&per_page=100' --paginate -q '.[].name'`
prints, each classic rule's `pattern`, for the names a pusher can
still create under it, and each active branch ruleset's `include`
pattern, whose names not yet made are a [residue](#the-residue).

**The test reads and reports, and never calls a ref protected**:
GitHub's pages leave some ways past its rules unsettled, so a promise
of "protected" breaks at each one found later. What it finds decides
what goes ahead:

| The test finds | It reports | Held back |
| --- | --- | --- |
| An account, key or setting that lands a commit unaided | the ref reads open: each, and what lets it through ([§ Findings](#findings)) | that environment's new credential, its variables and its workflow (`SKILL.md` § 6) |
| A read refused, cut short or unread that could hide one, classic protection without `admin` among them | the read, and that an account it answers settles it, or, for one cut short, that no run settles it yet, as below | the same, but not [§ Findings](#findings)' fix, which deletes a live credential |
| A way past no page settles, or on which two disagree | the ref's residue, [below](#the-residue) | nothing once the plan names it; a new credential, until the user's word, where it did not |
| None of the first two | "no way past found among what was read", with the residue | nothing, and the ref passes, once the plan names its residue; else a new credential waits for the user's word, as the row above |

**A way past is found where a page gives the ability and none says a
rule here stops it**, and a residue where no page says whether the
ability exists, or two pages disagree. A credential that already
trusts the subject stays in every row, and is reported. **The user's
yes to the plan covers the residue it names**, so a residue the plan
did not name waits for the user's word before a credential is made.

**The environment's own required reviewers stand behind the ref**: a
commit landed there still waits at the gate for one of them, so the
test finds only a pusher who can approve a run, one named among the
reviewers, or in a team that is, **whatever `prevent_self_review`
reads**: it binds "users who initiate a deployment" ([§ Writes](#writes),
1), not whoever landed the commit, so a pusher approves the run another
account starts from it (`deployments-and-environments`, read
2026-12-17; derived from that line, not run). A team's members are
`gh api 'orgs/<owner>/teams/<slug>/members?per_page=100' --paginate -q '.[].login'`;
refused, count every pusher in.

```bash
gh api 'repos/<owner>/<repo>/collaborators?per_page=100' --paginate -q '.[] | select(.permissions.push) | {login, admin: .permissions.admin, maintain: .permissions.maintain, role: .role_name}'
gh api 'repos/<owner>/<repo>/keys?per_page=100' --paginate -q '.[] | select(.read_only == false) | {id, title}'   # deploy keys that push
gh api repos/<owner>/<repo>/actions/permissions/workflow -q .can_approve_pull_request_reviews   # true: a workflow can approve a pull request
gh api 'repos/<owner>/<repo>/branches?per_page=100' --paginate -q '.[].name'   # the names that exist, for a pattern to match
gh api 'repos/<owner>/<repo>/rules/branches/<branch>?per_page=100' --paginate -q '.[] | {type, ruleset_id, approvals: .parameters.required_approving_review_count, stale_dismissed: .parameters.dismiss_stale_reviews_on_push, last_push: .parameters.require_last_push_approval}'
gh api 'repos/<owner>/<repo>/rulesets?per_page=100' --paginate -q '.[] | {id, name, target, enforcement}'
gh api repos/<owner>/<repo>/rulesets/<ruleset_id> -q '{name, target, include: .conditions.ref_name.include, exclude: .conditions.ref_name.exclude, rules: [.rules[].type], bypass_actors, current_user_can_bypass}'
gh api graphql -f owner=<owner> -f repo=<repo> -f query='query($owner:String!,$repo:String!){repository(owner:$owner,name:$repo){branchProtectionRules(first:100){pageInfo{hasNextPage} nodes{pattern isAdminEnforced requiresApprovingReviews requiredApprovingReviewCount dismissesStaleReviews requireLastPushApproval restrictsPushes blocksCreations allowsDeletions lockBranch matchingRefs(first:100){pageInfo{hasNextPage} nodes{name}} bypassPullRequestAllowances(first:100){pageInfo{hasNextPage} nodes{actor{... on User{login} ... on Team{slug} ... on App{slug}}}} pushAllowances(first:100){pageInfo{hasNextPage} nodes{actor{... on User{login} ... on Team{slug} ... on App{slug}}}}}}}}' -q '.data.repository.branchProtectionRules | {more_rules: .pageInfo.hasNextPage}, .nodes[]'
```

- **Each filter prints one object a line, across pages**: `--paginate`
  runs `-q` on every page, "Each page is a separate JSON array or
  object", so a filter that builds an array prints one a page
  (`gh api --help`, read 2026-12-11).
- **The rules read needs no branch**: "The branch does not need to
  exist; rules that would apply to a branch with that name will be
  returned", at every level, an organization's too, less a ruleset
  whose enforcement is `evaluate` or `disabled`. Its name "Cannot
  contain wildcard characters" (`rest/repos/rules`, read 2026-12-11).
- **A branch's `.protected` is no test**: any ruleset sets it, as the
  list's `protected` filter returns "branches protected by branch
  protections or rulesets" (`rest/branches/branches`, read 2026-12-11);
  it read `true` for one whose only rules were `deletion` and
  `non_fast_forward` (observed 2026-12-11, gh 2.106.1).
- **Classic protection comes by GraphQL**, each rule with its `pattern`
  and the branches it matches, where REST reads one existing branch at
  a time (`graphql/reference/branches`, read 2026-12-11). "only one
  branch protection rule applies" to a branch, beside any number of
  rulesets, and "all applicable rules are enforced" (`about-rulesets`,
  read 2026-12-11).
- **A `true` for `more_rules`, or in a rule's `matchingRefs`,
  `bypassPullRequestAllowances` or `pushAllowances`**, means more exist
  than the first 100 printed: say the classic read is partial, and
  that no run settles it yet, as the read has no cursor, and pass no
  ref on it.
- **Unless the repo's `admin` read `true`, classic protection is
  unread**, whatever the GraphQL read printed ([§ Reads](#reads)): read
  access alone got zero rules, `more_rules` false and exit 0, on two
  public repos whose default branch read `protected: true` with no
  active rule (observed 2026-12-16). So run the rest of this test on
  each branch name and pattern, existing or not, with the rulesets as
  its only rules. Passed so, the ref passes, as a classic rule only
  adds to them. **Wherever it would read open instead, report "no
  ruleset protects it, and classic protection is unread: an admin's run
  settles it"**, bar a ref its rulesets, taken together, fail to
  pass only for a refused read, whose report is the bypass bullet's,
  below. That is neither a pass, so the ref holds back what an open one
  does (`SKILL.md` § 6), nor an open finding, so
  [§ Findings](#findings)' fix, which deletes a live credential, is not
  given. A tag is no part of this: classic rules
  cover branches only (`about-protected-branches`, read 2026-12-17).
- **The collaborators read takes write access**, and a classic token's
  `read:org` (`rest/collaborators/collaborators`, read 2026-12-11):
  refused, say who can push is unread, and count no one out.
- **It prints one role an account, its highest**: `role_name` is "the
  highest role assigned to the collaborator after considering all
  sources of grants", where `permissions` holds only the base role's
  (`rest/collaborators/collaborators`, read 2026-12-17). A role other
  than `read`, `triage`, `moderate`, `write`, `maintain` or `admin` is
  an organization's custom role, which may hold "Bypass branch
  protections": that passes each classic rule whose `isAdminEnforced`
  reads false, as an admin does (`about-protected-branches`, read
  2026-12-17), so count its holder through each such rule, as found,
  though no read here shows the role holds it: an unread fact counted
  as found, not held, as a refused team read counts every pusher in
  (above), so [§ Findings](#findings) says such a holder may get the
  token. What else
  the role holds, and a role an account holds beside its highest, no
  read here lists: a [residue](#the-residue).
- **Pushers are more than collaborators.** A deploy key not
  `read_only` pushes, and "can perform the same actions as an
  organization member with admin access, or a collaborator on a
  personal repository" (`rest/deploy-keys/deploy-keys`, read
  2026-12-12); refused, say the deploy keys are unread and pass no ref
  on them. Count each as an account with push, and, on an
  organization's repo, through what an admin bypasses, a classic rule
  whose `isAdminEnforced` reads false and a ruleset whose bypass list
  holds the admin role, as that page gives it an admin's actions. An
  app with `contents: write` pushes too, and no read here lists a
  repo's apps: a [residue](#the-residue).

| What applies to the ref | Who lands a commit unaided |
| --- | --- |
| Nothing, or only rules that name no person: `deletion`, `non_fast_forward`, `required_status_checks` and the like | every account with push |
| A `pull_request` rule, or classic required reviews, at 0 approvals | every account with push |
| The same, at 1 approval or more, where an approval outlasts a later push and the last push's approval is not required | every account with push, once any change in its pull request is approved |
| The same, with stale approvals dismissed but the last push's approval not required | every account with push, by its own push to another's pull request, which it then approves |
| The same, with the last push's approval required | its bypass actors |
| An `update` rule | its bypass actors |
| Classic `restrictsPushes` | its `pushAllowances`; a maintainer outside them is a [residue](#the-residue) |
| Classic `lockBranch` | no one |

A pull request "doesn't necessarily have to be approved, but it must be
opened", so at 0 approvals a pusher merges their own; an approval
that outlasts a push lets one be "hijacked", "where unapproved content
is added to approved pull requests"; under `update`, "only users with
bypass permissions can push" (`available-rules-for-rulesets`, read
2026-12-11). Under classic
restrictions "only users, teams, or apps that have been given
permission can push" (`about-protected-branches`, read 2026-12-11).

**Dismissing stale approvals holds the author alone**: only "Pull
request authors cannot approve their own pull requests"
(`approving-a-pull-request-with-required-reviews`, read 2026-12-12), so
an account that pushes to another's pull request, a teammate's or
Dependabot's, approves it itself and merges. Requiring the last push's
approval takes "an approval from someone other than the last person to
push to a branch" (`available-rules-for-rulesets`, read 2026-12-12),
which no pusher gives its own push. Who the last pusher is where a
pusher's workflow pushed to another's pull request by `GITHUB_TOKEN`,
as github-actions[bot], no page found says (searched 2026-12-17): a
[residue](#the-residue).

**A workflow can give it for them**: where
`can_approve_pull_request_reviews` reads true, the setting "Allow
GitHub Actions to create and approve pull requests" lets `GITHUB_TOKEN`
approve them (`managing-github-actions-settings-for-a-repository`,
read 2026-12-12), so a pusher's own workflow, run from its pull
request's merge commit (`securely-using-pull_request_target`, read
2026-12-12), approves it as github-actions[bot], not as the last
pusher. The REST page says enabling it "can be a security risk"
(`rest/actions/permissions`, read 2026-12-12). No page says that
approval counts for less than another's, so it is found: while the
setting reads true, read every `pull_request` row as its 0-approval
row. Refused, say it is unread, and read them so too.

- **Every rule that applies must let an account through**: one that
  bypasses a ruleset is still held by a second ruleset's rule, or a
  classic one.
- **A bypass counts in any mode**, `pull_request` too, whose actor
  "can then choose to bypass any branch protections and merge that
  pull request" (`creating-rulesets-for-a-repository`, read
  2026-12-11). The admin role and `OrganizationAdmin` are admins; name
  every other actor, a write or maintain role, a team, an app, a deploy
  key. A `RepositoryRole` prints a number, `5` the admin role (observed
  2026-12-17, against GraphQL's `repositoryRoleName` for the same
  ruleset); name any other by that field, and count it as no admin.
  `bypass_actors` "is only returned if the user making the API
  request has write access to the ruleset" (`rest/repos/rules`): where
  the read gives none, as against an empty list, say the bypass list
  is unread, and never pass the ref on it. **Where the rules that
  apply to a branch or tag, every ruleset's and any classic one read,
  do not pass it, but together would had each refused read shown no
  way through**, this one, the deploy keys' or
  `can_approve_pull_request_reviews`, the ref is not open either, nor
  is it known that no ruleset protects it: in place of either, name
  each read refused and say that an account it answers settles it.
  Two rules can be this case where neither protects the ref alone: a
  `pull_request` rule that would hold every pusher but for a refused
  read, and another rule's hold on deletion. Until the rules that apply
  pass it, the ref holds back what an open one does: a new
  credential, the variables and the workflow (`SKILL.md` § 6). A
  credential that already trusts it stays.
- **A name not yet created reads open**, whatever else covers it,
  unless a `creation` rule does, "only users with bypass permissions
  can create branches or tags whose name matches", or a classic rule
  with `blocksCreations`, which still lets its `pushAllowances` create
  it (`about-protected-branches`, read 2026-12-12), so they count as
  its bypass actors: else anyone with push creates the branch and
  deploys from it. That is a literal name the branches read lacks, and
  every pattern, which always matches names nobody has made. No page
  says a `pull_request` rule holds a matching branch's creation, so it
  stops nothing here (read 2026-12-11). With
  classic protection unread, as above, such a branch name or pattern,
  where no `creation` rule covers it, gets that report, not open.
- **An existing branch reads open by its deletion too**: a pusher that
  can delete it pushes the name again, a creation, at a commit of its
  own. So it passes on a `pull_request`, `update` or `restrictsPushes`
  row only where a `deletion` rule also covers it, "only users with
  bypass permissions can delete branches or tags whose name matches"
  (`available-rules-for-rulesets`, read 2026-12-12), or a `creation`
  rule, or a classic rule with `blocksCreations`, or a classic rule
  whose `allowsDeletions` reads false, as one
  does by default (`about-protected-branches`, read 2026-12-12), each
  with no bypass but an admin's, a `blocksCreations` rule's
  `pushAllowances` counting as its bypass. **The default branch is no
  part of this**: to delete it, "choose a new default branch first"
  (`pull-requests/how-tos/commit-changes/managing-branches-within-your-repository`),
  and changing it takes "admin access to a repository"
  (`changing-the-default-branch`), both read 2026-12-17.
- **A pattern takes two reads**: each existing branch it matches, as a
  name of its own, then, for the names not yet made, each active
  ruleset whose `include` holds the pattern as `refs/heads/<pattern>`,
  a wider one or `~ALL`, and whose `exclude` cuts none of it. That
  cover is judged by reading two patterns, a
  [residue](#the-residue): the rules read of one made-up matching name
  supports it and proves one name.
- **A `type: tag` policy reads the rulesets whose `target` is `tag`**,
  as no rules read takes a tag: it passes only where, for `creation`
  and for `update` each, an active one covering the pattern holds it
  and no account, key or app but an admin bypasses every one that does.
  Else, bar a refused read as above, it reads open, with the repo's
  `admin` or without: anyone with push tags a commit of their own, or
  moves a tag, and deploys.

### The residue

**The residue is each way past that no read here settles and no page
decides**, so it holds nothing back once the plan names it: the plan
names it per ref, with what the plan's fix would leave, and the report
names it again. One the plan did not name holds a new credential back
until the user's word. Name each that applies:

- **An app with `contents: write`**: no read here lists a repo's apps.
- **A workflow's push, where the ref passes on the last push's
  approval**: a pusher's workflow pushes by `GITHUB_TOKEN` to another's
  pull request, which the pusher then approves, if github-actions[bot]
  is the last pusher (above).
- **A maintainer outside a classic `restrictsPushes` rule's
  `pushAllowances`, where that rule is what holds them**:
  `repository-roles-for-an-organization` gives Maintain "Push to
  protected branches", where `about-protected-branches` lets only those
  given permission push (both read 2026-12-17). Name each by the
  collaborators read's `maintain`.
- **A pattern's names not yet made**, judged by reading two patterns
  (above).
- **A custom role's other permissions, and a role beside an
  account's highest** (above), on every repo an organization owns,
  whether or not the collaborators read prints a custom role, since
  roles add up and a team's may sit behind a built-in highest: such
  as the Repository and Actions permissions
  `about-custom-repository-roles` lists, "Push commits to protected
  branches", "Edit repository rules", "Manage environments", "Manage
  deploy keys", "Manage GitHub Actions general settings", "Manage
  runners" and "Create protected tags" among them (read 2026-12-17).
  "Manage runners" lands no commit: its holder can add a self-hosted
  runner, and "a self-hosted runner that matches all the assigned
  labels will then be eligible to run the job", the OIDC token it asks
  for included; one made `--no-default-labels` carries only labels its
  maker picks, so no `runs-on` read rules it out (`use-in-a-workflow`,
  read 2026-12-17). Name each holder of a custom role the read prints,
  and the role.
- **On an organization's repo, an organization role over its
  runners**, which reaches what "Manage runners" does: the predefined
  "CI/CD admin" grants "admin access to manage Actions policies,
  runners, runner groups", and a custom organization role's "Manage
  organization runners and runner groups" gives "Access to create and
  manage GitHub-hosted runners, self-hosted runners, and runner groups"
  (`permissions-of-predefined-organization-roles`,
  `about-custom-organization-roles`, read 2026-12-17). Its holder's
  runner can take the job on each repo a runner group it registers one
  in lets in, and one registered with no group joins the default group
  (`manage-access`, read 2026-12-17). A custom organization role can
  also carry the repository permission "Manage runners", on "all
  current and future repositories in the organization"
  (`about-custom-organization-roles`, read 2026-12-17). Listing who
  holds a role, its users or its teams, takes "an administrator for the
  organization" and `admin:org` (`rest/orgs/organization-roles`, read
  2026-12-17), a read no step here makes: name the roles on every repo
  an organization owns, their holders unread.
- **Under `protected_branches: true`, a branch only a ruleset covers**,
  made or not: no page says whether it counts as protected there.

## Writes

Each waits for the plan's yes, in this order, and each is read back by
the reads above.

**1. The environment, with its branch policy switched to patterns**
(`rest/deployments/environments`, `PUT`). `protected_branches` and
`custom_branch_policies` must be opposite, or the call fails 422:

```bash
gh api -X PUT repos/<owner>/<repo>/environments/<environment> --input - <<'EOF'
{"deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true}}
EOF
```

Where the plan allows reviewers, the same body carries them, each by
numeric `id` and `type` `User` or `Team`, at most six, one approval
enough:

```json
{"deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true},
 "reviewers": [{"type": "User", "id": 123456}], "prevent_self_review": false}
```

`gh api users/<login> -q .id` gives a user's `id`. **Set
`prevent_self_review` only with a second reviewer**: with it, "users
who initiate a deployment cannot approve the deployment job, even if
they are a required reviewer", so a sole reviewer who also runs the
deploy could never approve it. It binds who starts the run, never who
landed its commit, so it keeps no pusher among the reviewers from
approving ([§ The ref test](#the-ref-test)).

**`protected_branches: true` is weaker than it reads**: "If no branch
protection rules are defined for any branch in the repository, then all
branches can deploy." The plan names patterns instead.

**2. Each branch or tag pattern** (`rest/deployments/branch-policies`,
`POST`), matched against the run's `GITHUB_REF` by Ruby's
`File.fnmatch`, where `*` does not match `/`; a duplicate answers 303:

```bash
gh api -X POST repos/<owner>/<repo>/environments/<environment>/deployment-branch-policies -f name=main -f type=branch
```

A wildcard pattern matches names nobody has made yet; whether a literal
name must exist when its policy is written, no page says. Either way
[§ The ref test](#the-ref-test) reads such a name as open unless a
creation rule covers it.

**3. The environment's variables** (`rest/actions/variables`), visible
only to jobs that reference the environment. An existing one is a
`PATCH` of `…/variables/<name>`:

```bash
gh api -X POST repos/<owner>/<repo>/environments/<environment>/variables -f name=AZURE_CLIENT_ID -f value=<client-id>
gh api -X POST repos/<owner>/<repo>/environments/<environment>/variables -f name=AZURE_TENANT_ID -f value=<tenant-id>
gh api -X POST repos/<owner>/<repo>/environments/<environment>/variables -f name=AZURE_SUBSCRIPTION_ID -f value=<subscription-id>
```

**Variables or secrets is the user's call.** GitHub's Azure page and
Learn's store the three IDs as secrets; `azure/login`'s README shows
`vars.*` and calls the client ID "effectively a username", masking it
in logs by default while `tenant-id` and `subscription-id` print
(`Azure/login` README, read 2026-11-17). A job with no subscription
passes `allow-no-subscriptions: true` instead of the third.

## Findings

Each prints with why and fix in the report, as `audit-repo`'s do.

- **An environment any branch can deploy from**: `branch_policy` null,
  or `protected_branches: true` in a repo with no protected branch.
  Where a credential trusts its subject, every branch's job, and every
  `workflow_dispatch` run against a branch, gets the identity. Fix:
  write 1 and 2.
- **A branch policy naming a ref a non-admin can commit to unaided**,
  or a `protected_branches: true` policy letting one deploy, by
  [§ The ref test](#the-ref-test), the environment's own reviewers
  weighed: each such account deploys, by a push or an edit to the
  workflow there: a client repo's `production` named `main`, which had
  no protection, no ruleset and 5 accounts able to push (2026-12-11).
  Name the accounts and keys, or their count, and what lets them
  through: no rule, a pull request rule at 0 approvals, an approval
  that outlasts a push, a pusher's own approval of another's pull
  request, a workflow's approval, a bypass, a custom role, a name not
  yet created. Fix: a required reviewer where the plan allows one, with
  no pusher but an admin among the reviewers; else a new ruleset on the
  ref, by the steps below; under `protected_branches: true`, write 1
  and 2 first, so the test reads the patterns. **Where
  `can_approve_pull_request_reviews` reads true, or its read was
  refused, the ruleset's fix also clears "Allow GitHub Actions to
  create and approve pull requests"** under the repo's Settings,
  Actions, General, Workflow permissions, or the organization's, where
  it is set there: while it is on, no `pull_request` rule passes the
  ref, and the read-back reads open again. Where a credential already
  trusts the environment's subject, each such account gets the
  identity's token now, and still does if the fix is declined; a
  custom role's holder, or an account counted in on a refused team or
  collaborators read, may. Delete the credential, and make it again
  once the test finds no way past.

  **The ruleset is the user's to make on the settings page**: this
  skill gives no `gh api` call that creates or edits one. A new ruleset
  leaves any already on the ref as it is: "the most restrictive version
  of the rule applies" (`about-rulesets`, read 2026-12-12). **Say first
  what it stops**: every pusher then lands on a branch by an approved
  pull request, and, for a tag or a wildcard pattern, only the bypass
  list makes a new matching ref, so a release a person or a workflow
  cuts without bypass then fails, and with no one listed nobody makes
  one. The steps (`creating-rulesets-for-a-repository` and
  `available-rules-for-rulesets`, read 2026-12-12):

  1. The repo's Settings, Rulesets in the left sidebar, New ruleset,
     then New branch ruleset, or New tag ruleset for a `type: tag`
     policy.
  2. A name, and the enforcement status Active, by the control the
     page's step names Disabled.
  3. Bypass list: the repository admin role alone, or no one. **On an
     organization's repo holding a write deploy key, the test counts
     the key through the admin role**, so there the list is no one, or
     the key is deleted first, named by its title, which stops
     whatever pushes with it: the fix says so, and the user is asked
     what that is, in a second question of the plan's
     `AskUserQuestion` call (`SKILL.md` § 4), or, for a fix only the
     report gives (§ 8), before the key is deleted, and the key is added
     again read-only where it is still needed, since "Deploy keys are
     immutable"
     (`rest/deploy-keys/deploy-keys`, read 2026-12-17); and for a tag
     or a wildcard, where no one on the list leaves nobody to cut a
     release, the key goes first.
  4. Target branches or tags: Add a target, Include by pattern, the
     policy's pattern as it reads.
  5. For a branch, Restrict creations, Restrict deletions, selected by
     default, and Require a pull request before merging with Required
     approvals 1 and Require approval of the most recent reviewable
     push; for a tag, Restrict creations and Restrict updates.
  6. Create, then read the ref again by
     [§ The ref test](#the-ref-test).

  Where the clone keeps `.github/repo-settings.json`, `audit-repo`'s
  settings export brings it up to date.
- **A job naming the environment under a default-branch event**: an
  event whose row in the events page's tables gives `Default branch`
  as its `GITHUB_REF`
  (`actions/reference/workflows-and-actions/events-that-trigger-workflows`,
  read 2026-12-17), so the job passes a policy naming it whoever
  started the event. **An account with no push starts these**, on a
  public repo anyone: `pull_request_target`, a fork's pull request;
  `issues`, `issue_comment`, `discussion` and `discussion_comment`;
  `fork` and `watch`; `gollum`, where the wiki lets anyone edit, as it
  does not by default (`changing-access-permissions-for-wikis`, read
  2026-12-17); `workflow_run`, after a workflow one of these, a
  `pull_request`, a `pull_request_review` or a
  `pull_request_review_comment` started; and `check_run`, `check_suite` and `status`,
  where an app reports checks on a fork's pull request. Each is a
  finding. The table's others, such as `schedule`,
  `repository_dispatch`, `label` or `delete`, a pusher, a triager, an
  app or the clock starts: name
  who, and it is a finding only where the job runs code or event text
  as below. Where it
  checks out or fetches a pull request's code, by its `head.sha`,
  `refs/pull/<n>/merge`, a `git fetch` of `pull/<n>/head`,
  `gh pr checkout` or a fork's artifact, and runs it, that code runs
  with the identity's token: "Any event that
  runs with secrets can introduce a pwn request if it checks out or
  downloads and executes untrusted code"
  (`actions/reference/security/securely-using-pull_request_target`,
  read 2026-12-12). Fix: deploy only from a job under `push` or
  `workflow_dispatch`, or run no pull request's code in a job that
  names the environment.

  **Two more ways in are named, not tested**: the step 2 grep's lines
  show them, and the finding reports each it shows, with its fix. Text
  from the event, `${{ github.event.comment.body }}`, a pull request's
  `title` or `github.head_ref`, written into a `run:` step runs as code:
  such contexts "should be treated as potentially untrusted input"
  (`actions/concepts/security/script-injections`, read 2026-12-12);
  fix, pass it through `env:`. And a deploy job's `uses:` naming an
  action or another repo's workflow by a tag or branch runs whatever
  that ref holds next, as "a tag can be moved or deleted if a bad actor
  gains access to the repository storing the action"
  (`actions/reference/security/secure-use`, read 2026-12-12); fix, pin
  it to a full-length commit SHA. The ref test reads neither.
- **An environment a workflow names that does not exist**: "Running a
  workflow that references an environment that does not exist will
  create an environment with the referenced name", with no protection
  rules, and "Anyone that can edit workflows in the repository can
  create environments via a workflow file". Fix: write 1 and 2 before
  the workflow lands, and before any credential trusts the name.
- **A credential trusting a deleted environment's subject**: deleting
  an environment "will delete all secrets and protection rules
  associated with the environment", so the next run that names it
  re-creates it open. Fix: write 1 and 2 again, or delete the
  credential.
- **One identity trusting a protected and an unprotected environment**:
  a job in the open one holds a token good for the protected one's
  grants. Fix: one identity per environment where a reviewer or a
  branch policy protects one.
- **Reviewers the plan does not allow**: a private repo off Enterprise
  holds none, so the plan says the branch policy is the only gate.
- **A credential spelled in the other subject form**: never matches,
  as `coding-ci-workflows.md` says.
