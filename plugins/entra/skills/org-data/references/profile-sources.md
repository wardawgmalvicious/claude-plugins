# Where profile values come from, and who should own them

What reads each attribute the audit covers, which source wins where two
disagree, and how an HR system comes to own the values. Each page read
on Microsoft Learn on 2026-12-06.

## Who reads what

| Consumer | Reads | Page |
| --- | --- | --- |
| Dynamic membership group rules | the Entra user: `department`, `jobTitle`, `companyName`, `employeeId`, `physicalDeliveryOfficeName` (the office), `accountEnabled`, `userType` | [dynamic membership rules](https://learn.microsoft.com/entra/identity/users/groups-dynamic-membership) |
| A direct-reports rule | the Entra manager, one level | the same |
| Org Explorer | Entra: "The org information you see about users in Org Explorer is from Microsoft Entra ID" | [Org Explorer](https://learn.microsoft.com/viva/people-in-viva/introducing-org-explorer) |
| The profile card and Microsoft 365 Copilot | the Microsoft 365 user profile, built from several sources, below | [people data sources](https://learn.microsoft.com/graph/people-data-sources) |

- **`employeeType` is in no membership rule**: the rules page's list of
  user properties does not hold it. An audit that finds it empty has
  found nothing a rule depends on.
- **A direct-reports rule reads one level**: "This rule supports only
  the manager's direct reports", and "make sure that the `Manager`
  property is set correctly for users in your organization".
- **Rule strings ignore case**: "Regex and string operations aren't
  case sensitive", while spacing and punctuation still count.
- **Dynamic membership needs Microsoft Entra ID P1, or Intune for
  Education**, a licence "for each unique user who's a member of one or
  more dynamic membership groups".
- **Org Explorer with no managers shows nothing**: "If your org doesn't
  include manager relationship data in the Microsoft Entra ID, the user
  won't be able to see the org chart". With some, it draws those: the
  chart of a tenant where a quarter of licensed accounts had a manager
  looked whole from inside a filled branch
  (reported: a client session, 2026-12-05).

## The Microsoft 365 profile and its order of sources

**Entra outranks an Organizational Data Service upload by default, and
the upload fills what Entra lacks.** "By default, Microsoft Entra ID
takes precedence over Microsoft 365 Organizational Data Service", and
"If Entra ID doesn't have a value and Microsoft 365 Organizational Data
Service does, the Microsoft 365 Organizational Data Service value can be
used"
([how the service works](https://learn.microsoft.com/microsoft-365-apps/org-data-service/manage/how-org-data-service-works)).

The full default order, for single-valued HR and work position data
([profile source precedence](https://learn.microsoft.com/graph/profilepriority-configure-profilepropertysetting)):

1. Copilot connectors for people data, where configured, the most
   recently configured first.
2. Microsoft Entra ID.
3. Microsoft 365 Organizational Data Service.

An administrator can reorder them. "the business logic selects the value
for a property from the highest-priority source that has a value", and
an empty string counts as a value where a null does not.

**So a profile can look right while Entra is empty.** An upload gives
the profile a department or a title that no membership rule and no
Graph read of the user will see. The audit reads Entra, which is the
copy rules depend on. Where the profile disagrees with a filled Entra
value, look for a connector or a changed order before blaming the
audit.

**Whether an upload reaches Org Explorer is unsettled here.** Learn's
Org Explorer page says its data is Entra's; a client session read Org
Explorer as drawing from the Microsoft 365 profile, where an upload can
make a chart look right (reported: a client session, 2026-12-05).
Either way the answer is the same: fill the manager in Entra.

**Changing the order is an admin's act in the Microsoft 365 admin
center**: **Microsoft 365 Organizational Data Service** > **Settings** >
**Data prioritization** > **Edit data prioritization**, as a Global
Administrator
([manage data precedence](https://learn.microsoft.com/microsoft-365-apps/org-data-service/manage/manage-data-precedence)).
This skill never proposes it as a fix for an empty Entra value: it
leaves the rules blind.

## Who should own a value

| The user is | The value is kept in | Fix it |
| --- | --- | --- |
| cloud-only, no HR feed | Entra | the fix list, or the admin center: **Entra ID** > **Users** > the user > **Edit properties** > **Job information** |
| synced from on-premises Active Directory | that directory | there; Update user says a synced user's properties follow "the source of authority" |
| fed from an HR system | the HR system | there, and let provisioning carry it |

**The lasting answer for a tenant with an HR system is provisioning.**

- **API-driven inbound provisioning** takes workforce data from "*any*
  system of record", "an HR app, a payroll app, a spreadsheet, or SQL
  tables": a client posts SCIM bulk requests to a provisioning app's
  `/bulkUpload` endpoint, and the service does the comparing and the
  attribute mapping. A client is granted
  `SynchronizationData-User.Upload` and `ProvisioningLog.Read.All`; the
  endpoint allows 40 calls in any 5 seconds and 2,000 a day under P1 or
  P2, 6,000 under ID Governance, at up to 50 operations a call
  ([API-driven inbound provisioning](https://learn.microsoft.com/entra/identity/app-provisioning/inbound-provisioning-api-concepts)).
- **A cloud HR connector**, such as Workday's or SuccessFactors', needs
  "a valid Microsoft Entra ID P1 or higher subscription license for
  every user that is sourced from the cloud HR app"
  ([plan cloud HR provisioning](https://learn.microsoft.com/entra/identity/app-provisioning/plan-cloud-hr-provision)).
- Both are P1 features in Entra's licensing table
  ([licensing](https://learn.microsoft.com/entra/fundamentals/licensing)).
- Learn's Org Explorer page names Microsoft Identity Manager as its
  route from an HR system; the two above are the routes Entra's own
  pages give.

**Setting either up is outside this skill.** The audit's part is the
evidence: the report's shares say how far the directory is from the HR
system's truth, and the fix list is the stopgap until a feed owns the
values. With a feed in place, the sheet is for cloud-only users and for
values the feed does not carry; what a feed does to a hand edit of a
value it carries was not checked.
