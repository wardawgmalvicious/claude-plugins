# The GitHub half: plans, reads, writes, findings

Read at the skill's steps 2, 4 and 5. Every line was read on
docs.github.com by its article-body API on 2026-11-17; each section
names its page, under `https://docs.github.com/en/`.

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
  repositories" on Free, Pro and Team.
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
gh api repos/<owner>/<repo> -q '{visibility, owner_type: .owner.type, admin: .permissions.admin}'
gh api repos/<owner>/<repo>/environments -q '.environments[] | {name, rules: [.protection_rules[]?.type], branch_policy: .deployment_branch_policy}'
gh api repos/<owner>/<repo>/environments/<environment>/deployment-branch-policies -q '.branch_policies[] | {name, type}'
gh api repos/<owner>/<repo>/environments/<environment>/variables -q '.variables[].name'
gh api repos/<owner>/<repo>/actions/variables -q '.variables[].name'
gh api repos/<owner>/<repo>/actions/oidc/customization/sub
```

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
branch:

```bash
grep -n -E '^\s*environment:|^\s*(name|url):|workflow_dispatch|pull_request' .github/workflows/*.y*ml
```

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
deploy could never approve it.

**`protected_branches: true` is weaker than it reads**: "If no branch
protection rules are defined for any branch in the repository, then all
branches can deploy." The plan names patterns instead.

**2. Each branch or tag pattern** (`rest/deployments/branch-policies`,
`POST`), matched against the run's `GITHUB_REF` by Ruby's
`File.fnmatch`, where `*` does not match `/`; a duplicate answers 303:

```bash
gh api -X POST repos/<owner>/<repo>/environments/<environment>/deployment-branch-policies -f name=main -f type=branch
```

Whether a pattern may name a branch not yet created is unverified: no
page says.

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
