# The drift check: `check` in a pipeline

How a pipeline runs `groups.py check` over the folder of group files,
what its identity needs, and what a failure means. The script is named
by the `SKILL.md` line that runs it. Pages read on 2026-12-06; the
workflow below was not run.

## What `check` answers

It is `plan`, read-only, with an exit code a pipeline can act on:

| Exit | Means | The job |
| --- | --- | --- |
| 0 | every file matches its group | passes |
| 4 | a file and its group differ, or a file has no group yet | fails: drift |
| 2 | a file is wrong, or its group cannot be reconciled from a file | fails: fix the file |
| 1 | Graph refused or failed a read | fails: the identity or the service |
| 3 | no token | fails: the sign-in step |

Its output is the plan: group names, rules, the properties that differ
and owners' object ids, no person's name. A job log may keep it.

**It sees only groups that have a file.** A group made in the tenant
with no file is not drift to it: `check` reads the folder's groups, not
the tenant's list.

## The script in the repo

A pipeline has no plugin, so it runs a copy: put `groups.py` in the
repo, beside the files it reads or with the repo's other scripts. It is
one file of plain Python, 3.11 or later, with no dependency, so the
runner's `python3` runs it, as `uv run --no-project` does. Copy it
again when the skill's script changes; the copy's first lines hold its
usage. **Copy the script that adds the `visibility` key in one commit
with the key in each file that needs it.** First run `plan` with the
new script: each Public Microsoft 365 group whose file has no key is a
problem, and its file takes `"visibility": "public"` unless the group is
meant to change, while a Private group's file may leave the key out.
`plan` lists only files with no other problem, so plan again after
fixing those. A copy from before the key refuses any file holding one,
`it holds a key this script does not know, visibility`, exit 2.

## The identity

**Read-only, and its own**: the `Group.Read.All` application permission
on Microsoft Graph and nothing else. It "Allows the app to read group
properties and memberships … without a signed-in user", and admin
consent is required
([permissions reference](https://learn.microsoft.com/graph/permissions-reference#groupreadall)).
Do not reuse an identity that deploys, and never give this one a write
permission: a pipeline does not apply.

Where the `provision-deploy-identity` skill is installed, it sets up
the identity a GitHub Actions job signs in with and the federated
credential that trusts the repo. Granting the Graph permission is an
admin's step after it:

- **An app registration**, in the Microsoft Entra admin center "as at
  least a Cloud Application Administrator": **Entra ID** > **App
  registrations**, the app, **API permissions** > **Add a permission**
  > **Microsoft Graph** > **Application permissions**, pick
  `Group.Read.All`, then **Grant admin consent for {your tenant}**
  ([API permissions](https://learn.microsoft.com/entra/identity-platform/quickstart-configure-app-access-web-apis)).
  Which role may grant consent to a Graph application permission was
  not read here.
- **A managed identity** has no such pane on Learn's page: "This
  functionality isn't directly exposed on the Azure CLI and that a REST
  command is used here instead"
  ([assign an app role to a managed identity](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/assign-app-role-managed-identity-azure-cli)).
  An admin sends one call, where `<identity>` is the managed identity's
  service principal object id and `<graph>` is Microsoft Graph's own
  service principal object id in that tenant:

  ```http
  POST https://graph.microsoft.com/v1.0/servicePrincipals/<identity>/appRoleAssignments
  Content-Type: application/json

  {"principalId": "<identity>", "resourceId": "<graph>", "appRoleId": "5b567255-7703-4780-807c-7be8301ae99b"}
  ```

  `5b567255-7703-4780-807c-7be8301ae99b` is `Group.Read.All`'s
  application identifier (permissions reference). The page warns that
  a managed identity's token is cached, so a new role "can take
  significant time to process". Which role the admin needs was not read
  here.

## The workflow

Two steps matter, after the repo's own checkout: the sign-in and the
check. `azure/login` signs in by OpenID Connect, which needs the job's
`id-token: write`, and an identity with no subscription needs
`allow-no-subscriptions`: "To login to Azure tenants without any
subscriptions, set `allow-no-subscriptions` to true"
([azure/login README](https://github.com/Azure/login), read
2026-12-06).

```yaml
name: Entra groups drift

on:
  schedule:
    - cron: "17 6 * * *"
  push:
    branches: [main]
    paths:
      - "entra/groups/**"
      - "scripts/groups.py"
      - ".github/workflows/entra-groups-drift.yml"
  workflow_dispatch:

permissions:
  id-token: write
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    environment: entra-read
    steps:
      # the repo's checkout step goes here, pinned as its other workflows pin
      - name: Sign in as the read-only identity
        uses: azure/login@v3
        with:
          client-id: ${{ vars.AZURE_CLIENT_ID }}
          tenant-id: ${{ vars.AZURE_TENANT_ID }}
          allow-no-subscriptions: true
      - name: Compare the group files with the tenant
        run: python3 scripts/groups.py check entra/groups
```

- **The script asks `az` for the token itself**, by
  `az account get-access-token --resource-type ms-graph`, so the job
  sets no `GRAPH_TOKEN`. A pipeline that signs in another way puts a
  Graph token in `GRAPH_TOKEN` instead, from a masked secret or an
  earlier step, never echoed.
- **Pin `azure/login` to a commit**, as the repo pins its other
  actions; `v3` is the README's own example.
- **Make the environment before the first run, its deployment branches
  set to the default branch alone.** The job signs in as the identity
  and then runs `scripts/groups.py` from its checkout, so a run on any
  other branch runs that branch's copy of the script, which anyone who
  can push a branch can change to send the token or the tenant's groups
  elsewhere: so no `pull_request` trigger, and a `workflow_dispatch`
  from another branch is safe only once the environment refuses it. A
  run naming an environment that does not exist makes it with no
  protection: "the newly created environment will not have any
  protection rules or secrets configured"
  ([managing environments](https://docs.github.com/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments),
  read 2026-12-08). Where the federated credential trusts the
  environment, the branch policy is the only gate. Setting it up is
  `provision-deploy-identity`'s subject, where that skill is installed.
- **A private repo on GitHub Free cannot hold that policy**: "Users with
  GitHub Free plans can only configure environments for public
  repositories" (managing environments, read 2026-12-08); "For users on
  GitHub Pro or GitHub Team plans, deployment branches and tags are also
  available for private repositories"
  ([deployments and environments](https://docs.github.com/actions/reference/workflows-and-actions/deployments-and-environments),
  read 2026-12-08). There, give no pipeline the identity: run `check`
  from a session instead, or keep the files in a repo on a plan that
  holds the policy. A public repo made private on Free loses the policy
  it held: "If you convert a repository from public to private, any
  configured protection rules or environment secrets will be ignored"
  (managing environments, read 2026-12-08), so delete the identity's
  federated credential before the switch: a deleted workflow alone
  leaves any branch free to add one that names the environment.
- **The names are placeholders**: the environment, the variables, the
  schedule, the branch, the workflow's file name and the paths are the
  repo's to choose.

## When it fails

- **Exit 4, drift.** Read the plan in the log. Either the tenant's
  change was right, and the file follows it: `export` to a new name and
  compare, or edit the file. Or it was not, and a session plans and
  applies, on the user's yes. The pipeline never applies either way.
- **Exit 4 after a merge that adds a file** is the plan to create that
  group: expected until someone applies it.
- **Exit 2.** A file broke a rule `plan` checks, or a group changed
  type, membership type or was deleted: the message names the file, or
  the folder, where the run line names one that is missing or holds no
  group file. So does a file with no id whose name a group already
  holds, and a group `plan` keeps out of the files: one synced from
  on-premises Active Directory, a role-assignable one, or a Microsoft
  365 group whose membership is hidden or whose visibility a file
  cannot set. A file with no `visibility` against a Public Microsoft 365
  group exits 2 as well, since a file with none asks for Private: keep
  the file and add `"visibility": "public"` where the group is meant to
  stay Public. A copy of the script from before the `visibility` key
  refuses any file holding one, `it holds a key this script does not
  know, visibility`: copy the script again, as above.
- **Exit 1 with `403`.** The identity lost its permission or its
  consent. Exit 3: the sign-in step gave `az` no session.
