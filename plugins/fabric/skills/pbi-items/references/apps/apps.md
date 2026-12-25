# Apps for readers: org apps and workspace apps

How report readers reach content without a workspace role. Two kinds of
app do it, and Learn keeps them apart: pick the kind in § 1 before
answering, since one is a Fabric item with a definition and the other
is not. Each claim is cited or marked observed, and § 6 lists what
neither settles. Past this file, Learn, by the route the
skill's `SKILL.md` § 3 names, which also says which side wins when a
page contradicts a line here; for an org app's REST calls, the spec
folders in § 4 first.

## 1. Two kinds of app

They coexist: an org app does not rename, upgrade or replace a
workspace app, the experience once called a Power BI app
([Get started with org apps](https://learn.microsoft.com/power-bi/explore-reports/org-app-items), read 2026-12-01).
The split, less what § 2 holds, from that page and the workspace app's
([Publish a workspace app](https://learn.microsoft.com/power-bi/collaborate-share/service-create-distribute-apps), read 2026-12-01):

| | Org app | Workspace app |
| --- | --- | --- |
| What it is | a Fabric item, generally available | a workspace's published app, no item |
| Per workspace | several | one |
| Holds | reports, paginated reports, notebooks, Fabric Apps (preview), maps, real-time dashboards, from its own workspace | reports, paginated reports and dashboards, among others |
| Audiences | up to 25, each a child item counted toward the workspace item limit | up to 25 audience groups, not items |
| Changes reach readers | on **Save**; an included item is the original, not a copy | on **Publish app** or **Update app**; items are versioned in the app |
| Readers find it | in item lists, with no install | by installing it, or pushed by the publisher |
| Git, pipelines, REST | all three carry it (§ 4) | none carries it; a pipeline deploy by API can update it (§ 3) |

**Pick an org app** for more than one app in a workspace, a model in
another workspace, or an app that must travel by Git, a deployment
pipeline or REST. **Pick a workspace app** for a dashboard or a
scorecard, which an org app cannot include, for report comments or a
custom visual's single sign-on, which an org app lacks, or where
readers must not see a change until someone publishes it (the same
page, § Considerations and limitations, read 2026-12-01).

## 2. Who reads what

**An org app grants and revokes access with itself.** Giving a user
access to the app gives at least Read on each included item and on the
semantic model under each included report and paginated report, in
another workspace too, and Read and Execute on an included Fabric App.
Removing the user, or an item, takes that access back, and leaves
whatever was granted apart from the app (the org app page, read
2026-12-01). Four edges of it:

- **It reaches no further than those models.** A Fabric App's related
  items and the paginated report behind a report's RDL visual get
  nothing, and the page lists no lakehouse, warehouse or KQL database
  among what an org app propagates access to.
- **A direct link opens an included item outside the app**, where a
  workspace app's reader needs separate access to the source item.
- **Audience visibility is access**: showing an item to an audience
  can grant it and hiding can revoke it. **Access to hidden content**,
  turned on for one audience, lets anyone in any audience reach every
  included item.
- **The changes that move access need write and reshare** on the
  included items and those models, in practice a workspace Admin or
  Member. A Contributor creates an org app and makes other edits; the
  workspace setting that lets Contributors update the app is the
  workspace app's alone.

**A workspace app leaves the models to its publisher.** Model access in
another workspace, a paginated report's model and every revocation are
managed by hand. Its advanced options let readers reshare the app's
models and build on them, for every audience at once, and Build reaches
only models in the app's own workspace, never a paginated report's
(the workspace app page, read 2026-12-01).

**Neither kind puts a reader in a model's role.** An app enforces RLS
for a reader who holds no workspace role
([Roles in workspaces](https://learn.microsoft.com/power-bi/collaborate-share/service-roles-new-workspaces), read 2026-12-01),
but the Read it grants is not membership: on a model with RLS, a user
with only Read or Build reads no data until a role holds them
([Semantic model permissions § RLS](https://learn.microsoft.com/power-bi/connect-data/service-datasets-permissions#semantic-model-permissions-and-row-level-security-rls), read 2026-12-01).
Whether a role with only OLS does the same is unverified, so an
audience's group goes on the model's role either way, on each stage's
copy. Where members are set, what a deployment drops and what a
Direct Lake reader can still reach at the source are
[tmdl.md](../tmdl/tmdl.md) § Security Roles'; its
[definition-api.md](../tmdl/references/definition-api.md) links the
page on single sign-on against a fixed identity.

**A real-time dashboard's data follows the dashboard, not the app.**
The app grants the dashboard item. Under pass-through identity, the
default, a reader sees tile data only with access to the data source;
under the dashboard editor's identity, a cloud connection an editor
configures reads it, so a viewer needs none
([Real-Time Dashboard permissions](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-permissions), read 2026-12-01).
Neither page speaks of the two together. The dashboard itself is
`rti-items`'.

**Licences.** A workspace app takes Pro or PPU to create or update, and
its readers need Pro or PPU unless the workspace is on Premium capacity
or Fabric F64 or larger (the workspace app page, read 2026-12-01). An
org app's workspace must be Pro, Fabric trial, Premium capacity or
Fabric capacity (the org app page, read 2026-12-01). That page names no
licence for readers, but the licences page counts org apps among Power
BI items: below F64 each reader needs Pro, PPU or an individual trial,
and at any size so does whoever creates or changes the app
([licences](https://learn.microsoft.com/fabric/enterprise/licenses), read 2026-12-24).
Check a group's licences before sharing to it: the share is a
permission, and nothing in the definition or a deploy shows the gap.
What the F64 line costs is the `capacity` skill's
`references/size-and-price.md` § 2.

## 3. Build and change one

**An org app** is made by **New > Org app** in the workspace, by an
Admin, Member or Contributor, then **Add content**, **Manage
audiences**, **Save**. Audiences exist only in org apps made since
audience support, each app keeps at least one, and a name must be
unique in the workspace, recently deleted names included. Members join
an audience by sharing: from the app, choosing audiences, or from the
audience's child item (the org app page, read 2026-12-01).

**A workspace app** is made by **Create app** in the workspace and
changed by **Update app**. An Admin or Member publishes, unpublishes
and changes its permissions; a Contributor updates it only where the
workspace Admin allows
([Roles in workspaces](https://learn.microsoft.com/power-bi/collaborate-share/service-roles-new-workspaces), read 2026-12-01).
**A deploy copies no workspace app**: a pipeline copies no app content
or settings, so each stage keeps an app of its own
([The deployment pipelines process](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/understand-the-deployment-process), read 2026-12-01).
It is updated after the deploy, by **Update app** in the workspace or
by the Power BI Pipelines API: Deploy all or Selective deploy with
`updateAppSettings.updateAppInTargetWorkspace`, which updates only the
deployed items already in the app and adds none; a deploy from the
pipeline's own page cannot
([Automate your deployment pipeline](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/pipeline-automation), [Deploy All](https://learn.microsoft.com/rest/api/power-bi/pipelines/deploy-all) and [Best practices for lifecycle management](https://learn.microsoft.com/fabric/cicd/best-practices-cicd), read 2026-12-01).
The Power BI REST API's Apps group itself is eight Get operations over
installed apps
([Apps](https://learn.microsoft.com/rest/api/power-bi/apps), read 2026-12-01).

**Tenant settings** exist for workspace apps: *Publish apps to the
entire organization* and *Push apps to end users*, the automatic
install, which cannot be used with the whole organization. The tenant
settings index names none for org apps
([Tenant settings index](https://learn.microsoft.com/fabric/admin/tenant-settings-index), read 2026-12-01).

## 4. An org app as an item

Two item types, the app and each audience under it:

| | Org app | Org app audience |
| --- | --- | --- |
| REST `type` | `OrgApp`, under `/workspaces/{ws}/orgApps/{id}` | `OrgAppAudience`, under `/workspaces/{ws}/orgAppAudiences/{id}` |
| Git folder | `<display name>.OrgApp/` | `.children/<display name>.OrgAppAudience/`, inside the app's folder |
| Learn definition | [Org app definition](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/orgapp-definition) | [Org app audience definition](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/orgappaudience-definition) |
| Spec folder | [`orgApp/`](https://github.com/microsoft/fabric-rest-api-specs/tree/main/orgApp) | [`orgAppAudience/`](https://github.com/microsoft/fabric-rest-api-specs/tree/main/orgAppAudience) |
| Spec read | `bc8ae82`, 2026-12-01: 7 operations, all generic | `bc8ae82`, 2026-12-01: 7 operations, all generic |

**Definition.** Each is one JSON part, `definition.json`, with an
optional `.platform`; Learn's two pages hold the property tables (read
2026-12-01).

- **The app** holds `settings` (logo, theme, navigation, audience
  tabs) and `elements`: an overview, links, sections and items. An
  item element names its item by `itemId` with `folderObjectId`, or by
  `itemLogicalId`, the form Git holds. Schema `2.0.0` supports
  audiences and `1.0.0` does not: use `2.0.0` with at least one
  audience
  ([CI/CD for org apps](https://learn.microsoft.com/power-bi/developer/embedded/org-app-cicd), read 2026-12-01).
- **An audience** holds `parentAppId`, in Git the `logicalId` in the
  parent's `.platform`; `settings`, with `hasAccessToHiddenContent`
  and `tabOrder`; and `elementReferences`, a flat list of at most
  1,000, each `elementId` matching an element of the app.
- **Neither holds a member.** Who is in an audience is a permission,
  set by sharing (§ 3), so no definition, commit or deploy carries it.

**Write the logical form in Git, and never paste a `getDefinition`
answer there**: it names one workspace's items. An app and its audience
written by hand, a new GUID for each `logicalId` and `elementId`, were
created by Update From Git in two workspaces, and in each
`getDefinition` answered in the runtime form: `itemId` and
`folderObjectId`, no `itemLogicalId`, and `parentAppId` as the app's
runtime ID. **Leave out `isHidden` and the audience's `isElementHidden`
where they are false**: Fabric drops them, so a file holding one, as the
CI/CD page's first sample does, reads Modified in Git status after its
first update; without them both items read clean (observed 2026-12-24,
2.1.358).

**REST.** Each type has the generic seven and no more, and
`rest-api` § Definition APIs has their conventions. The spec asks a
create for the Contributor role, and supports service principals and
managed identities (`bc8ae82`), but **a create that holds items moves
access, so it needs § 2's write and reshare too**. fabric-cicd 1.6.0, as
a service principal holding Contributor, failed the first create of two
apps with `UpdateDependencyFailure` and only a report's name for a
message, while every other item type published. A workspace Admin
published each app once in each stage, and the same principal then
published both, unchanged, on the same item IDs (observed 2026-12-24,
2.1.355; the missing reshare as the cause is inferred). By § 2 a later
change to what the app holds or shows needs the Admin or Member again:
untried, as is a publish over a shared audience. A security group is the
way to give a principal reshare on a model alone, untried too, since the
API adds no permission to a service principal
([Post Dataset User In Group](https://learn.microsoft.com/rest/api/power-bi/datasets/post-dataset-user-in-group), read 2026-12-24).
Learn's overview marks both types
create "definition only"
([Item management overview](https://learn.microsoft.com/rest/api/fabric/articles/item-management/item-management-overview), read 2026-12-01),
while each spec folder carries a create example without a definition:
which holds is unmeasured.

**What each deploy route carries**, the mechanics being `deploy`'s:

| Route | An org app and its audiences |
| --- | --- |
| Git integration | yes, with no preview flag ([Supported items](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration#supported-items), read 2026-12-01) |
| Deployment pipelines | yes, with no preview flag, and deployment rules apply ([Supported items](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines#supported-items), read 2026-12-01) |
| fabric-cicd | yes, from 1.5.0; install 1.6.0 or later, which fixed audience publishing and needs Python 3.11 or later; before upgrading, read *Troubleshooting* in `deploy`'s `references/fabric-cicd.md` (its *Item-type caveats* has Org App Audience; [changelog](https://github.com/microsoft/fabric-cicd/blob/main/docs/changelog.md), read 2026-12-15) |
| REST | yes, by `updateDefinition` on each item |

**None carries a permission**: a pipeline copies no item permissions
and no role assignments (the deployment pipelines process page, read
2026-12-01), so each stage's audiences are shared, and its model's
roles filled, on that stage.

## 5. Readers in production only

The usual shape: builders hold roles in every stage, and readers reach
production alone, through an app, with no workspace role.

1. **Make the app in production, or deploy it there**: an org app by
   default, a workspace app for § 1's reasons.
2. **Share it to a security group per audience**, its members licensed
   (§ 2), and give that group no workspace role: Viewer lets it browse
   the workspace's content, and Contributor or above is not bound by the
   model's roles.
3. **Add the same group to the model's role in production** (§ 2), in
   the sitting that deploys the model's first role there.
4. **Settle what the model's connection asks of a reader** before
   promising that the lakehouse and its SQL analytics endpoint stay
   out of reach: [tmdl.md](../tmdl/tmdl.md) § Security Roles.
5. **For a real-time dashboard in the app**, choose its identity model
   (§ 2) by whether readers hold the data source.
6. **Test as a reader**, by a direct link too, since an org app's
   reader opens an included item outside it.

## 6. Not settled by a page

- Whether a create with no definition succeeds (§ 4).
- Whether the dashboard editor's identity serves an org app's reader
  as it serves a viewer of the dashboard alone (§ 2).
- Whether a free licence reads an org app at F64 or larger: the
  licences page asks a free user for the Viewer role on the workspace,
  which an app's reader does not hold (§ 2).
- Whether a model whose only role is OLS cuts off a reader in no role
  (§ 2).
- Which kind the deploy call's update serves (§ 3): Deploy All's page
  says "org app", and that only items already in the app are updated,
  which fits a versioned workspace app.
