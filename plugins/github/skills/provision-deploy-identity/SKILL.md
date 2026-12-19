---
name: provision-deploy-identity
description: "Sets up and audits the identity a GitHub Actions deploy job signs in to Azure and Entra with: the repo's deployment environments and the federated credential that trusts one. Reads the repo's visibility, each environment's reviewers, deployment-branch policy and variables, the workflows that name one and the OIDC subject form, and flags an environment any branch can deploy from, one a workflow would create unprotected, and one identity shared by a protected and an open environment. Splits the work by the tenant's authorizationPolicy and the user's roles: the GitHub steps as the repo's owner or admin, a user-assigned managed identity where the user holds Contributor, an app registration where the policy or a role allows, else steps for an Entra admin with the exact subject. Writes environments, branch policies and ID variables on a yes, each environment before the credential that trusts it, and approves or rejects a waiting deployment on the user's word. Assigning the identity's Azure role is out of scope."
when_to_use: "Use when wiring a GitHub Actions workflow to Azure or Entra by OIDC (azure/login, a federated credential, no secret), creating or protecting a deployment environment, adding required reviewers or a deployment-branch policy, setting AZURE_CLIENT_ID and AZURE_TENANT_ID, approving a waiting deployment, preparing steps for an Entra admin when users cannot register apps, or asking why any branch or a workflow_dispatch run can deploy to production. Not for the role itself (access) or a Fabric workspace role."
argument-hint: "[owner/repo] [environment...]"
disable-model-invocation: false  # model-invocable: a session wiring azure/login must find it; every write waits for the user's yes below, as audit-repo's do
model: inherit
effort: xhigh  # the plan and the split carry the judgment, a security boundary; drops to high once a cold arm at high passes
---

# Provisioning a deploy identity

A deploy job signs in by OIDC: GitHub mints a token whose subject names
the job's environment, and a federated credential on an Entra identity
trusts that subject. Each half has its own admin, the repo's and the
tenant's, and this skill sets up both in the order that keeps the gate
shut. **The environment is the whole gate, and by default it is none**:

- **A subject naming an environment names no branch.** A job that
  references an environment gets
  `repo:<owner>/<repo>:environment:<name>` whatever branch it ran from
  (docs.github.com `actions/reference/security/oidc`, read 2026-11-17).
- **An environment restricts no branch until a policy is set**: the
  REST API's `deployment_branch_policy` is null "to allow all branches
  to deploy" (`rest/deployments/environments`, read 2026-11-17), and
  one a workflow creates "will not have any protection rules"
  (`manage-environments`, below).
- **A workflow naming a missing environment creates it open**, and
  "Anyone that can edit workflows in the repository can create
  environments via a workflow file" (`actions/how-tos/deploy/configure-and-manage-deployments/manage-environments`,
  read 2026-11-17).
- **Once a workflow has run, `workflow_dispatch` runs it against any
  branch** by API or CLI, as that branch's last commit holds it
  (`actions/reference/workflows-and-actions/events-that-trigger-workflows`,
  read 2026-11-17).

So an environment exists, with a branch policy, before any credential
trusts its subject.

Past [references/github-half.md](references/github-half.md) and
[references/naming.md](references/naming.md), docs.github.com by its
search,
`curl -s 'https://docs.github.com/api/search/v1?query=<q>&language=en&client_name=x'`
(no `client_name`: 400), then a hit's body,
`curl -s 'https://docs.github.com/api/article/body?pathname=<hit url>'`;
then Learn, by `microsoft-learn-mcp`'s search and fetch. A live page
that contradicts a line here wins: say so, act on the page, and route
the fix by `capture-learning`, bar a dated measured line that names the
page it overrules and the call that measured it, which a page changed
since its date sends back to re-measure. An observed claim is cited or
marked pending a doc check, and stands, marked observed, only where no
page covers it.

The arguments are the repo, `owner/name`, defaulting to the clone's
origin, and the environments to set up, such as `production`. **An
organization's, tenant's or identity's names go into no file in any
repo but its own**: the report and the admin's steps stay in the
conversation, and step 6's `credential.json` and step 7's `reason.txt`
sit in the session's scratchpad until their calls return.

## Scope

**Guaranteed, for what this skill plans and writes**: each is a stop,
and the first two hold the credential back.

- **The environment before the credential**: it exists, its branch
  policy set to patterns and read back, before any credential trusts
  its subject.
- **Every ref a pattern names is read by
  [§ The ref test](references/github-half.md#the-ref-test)** before its
  credential is made or an admin's steps for it go out, the
  environment's own reviewers weighed: each account, key or setting but
  an admin's that it finds landing a commit there unaided holds the
  credential back, and so does a read refused, partial or unread that
  could hide one. What the ref test's reads do not list, or no page
  settles, is named in the plan the user says yes to, and no ref is
  called protected.
- **One identity per environment** where one is protected and another
  is not, its subject spelled in the form the repo's OIDC read names,
  and no name another object holds.
- **Nothing written without its yes**, or as an account step 1 did not
  print; no secret value passes through the session, and no call here
  writes a ruleset.

**Named and reported, never tested**: each is a finding with its fix,
and none holds a credential back.

- Each finding of [§ Findings](references/github-half.md#findings) on
  what the repo and tenant already hold, past what a guarantee above
  holds for an environment the plan sets up.
- A job naming the environment under a default-branch event, a called
  workflow's included, and any pull request code it runs.
- Event text written into a `run:` step, and an action or another
  repo's workflow called by a tag or branch.
- What no read here lists: another repo's called workflow. An app with
  `contents: write` is the ref test's
  [residue](references/github-half.md#the-residue) instead.

**Out of scope**, neither tested nor reported:

- **The identity's grants**: an Azure role is `access`'s, a Fabric
  workspace role or tenant setting the product's skill.
- **An admin's reach**: an admin is trusted, as the ref test leaves
  one out, and bypasses the environment's rules unless the plan allows
  turning that off.
- **What a deploy job runs past the lines above**: an action pinned by
  SHA, the runner and a self-hosted runner's host, `GITHUB_TOKEN`'s
  other permissions, secrets other than the three IDs. A role that can
  put the job on a runner of its holder's, a custom role's "Manage
  runners" or an organization's runner roles, is the ref test's
  [residue](references/github-half.md#the-residue) instead.
- **An account's own security**: a stolen token or key, SSO,
  two-factor.
- **Policy the reads do not return**: an organization's or
  enterprise's Actions policy, a custom deployment protection rule.
- **A wait timer**, which delays a deploy and gates no one.
- **Change after the run**: a ruleset removed or a pusher added later
  reads open only at the skill's next run.
- **Any provider but Entra, and any login but OIDC**: a client secret
  or certificate is never created here.

## 1. Pick the account

`gh` can act as an account other than the one meant, and a 404 or
`Could not resolve to a Repository` from the wrong one looks exactly
like a missing repo. Name the account this session's `gh` acts as:

```bash
git config user.name   # the account a per-identity gh wrapper picks here
gh api user -q .login
```

**Configuring an environment takes the repo's owner, or `admin` on an
organization's repo** (`manage-environments`, read 2026-11-17); its
variables take collaborator access (`rest/actions/variables`, read
2026-11-17). Every
`gh` call below runs as the login printed here. **Leave `gh auth
refresh` and `gh auth switch` to the user.**

For the Entra half, check the tenant before any `az` call:

```bash
az account show --query '{tenant: tenantId, subscription: id, user: user.name}'
```

## 2. Read the GitHub half

Read only, by the commands in
[references/github-half.md § Reads](references/github-half.md#reads):
the repo's visibility and the account's admin flag, each environment's
protection rules and branch policy, its branch patterns, the
environment and repo variables, the OIDC subject form, and the
workflows that name an environment, with their triggers. Then, for
each ref a branch policy names, or `protected_branches: true` lets
deploy, its
[§ The ref test](references/github-half.md#the-ref-test): who can
push, deploy keys included, whether a workflow can approve a pull
request, the rules and classic protection on the ref, each ruleset's
bypass list, and the environment's own reviewers.

**A private repo's plan decides what a gate can hold**: on Free there
are no environments, and on Pro or Team no required reviewers, so the
branch policy is the only gate (its § "What the plan allows"), as
strong as the refs it names. The plan is the owner's: ask where the
repo is private and the reads cannot settle it.

Report each finding in
[§ Findings](references/github-half.md#findings) with its why and fix:
an environment any branch can deploy from, a branch policy naming a
ref a non-admin can commit to unaided, with the ref test's residue, a
deploy job under a default-branch event that someone without push can
start, or that runs a pull request's code or event text, an
environment a workflow
names that does not exist, a credential trusting a deleted environment, one
identity across a protected and an open environment, reviewers the
plan does not allow, and a credential in the other subject form.

**Where an identity already exists, read its credentials too**, so the
shared-identity finding can be judged (Learn,
`workload-identity-federation-create-trust` and its user-assigned
managed identity page, read 2026-11-17):

```bash
az ad app federated-credential list --id <app-id>
az identity federated-credential list --identity-name <identity> --resource-group <rg>
```

## 3. Read the split

Who can make each piece decides who does each step. Read the tenant's
policy:

```bash
az rest --method GET --url https://graph.microsoft.com/v1.0/policies/authorizationPolicy --query defaultUserRolePermissions.allowedToCreateApps
```

Its least privilege is `Policy.Read.All`
(Learn, `graph/api/authorizationpolicy-get`, read 2026-11-17); a 403
there is a question for the admin, not a no. `allowedToCreateApps` is
the admin center's *Users can register applications*
(`graph/api/resources/defaultuserrolepermissions`, read 2026-11-17).

| Step | Who can |
| --- | --- |
| Environments, branch policies, reviewers | the repo's owner, or an organization repo's admin |
| Environment variables | a collaborator |
| A user-assigned managed identity and its federated credential | Contributor or Owner, on the identity's resource group |
| An app registration | anyone, while `allowedToCreateApps` is true; else Application Developer, Application Administrator, Cloud Application Administrator, Global Administrator or Hybrid Identity Administrator |
| An app's federated credential | the app's owner, or Application, Cloud Application, Global or Hybrid Identity Administrator |

From Learn, read 2026-11-17: `workload-identity-federation-create-trust-user-assigned-managed-identity`
("your account needs the Contributor or Owner role assignment"; none on
a system-assigned identity), `cli/azure/azure-cli-sp-tutorial-1` (the
five roles), `entra/identity/role-based-access-control/permissions-reference`
(only Application Developer is added as the owner of what it creates)
and `workload-identity-federation-create-trust` (the app's owner or
four roles).

**The policy governs app registrations alone**: a user with
`allowedToCreateApps` false who holds Contributor on a resource group
can still make a user-assigned managed identity and its credential,
where the target accepts a managed identity. Which identity a target
accepts, and the role it then needs, is the `access` skill's, where it
is installed; the user says which directory roles they hold,
active or eligible.

## 4. Plan, in one question

Put the whole plan to the user by one `AskUserQuestion`, a table per
environment:

- **Its branch and tag patterns**, `main` by default, matched against
  `GITHUB_REF`, where `*` does not match `/`, **each read by
  [§ The ref test](references/github-half.md#the-ref-test) before it
  goes in the plan**. Where one reads open, the plan says the pattern
  gates nothing yet, names who can commit there, and puts the fix
  first, before any credential, as
  [§ Findings](references/github-half.md#findings) spells it: a
  required reviewer where the plan allows one, else a new ruleset on
  the ref, which the user makes by the settings-page steps there and
  the ref test then reads back. **This skill writes no ruleset and
  gives no command that writes one**, never a `gh api` ruleset call.
  **A fix the user declines holds back that environment's new
  credential, its variables and its workflow**, while one that already
  trusts its subject goes on trusting it: the plan says which, and
  step 8 reports the finding. Where a ref is held on a read refused,
  partial or unread, the plan names the read and who can settle it,
  or, for a partial read, that no run settles it yet, and says that
  environment's new credential, its variables and its workflow wait
  for it. **The plan
  names each ref's
  [residue](references/github-half.md#the-residue)**, and the residue
  its fix would leave, such as a
  workflow's push under the last push's approval: the user's yes covers
  what it names.
- **Its reviewers**, where the plan allows them, and
  `prevent_self_review` only with a second reviewer.
- **Its identity**: a user-assigned managed identity, an app
  registration, or an existing one, and who makes it, from step 3.
  **One identity per environment where one is protected and another is
  not**, since a job in the open one would hold a token good for the
  protected one's grants.
- **Its names**, by [references/naming.md](references/naming.md), read
  before the plan: a managed identity `id-<repo>-deploy-<env>`, an app
  registration `app-<repo>-deploy-<env>`, its federated credential
  `github-<repo>-<env>`, `production` written `prod`. **The tenant's
  own pattern wins** where its existing identities show one, which the
  plan says; an existing identity keeps its name, and a name another
  object holds is never proposed.
- **Its subject**, spelled in the form step 2 read, such as
  `repo:<owner>/<repo>:environment:production` or the immutable
  `repo:<owner>@<owner-id>/<repo>@<repo-id>:environment:production`.
- **Its variables**, `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and
  `AZURE_SUBSCRIPTION_ID` on the environment, or secrets on the user's
  word ([§ Writes](references/github-half.md#writes), 3, says what each
  shows).

## 5. Write the GitHub half

On the yes, in [§ Writes](references/github-half.md#writes)' order:
the environment with `custom_branch_policies`, then each pattern, each
read back by step 2's reads before the next. **This comes before any
credential**: until the environment holds its patterns, a credential
trusting its name trusts every branch. The variables wait for the
identity's client ID, after step 6.

The administrator bypass, where the plan allows turning it off, is the
environment's Settings page: no REST field for it is documented.

## 6. The Entra half

**No credential is made for an environment while one of its patterns
reads open or is held**: first read each pattern step 4 found open, or
held back on a refused, partial or unread read, by
[§ The ref test](references/github-half.md#the-ref-test) again, after
the user's fix, and go on for that environment only where the test
finds no way past in any, nor a refused, partial or unread read that
could hide one; a residue the plan did not name is put to the user
first. One
still open or held, or a fix declined, holds back that
environment's credential, its variables and step 7's workflow, for
step 8's report, and an admin's steps for it are not sent. **A
credential that already trusts its subject stays, and nothing else
goes ahead**. Where the ref reads open, it goes on trusting the open
ref, so step 8 reports it by the ref-test finding of
[§ Findings](references/github-half.md#findings), whose fix deletes it
until the test finds no way past. Where the ref is held on a refused,
partial or unread read, step 8 reports the read and who can settle it,
or that no run settles a partial one yet, and that held read brings
no fix that deletes the credential; an open pattern's finding in the
same environment still does. Either way the variables and the
workflow wait as they would for a new one.

**Where the user can make it**, the commands are Learn's
(`workload-identity-federation-create-trust` and its user-assigned
managed identity page, read 2026-11-17); the issuer and audience are
fixed, and the subject is step 4's, exactly:

```bash
az identity federated-credential create --name <credential> --identity-name <identity> --resource-group <rg> --issuer 'https://token.actions.githubusercontent.com' --subject '<subject>' --audiences 'api://AzureADTokenExchange'
az identity show --name <identity> --resource-group <rg> --query clientId --output tsv
```

For an app registration, `az ad app federated-credential create --id
<app-id> --parameters <scratchpad>/credential.json`, the file holding
`name`, `issuer`, `subject` and `audiences`, written with Write to the
session's scratchpad, never into a repo, since the subject names the
owner, and deleted once the call returns, whether or not it succeeded
(`--parameters` takes a JSON file path or an inline JSON string: Learn,
`cli/azure/ad/app/federated-credential`, read 2026-12-15). **A wrong
subject saves without error** and fails only at the first sign-in:
`access`'s federated credential item has that and its other traps,
propagation and the 20-per-identity cap among them; where it is not
linked, Learn's `workload-identity-federation-considerations`.

**Where an admin must make it**, write the steps for the user to send,
in the conversation and in no file:

1. Create the identity, named as step 4's plan says: an app
   registration, or a user-assigned managed identity in the named
   resource group.
2. Add a federated credential: *Other issuer*, issuer
   `https://token.actions.githubusercontent.com`, subject `<subject>`
   spelled out, audience `api://AzureADTokenExchange`. Or the
   *GitHub actions deploying Azure resources* scenario, entity type
   *Environment*, then check that the subject field it fills reads
   `<subject>` exactly: Learn's portal steps never print the subject
   the scenario builds, so whether it writes the immutable form is
   unverified (Learn, `workload-identity-federation-create-trust`,
   read 2026-11-17).
3. Send back the client ID and the tenant ID, which are no credential.

Then write step 5's variables, read back.

## 7. The workflow and the first run

The job names the environment, asks for the token and passes the IDs
(`Azure/login` README on `master`, read 2026-11-17):

```yaml
jobs:
  deploy:
    environment: production
    permissions:
      id-token: write
      contents: read
    steps:
      - uses: azure/login@<full commit SHA>  # pin as coding-ci-workflows.md says
        with:
          client-id: ${{ vars.AZURE_CLIENT_ID }}
          tenant-id: ${{ vars.AZURE_TENANT_ID }}
          subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
```

**The first run's log names the subject GitHub presented**, under
`Federated token details` as `subject claim`, and a mismatch fails
`AADSTS700213: No matching federated identity record found for
presented assertion subject '<subject>'`, case-sensitively;
`AADSTS7002138` is the same subject differing only in case (`Azure/login`
README; Learn, `entra/identity-platform/reference-breaking-changes`,
read 2026-11-17). Compare that subject with the credential's, character
for character, before changing either.

**Read a job's log before its run completes by the jobs endpoint**, as
a what-if job's before approving the next at an environment gate:
`gh api --allow-escape-sequences repos/<owner>/<repo>/actions/jobs/<id>/logs`.
Without the flag `gh` prints nothing and exits 1, naming the flag only
on stderr (observed 2026-11-20, gh 2.104.0).

**Approving a waiting deployment is the reviewer's act**, so send it
only on the user's word in this chat, with their reason as the comment.
Read the gate, then post only where `can_approve` reads `true`: where
it reads `false`, the gate does not take the acting account's review,
so say so and stop. `environment_ids`, `state` (`approved` or
`rejected`) and `comment` are all required, and "Required reviewers
with read access to the repository contents and deployments can use
this endpoint" (`rest/actions/workflow-runs` § "Review pending
deployments for a workflow run", read 2026-12-11):

```bash
gh api repos/<owner>/<repo>/actions/runs/<run_id>/pending_deployments -q '.[] | {env: .environment.name, env_id: .environment.id, can_approve: .current_user_can_approve}'
gh api repos/<owner>/<repo>/actions/runs/<run_id>/pending_deployments -F 'environment_ids[]=<env_id>' -f state=approved -F comment=@<scratchpad>/reason.txt
```

**The reason goes in by a file**, written with Write to the session's
scratchpad, never into the command, where a quote breaks the JSON or
the shell: `-F <key>=@<file>` sends the file's text as one JSON
string (`gh api --help`), quotes, `$` and a trailing `true` kept as
text, and `environment_ids[]` an array of one number (observed
2026-12-17, gh 2.106.1, by `--verbose`). Delete the file once the call
returns, whether or not it succeeded, as a reason may name the
organization.

With `prevent_self_review` false, the user who started the run may
approve it.

## 8. Report

Each finding with its why and fix; each ref held on a read, and who
can settle it, or that no run settles it yet; each ref's residue, as
the plan named it; each write as its read-back shows it; the split,
who did or does each Entra step; the admin's steps where they went
out; and what the identity still needs, its role, for `access` or the
product's skill.

## Constraints

- **Nothing is written without its yes**, and no write is made as an
  account step 1 did not print.
- **The environment before the credential**, always: a credential
  trusting an environment that does not yet hold its patterns trusts
  every branch. **And while a pattern reads open or is held** by the
  ref test, whether its fix is pending or declined, no credential is
  made, no variable written and no workflow given for that environment; a
  credential that already trusts its subject stays, and is reported
  (step 6).
- **No secret value passes through this session**: the IDs are
  identifiers, and a client secret or certificate is never created
  here.
- **The identity's grants are not this skill's**: an Azure role is
  `access`'s, a Fabric workspace role or tenant setting the product's
  skill.
- **An organization's, tenant's or identity's names go into no file in
  any repo but its own**; a scratchpad file holding one is deleted once
  its call returns (steps 6 and 7).
