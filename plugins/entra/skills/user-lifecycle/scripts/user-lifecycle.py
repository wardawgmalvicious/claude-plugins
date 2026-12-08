#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Onboard and offboard people in Microsoft Entra, through Microsoft Graph.

    uv run --no-project <skill>/scripts/user-lifecycle.py licences
    uv run --no-project <skill>/scripts/user-lifecycle.py join <user>... [--role <file>]...
        [--group <group id>]... [--licence <SKU part number>]... [--usage-location <CC>]
    uv run --no-project <skill>/scripts/user-lifecycle.py leave <user>... [--remove-licences] [--revoke]

Each of join and leave prints a plan and sends nothing. The same line with
--apply <digest> plans again and sends that plan, only where its digest is the
one given: the digest on the last line of the plan the user approved.

<skill> is the user-lifecycle skill's folder, wherever it is installed;
--no-project keeps uv from syncing the Python project of whatever repo it runs
in. <user> is a user's object id or user principal name. The account exists
already: this script creates none, enables none and deletes none.

licences reads the tenant's subscriptions and prints, per product, how many
licences are assigned of how many it holds, then whether any whose status is
Enabled or Warning carries the Microsoft Entra ID Governance service plan,
which Lifecycle Workflows need.

join plans, for each user, membership of each group named by --group or by a
role file, and each licence named by --licence or by a role file, less what
the user already has and less a licence one of those groups assigns. A role
file is JSON kept in a repo, and holds no person:

    {
      "groups": ["<a group's object id>"],
      "licences": ["<a SKU part number, as licences prints it>"],
      "notes": "anything for the reader; never sent"
    }

A group must be one Graph can write members of: a security or Microsoft 365
group whose membership is assigned, not synced from on-premises Active
Directory and not role-assignable. Any other is a problem, and a plan with a
problem sends nothing. A licence needs the user's usageLocation, which
--usage-location sets where the user has none and never changes where set.

leave plans, for each user, in this order: the account disabled, its sign-in
sessions revoked, removal from every group join could have written, and, only
with --remove-licences, removal of each licence assigned to the user directly.
Without that flag every licence stays, and so does membership of a group that
assigns one: removing a licence starts the days after which Exchange Online
deletes the mailbox. It removes no membership of a group it cannot write, no
directory role and no ownership: each is a note, as is every group the user
owns. Sessions are revoked with the disable; --revoke plans it for an account
already disabled.

A plan names the people it was asked about, by user principal name and
display name, so the user can see they are the right accounts. Nothing is
written to a file.

Every member removal is DELETE /groups/{id}/members/{id}/$ref. Without the
/$ref Graph deletes the member itself, the user, so no call here is built by
hand.

The token is GRAPH_TOKEN where set, else the Azure CLI's: `az account
get-access-token --resource-type ms-graph`. No redirect is followed.

USER_LIFECYCLE_GRAPH_BASE points every call at another Graph root, with no
version in it, and USER_LIFECYCLE_PAUSE sets the seconds waited after adding a
member to a Microsoft 365 group, one by default; the script's suite, in the
repo this skill is authored in, uses both for a local stand-in.

Exit codes: 0 done, or nothing to change; 1 Graph refused or failed a call;
2 a bad argument or role file, a plan with problems, or a digest that is not
the plan's; 3 no token.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, NoReturn

GRAPH = "https://graph.microsoft.com"
BASE_ENV = "USER_LIFECYCLE_GRAPH_BASE"
PAUSE_ENV = "USER_LIFECYCLE_PAUSE"
TOKEN_ENV = "GRAPH_TOKEN"
GUID = r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}"
IS_GUID = re.compile(GUID)
IS_TOKEN = re.compile(r"[\x21-\x7e]+")
# A user principal name: one @, and nothing that would end the URL's path.
IS_UPN = re.compile(r"[^\s/\\?@]{1,128}@[^\s/\\?@]{1,128}")
IS_SKU = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
IS_DIGEST = re.compile(r"[0-9a-f]{12}")
ROLE_KEYS = ("groups", "licences", "notes")
USER_SELECT = ("id,userPrincipalName,displayName,accountEnabled,userType,usageLocation,"
               "onPremisesSyncEnabled,assignedLicenses,licenseAssignmentStates")
GROUP_SELECT = ("id,displayName,mailEnabled,securityEnabled,groupTypes,onPremisesSyncEnabled,"
                "isAssignableToRole,assignedLicenses")
SKU_SELECT = "skuId,skuPartNumber,appliesTo,capabilityStatus,consumedUnits,prepaidUnits,servicePlans"
# The service plan Lifecycle Workflows are licensed by, on Learn's page of product
# names and service plan identifiers: Entra_Identity_Governance.
GOVERNANCE_PLAN = "e866a266-3cff-43a3-acca-0c90a7e00c8b"
MAX_TRIES = 5


class GraphError(Exception):
    """A Graph call that failed, with its HTTP status (0 where none came back)."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


@dataclass
class Call:
    """One request apply sends, and the plan's line for it."""

    method: str
    path: str  # after the version, ids only: no person's name
    body: dict | None
    line: str
    pause: bool = False  # a Microsoft 365 group's add: wait after it


@dataclass
class Person:
    """One user of the request: who they are, and what the plan holds for them."""

    ref: str
    user: dict = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def name(self) -> str:
        return self.user.get("userPrincipalName") or self.ref


def fail(code: int, message: str) -> NoReturn:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def graph_base() -> str:
    root = os.environ.get(BASE_ENV, "").rstrip("/") or GRAPH
    return f"{root}/v1.0"


def one_token(token: str, source: str) -> str:
    """The token, refused unless it is one run of printable ASCII.

    Anything else, such as az's whole JSON answer, would be refused by the HTTP
    library in an error that quotes the header, and so the token.
    """
    if not IS_TOKEN.fullmatch(token):
        fail(3, f"{source} is not a token: it must be one line, with no space in it")
    return token


def get_token() -> str:
    """Return a Microsoft Graph token: GRAPH_TOKEN, else the Azure CLI's."""
    token = os.environ.get(TOKEN_ENV, "").strip()
    if token:
        return one_token(token, TOKEN_ENV)
    az = shutil.which("az")  # az.cmd on Windows, which a bare name does not find
    if az is None:
        fail(3, f"az is not on PATH and {TOKEN_ENV} is not set")
    if not os.path.isabs(az):
        # Windows looks in the current folder first, where a repo could keep its own az.
        fail(3, "the az found is in the current folder, not on PATH: run from another "
                f"folder, or set {TOKEN_ENV}")
    command = [az, "account", "get-access-token", "--resource-type", "ms-graph",
               "--query", "accessToken", "--output", "tsv"]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    except subprocess.TimeoutExpired:
        fail(3, "az gave no token in 120 s: its sign-in may have lapsed, so run az login")
    except OSError as exc:
        fail(3, f"az could not be started ({type(exc).__name__}): set {TOKEN_ENV} or repair az")
    token = result.stdout.strip()
    if result.returncode != 0 or not token:
        reason = (result.stderr.strip().splitlines() or ["no output"])[0]
        fail(3, f"az gave no Microsoft Graph token ({reason}): run az login")
    return one_token(token, "what az printed")


def retry_wait(value: str | None, attempt: int) -> float:
    """Seconds to wait after a 429: its Retry-After, else an exponential backoff."""
    try:
        return max(0.0, min(float(value or ""), 120.0))
    except ValueError:
        return float(2 ** attempt)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Follow no redirect: urllib would carry the Authorization header to the new host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def graph_message(exc: urllib.error.HTTPError) -> str:
    try:
        error = json.loads(exc.read().decode("utf-8", "replace")).get("error", {})
        return f"{error.get('code', 'error')}: {error.get('message', '')}".strip()
    except (ValueError, AttributeError):
        return exc.reason or "no body"


def call(method: str, url: str, token: str, body: dict | None = None) -> dict | None:
    """Send one Graph request, waiting out a 429, and return its JSON body if any."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if data is None and method == "POST":
        data = b""  # a POST with no body still states its length, which a server may require
    for attempt in range(MAX_TRIES):
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Authorization", f"Bearer {token}")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with OPENER.open(request, timeout=120) as response:
                raw = response.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt + 1 < MAX_TRIES:
                time.sleep(retry_wait(exc.headers.get("Retry-After"), attempt))
                continue
            raise GraphError(exc.code, f"HTTP {exc.code} {graph_message(exc)}") from exc
        except urllib.error.URLError as exc:
            host = urllib.parse.urlsplit(url).netloc
            raise GraphError(0, f"no answer from {host}: {exc.reason}") from exc
        except (OSError, http.client.HTTPException, ValueError) as exc:
            # urlopen wraps only a failed send: a timeout or a dropped connection
            # while reading the answer, or a body that is not JSON, arrives bare.
            # Only its type is printed: its text can quote a header.
            host = urllib.parse.urlsplit(url).netloc
            raise GraphError(0, f"no complete answer from {host} ({type(exc).__name__}), so "
                                "whether the call applied is unknown") from exc
    raise GraphError(429, "HTTP 429 after every retry")


def pages(url: str, token: str) -> Iterator[dict]:
    """Yield each item of a list, following @odata.nextLink on the first host only."""
    origin = urllib.parse.urlsplit(url)[:2]
    next_url: str | None = url
    while next_url:
        if urllib.parse.urlsplit(next_url)[:2] != origin:
            raise GraphError(0, "the next page's link points at another host, so it was "
                                "not followed")
        page = call("GET", next_url, token) or {}
        yield from page.get("value", [])
        next_url = page.get("@odata.nextLink")


def query(**parameters: str) -> str:
    return urllib.parse.urlencode(parameters, safe="$,'()", quote_via=urllib.parse.quote)


def checked_id(item: dict, what: str) -> str:
    """The item's object id, refused unless it is one: it becomes a path in a write."""
    item_id = item.get("id")
    if not isinstance(item_id, str) or not IS_GUID.fullmatch(item_id):
        raise GraphError(0, f"{what} came back with no object id, so nothing was planned")
    return item_id


def read_user(ref: str, token: str) -> dict | None:
    """The user named by an object id or a user principal name, or None for no such user."""
    segment = urllib.parse.quote(ref, safe="@.-_")
    try:
        user = call("GET", f"{graph_base()}/users/{segment}?{query(**{'$select': USER_SELECT})}",
                    token) or {}
    except GraphError as exc:
        if exc.status == 404:
            return None
        raise
    checked_id(user, "the user")
    return user


def read_group(group_id: str, token: str, cache: dict[str, dict | None]) -> dict | None:
    """The group, read once a run, or None for no such group."""
    key = group_id.casefold()
    if key not in cache:
        url = f"{graph_base()}/groups/{group_id}?{query(**{'$select': GROUP_SELECT})}"
        try:
            cache[key] = call("GET", url, token) or {}
        except GraphError as exc:
            if exc.status != 404:
                raise
            cache[key] = None
    return cache[key]


def read_memberships(user_id: str, token: str) -> tuple[list[str], list[str], int]:
    """What the user is a direct member of: group ids, directory roles' names, and the rest.

    No cast and no $filter, each of which reads an index that can lag a change.
    """
    groups: list[str] = []
    roles: list[str] = []
    others = 0
    for item in pages(f"{graph_base()}/users/{user_id}/memberOf", token):
        kind = str(item.get("@odata.type", "")).casefold()
        if kind == "#microsoft.graph.group":
            groups.append(checked_id(item, "a group the user is in"))
        elif kind == "#microsoft.graph.directoryrole":
            roles.append(str(item.get("displayName") or item.get("id") or "unnamed"))
        else:
            others += 1
    return groups, roles, others


def read_skus(token: str) -> list[dict]:
    """The tenant's subscriptions, each with a checked skuId."""
    skus = list(pages(f"{graph_base()}/subscribedSkus?{query(**{'$select': SKU_SELECT})}", token))
    for sku in skus:
        if not isinstance(sku.get("skuId"), str) or not IS_GUID.fullmatch(sku["skuId"]):
            raise GraphError(0, "a subscription came back with no skuId, so nothing was planned")
    return skus


def sku_name(sku_id: str, skus: list[dict]) -> str:
    for sku in skus:
        if sku["skuId"].casefold() == sku_id.casefold():
            return str(sku.get("skuPartNumber") or sku_id)
    return sku_id


def free_units(sku: dict) -> int:
    enabled = (sku.get("prepaidUnits") or {}).get("enabled") or 0
    return int(enabled) - int(sku.get("consumedUnits") or 0)


def group_type(group: dict) -> str:
    if "Unified" in (group.get("groupTypes") or []):
        return "Microsoft 365"
    mail, security = bool(group.get("mailEnabled")), bool(group.get("securityEnabled"))
    if security and not mail:
        return "security"
    return "mail-enabled security" if security else "distribution"


def bar(group: dict) -> str | None:
    """Why this script cannot write the group's members, or None where it can."""
    if "DynamicMembership" in (group.get("groupTypes") or []):
        return "its members come from its rule"
    if group.get("onPremisesSyncEnabled"):
        return "it is synced from on-premises Active Directory, and is changed there"
    kind = group_type(group)
    if kind not in ("security", "Microsoft 365"):
        return f"it is a {kind} group, which Graph only reads: it is kept in Exchange"
    if group.get("isAssignableToRole"):
        return ("it is role-assignable, so its membership grants a directory role: it is "
                "kept in the admin center")
    return None


def titled(group: dict) -> str:
    return f'"{group.get("displayName") or "unnamed"}" ({group.get("id")})'


def load_role(path: Path) -> tuple[list[str], list[str], list[str]]:
    """A role file's group ids and licence names, and what is wrong with it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as exc:
        return [], [], [f"it is not JSON this script can read ({exc})"]
    if not isinstance(data, dict):
        return [], [], ["it is not a JSON object"]
    found = [f"it holds a key this script does not know, {name}"
             for name in data if name not in ROLE_KEYS]
    groups = data.get("groups", [])
    licences = data.get("licences", [])
    if "notes" in data and not isinstance(data["notes"], str):
        found.append("its notes is not a string")
    if not isinstance(groups, list) or not all(
            isinstance(group, str) and IS_GUID.fullmatch(group) for group in groups):
        found.append("its groups is not a list of object ids: a role file holds ids, never names")
        groups = []
    if not isinstance(licences, list) or not all(
            isinstance(licence, str) and IS_SKU.fullmatch(licence) for licence in licences):
        found.append("its licences is not a list of SKU part numbers, as licences prints them")
        licences = []
    if not found and not groups and not licences:
        found.append("it names no group and no licence")
    return groups, licences, found


def people_of(refs: list[str], token: str) -> list[Person]:
    """Read each user of the request once; one named twice is a problem."""
    people: list[Person] = []
    seen: set[str] = set()
    for ref in refs:
        person = Person(ref)
        people.append(person)
        user = read_user(ref, token)
        if user is None:
            person.problems.append("no such user in this tenant")
            continue
        person.user = user
        if user["id"].casefold() in seen:
            person.problems.append("it is named twice in this request")
        seen.add(user["id"].casefold())
    return people


def plan_join(args: argparse.Namespace, token: str) -> tuple[list[Person], list[str]]:
    """What join would send for each user, and the problems that are no one user's."""
    general: list[str] = []
    wanted_groups: dict[str, str] = {}  # id, casefolded, to where it was named
    wanted_licences: dict[str, str] = {}
    for name in args.role or []:
        groups, licences, found = load_role(Path(name))
        general.extend(f"{name}: {problem}" for problem in found)
        for group in groups:
            wanted_groups.setdefault(group.casefold(), name)
        for licence in licences:
            wanted_licences.setdefault(licence.casefold(), licence)
    for group in args.group or []:
        wanted_groups.setdefault(group.casefold(), "--group")
    for licence in args.licence or []:
        wanted_licences.setdefault(licence.casefold(), licence)
    if general:
        return [], general  # a role file to fix, before Graph is asked anything
    cache: dict[str, dict | None] = {}
    groups_in: list[dict] = []
    for group_id, source in wanted_groups.items():
        group = read_group(group_id, token, cache)
        if group is None:
            general.append(f"group {group_id} ({source}): no such group in this tenant")
            continue
        reason = bar(group)
        if reason:
            general.append(f"group {titled(group)} ({source}): {reason}")
            continue
        checked_id(group, "a group")
        groups_in.append(group)
    by_group: dict[str, str] = {}  # a skuId one of those groups assigns, to that group
    for group in groups_in:
        for licence in group.get("assignedLicenses") or []:
            by_group.setdefault(str(licence.get("skuId", "")).casefold(), titled(group))
    skus = read_skus(token) if wanted_licences else []
    licences_in: list[dict] = []
    for key, typed in wanted_licences.items():
        match = [sku for sku in skus if key in (str(sku.get("skuPartNumber", "")).casefold(),
                                                sku["skuId"].casefold())]
        if not match:
            general.append(f"licence {typed}: the tenant holds no such product: licences "
                           "prints the ones it does")
        elif match[0].get("appliesTo") != "User":
            general.append(f"licence {typed}: it is not one a user can be assigned")
        else:
            licences_in.append(match[0])
    people = people_of(args.user, token)
    needed: dict[str, int] = {}
    for person in people:
        if person.problems:
            continue
        user = person.user
        user_id = user["id"]
        member_of = read_memberships(user_id, token)[0] if groups_in else []
        member_of_keys = {group_id.casefold() for group_id in member_of}
        held = {str(licence.get("skuId", "")).casefold()
                for licence in user.get("assignedLicenses") or []}
        add: list[dict] = []
        for sku in licences_in:
            key = sku["skuId"].casefold()
            if key in held:
                continue
            if key in by_group:
                person.notes.append(f"licence {sku_name(key, skus)} comes with group "
                                    f"{by_group[key]}, so it is not assigned directly")
                continue
            add.append(sku)
        location = user.get("usageLocation")
        if add and not location:
            if args.usage_location:
                person.calls.append(Call(
                    "PATCH", f"/users/{user_id}", {"usageLocation": args.usage_location},
                    f"set usageLocation: (none)  ->  {args.usage_location}"))
            else:
                person.problems.append("it has no usageLocation, which a licence needs: pass "
                                       "--usage-location with the two-letter country")
        elif args.usage_location and location and location.casefold() != \
                args.usage_location.casefold():
            person.notes.append(f"its usageLocation is {location}, and stays")
        if add:
            person.calls.append(Call(
                "POST", f"/users/{user_id}/assignLicense",
                {"addLicenses": [{"skuId": sku["skuId"], "disabledPlans": []} for sku in add],
                 "removeLicenses": []},
                "assign " + ", ".join(sku_name(sku["skuId"], skus) for sku in add)))
            for sku in add:
                needed[sku["skuId"]] = needed.get(sku["skuId"], 0) + 1
        for group in groups_in:
            if group["id"].casefold() in member_of_keys:
                continue
            unified = group_type(group) == "Microsoft 365"
            person.calls.append(Call(
                "POST", f"/groups/{group['id']}/members/$ref",
                {"@odata.id": f"{GRAPH}/v1.0/directoryObjects/{user_id}"},
                f"add to {titled(group)}, {group_type(group)}", pause=unified))
        if person.calls and user.get("accountEnabled") is False:
            person.notes.append("the account is disabled: this script enables none")
    for sku in licences_in:
        want, free = needed.get(sku["skuId"], 0), free_units(sku)
        if want > free:
            general.append(f"licence {sku_name(sku['skuId'], skus)}: the plan assigns {want} "
                           f"and {max(free, 0)} are free")
    return people, general


def plan_leave(args: argparse.Namespace, token: str) -> tuple[list[Person], list[str]]:
    """What leave would send for each user: disable, revoke, memberships, then licences."""
    cache: dict[str, dict | None] = {}
    skus: list[dict] | None = None
    people = people_of(args.user, token)
    for person in people:
        if person.problems:
            continue
        user = person.user
        user_id = user["id"]
        disable = False
        if user.get("accountEnabled") is not False:
            if user.get("onPremisesSyncEnabled"):
                person.notes.append("the account is synced from on-premises Active Directory: "
                                    "disable it there, then plan again with --revoke once "
                                    "the change has synced")
            else:
                disable = True
                person.calls.append(Call("PATCH", f"/users/{user_id}", {"accountEnabled": False},
                                         "disable the account"))
        if disable or args.revoke:
            person.calls.append(Call("POST", f"/users/{user_id}/revokeSignInSessions", None,
                                     "revoke sign-in sessions"))
            if str(user.get("userType", "")).casefold() == "guest":
                person.notes.append("it is a guest: revoking ends no session its home tenant "
                                    "issued")
        member_of, roles, _ = read_memberships(user_id, token)
        for group_id in member_of:
            group = read_group(group_id, token, cache)
            if group is None:
                continue  # deleted since the list was read
            reason = bar(group)
            assigned = len(group.get("assignedLicenses") or [])
            if reason:
                person.notes.append(f"stays in {titled(group)}: {reason}")
            elif assigned and not args.remove_licences:
                person.notes.append(f"stays in {titled(group)}: it assigns {assigned} "
                                    f"licence{'s' if assigned != 1 else ''}, kept until "
                                    "--remove-licences")
            else:
                person.calls.append(Call(
                    "DELETE", f"/groups/{checked_id(group, 'a group')}/members/{user_id}/$ref",
                    None, f"remove from {titled(group)}"))
        for role in roles:
            person.notes.append(f'holds the directory role "{role}", which stays: this '
                                "script removes none")
        if skus is None and args.remove_licences and user.get("assignedLicenses"):
            skus = read_skus(token)  # only to name the products the plan removes
        plan_licences(person, args.remove_licences, skus or [])
        note_owned(person, token)
    return people, []


def plan_licences(person: Person, remove_licences: bool, skus: list[dict]) -> None:
    """A leaver's licences: the direct ones removed with --remove-licences, else a note."""
    user = person.user
    held = [str(licence.get("skuId", "")) for licence in user.get("assignedLicenses") or []]
    if not held:
        return
    states = user.get("licenseAssignmentStates") or []
    direct = {str(state.get("skuId", "")).casefold() for state in states
              if state.get("assignedByGroup") is None}
    by_group = {str(state.get("skuId", "")).casefold() for state in states
                if state.get("assignedByGroup") is not None}
    remove = [sku_id for sku_id in held if sku_id.casefold() in direct]
    unknown = [sku_id for sku_id in held
               if sku_id.casefold() not in direct and sku_id.casefold() not in by_group]
    if not remove_licences:
        person.notes.append(
            f"holds {len(held)} licence{'s' if len(held) != 1 else ''}, {len(remove)} assigned "
            "directly: kept. Removing one starts the 30 days after which Exchange Online "
            "deletes the mailbox, so settle the mailbox first, then pass --remove-licences")
        return
    for sku_id in unknown:
        person.notes.append(f"licence {sku_name(sku_id, skus)} could not be told direct "
                            "from group-assigned, so it stays")
    if remove:
        if not all(IS_GUID.fullmatch(sku_id) for sku_id in remove):
            raise GraphError(0, "a licence came back with no skuId, so nothing was planned")
        person.calls.append(Call(
            "POST", f"/users/{user['id']}/assignLicense",
            {"addLicenses": [], "removeLicenses": remove},
            "remove " + ", ".join(sku_name(sku_id, skus) for sku_id in remove)))


def note_owned(person: Person, token: str) -> None:
    """Name each group the leaver owns, and count the rest: nothing owned is changed."""
    user_id = person.user["id"]
    try:
        owned = list(pages(f"{graph_base()}/users/{user_id}/ownedObjects", token))
    except GraphError as exc:
        if exc.status not in (400, 403):
            raise
        # Learn lists no application permission for this read, so an app's token is refused.
        person.notes.append(f"what it owns could not be read ({exc})")
        return
    others = 0
    for item in owned:
        if str(item.get("@odata.type", "")).casefold() != "#microsoft.graph.group":
            others += 1
            continue
        group_id = checked_id(item, "a group the user owns")
        url = f"{graph_base()}/groups/{group_id}/owners?{query(**{'$select': 'id'})}"
        try:
            count = sum(1 for _ in pages(url, token))
        except GraphError as exc:
            person.notes.append(f"owns {titled(item)}: its owners could not be read ({exc})")
            continue
        if count <= 1:
            person.notes.append(f"owns {titled(item)} as its only owner: give it another "
                                "before this account is deleted")
        else:
            person.notes.append(f"owns {titled(item)}, with {count - 1} other "
                                f"owner{'s' if count != 2 else ''}")
    if others:
        person.notes.append(f"owns {others} other object{'s' if others != 1 else ''} that "
                            f"{'are' if others != 1 else 'is'} no group, and unchanged")


def digest_of(people: list[Person]) -> str:
    canonical = json.dumps([[step.method, step.path, step.body]
                            for person in people for step in person.calls], sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def show_plan(verb: str, people: list[Person], general: list[str], digest: str) -> int:
    """Print the plan, and return how many problems it holds."""
    for person in people:
        if not person.calls or person.problems:
            continue
        user = person.user
        print(f'{verb:<8} {person.name()}  "{user.get("displayName") or ""}"  ({user["id"]})')
        for step in person.calls:
            print(f"         {step.line}")
    for person in people:
        for note in person.notes:
            print(f"note: {person.name()}: {note}")
    problems = 0
    for problem in general:
        print(f"problem: {problem}")
        problems += 1
    for person in people:
        for problem in person.problems:
            print(f"problem: {person.name()}: {problem}")
            problems += 1
    broken = sum(1 for person in people if person.problems)
    changing = sum(1 for person in people if person.calls and not person.problems)
    calls = sum(len(person.calls) for person in people if not person.problems)
    print(f"plan {digest}: {changing} to change in {calls} call{'s' if calls != 1 else ''}, "
          f"{len(people) - changing - broken} unchanged, {broken} with problems")
    return problems


def send(people: list[Person], token: str, digest: str) -> int:
    """Send every call of the plan in order, stopping at the first refusal."""
    steps = [step for person in people for step in person.calls]
    try:
        pause = max(0.0, float(os.environ.get(PAUSE_ENV, "") or 1.0))
    except ValueError:
        pause = 1.0
    for index, step in enumerate(steps):
        try:
            call(step.method, f"{graph_base()}{step.path}", token, step.body)
        except GraphError as exc:
            left = len(steps) - index - 1
            fail(1, f"{step.method} {step.path}: {exc}. Stopped there, with {left} more "
                    f"call{'s' if left != 1 else ''} not sent: plan again to see what stands")
        print(f"ok    {step.method} {step.path}")
        if step.pause and index + 1 < len(steps):
            time.sleep(pause)  # Learn asks a second between adds to a team's group
    print(f"applied {digest}: {len(steps)} call{'s' if len(steps) != 1 else ''}")
    return 0


def run_plan(args: argparse.Namespace) -> int:
    token = get_token()
    verb = args.command
    try:
        people, general = plan_join(args, token) if verb == "join" else plan_leave(args, token)
    except GraphError as exc:
        fail(1, f"reading the tenant failed, so there is no plan: {exc}")
    digest = digest_of([person for person in people if not person.problems])
    if args.apply is None:
        return 2 if show_plan(verb, people, general, digest) else 0
    if general or any(person.problems for person in people):
        show_plan(verb, people, general, digest)
        fail(2, "the plan has problems, so nothing was sent")
    if not any(person.calls for person in people):
        print(f"plan {digest}: nothing to apply")
        return 0
    if args.apply != digest:
        show_plan(verb, people, general, digest)
        fail(2, f"the plan is now {digest}, not {args.apply}: the request or the tenant "
                "changed since that plan was shown, so nothing was sent. Show this one and "
                "ask again")
    return send(people, token, digest)


def licences(args: argparse.Namespace) -> int:
    token = get_token()
    try:
        skus = read_skus(token)
    except GraphError as exc:
        fail(1, f"reading the tenant's licences failed: {exc}")
    governed: list[str] = []
    lapsed: list[str] = []
    for sku in sorted(skus, key=lambda item: str(item.get("skuPartNumber", ""))):
        name = str(sku.get("skuPartNumber") or sku["skuId"])
        status = sku.get("capabilityStatus") or "Enabled"
        plans = sku.get("servicePlans") or []
        if any(str(plan.get("servicePlanId", "")).casefold() == GOVERNANCE_PLAN for plan in plans):
            # A cancelled or suspended subscription still lists its plans.
            (governed if status in ("Enabled", "Warning") else lapsed).append(
                name if status == "Enabled" else f"{name} ({status})")
        if sku.get("appliesTo") != "User":
            continue
        enabled = (sku.get("prepaidUnits") or {}).get("enabled") or 0
        print(f"{name}  {sku.get('consumedUnits') or 0} of {enabled} assigned"
              + ("" if status == "Enabled" else f"  ({status})"))
    if governed:
        print(f"Entra ID Governance: held, in {', '.join(governed)}")
    elif lapsed:
        print(f"Entra ID Governance: not held: its service plan is only in {', '.join(lapsed)}")
    else:
        print("Entra ID Governance: not held: no subscription carries its service plan")
    return 0


def checked_arguments(args: argparse.Namespace) -> None:
    for ref in args.user:
        if not (IS_GUID.fullmatch(ref) or IS_UPN.fullmatch(ref)):
            fail(2, f"{ref} is not a user's object id or user principal name")
    if args.apply is not None and not IS_DIGEST.fullmatch(args.apply):
        fail(2, "--apply takes the digest on the plan's last line: twelve hex characters")
    if args.command != "join":
        return
    for group in args.group or []:
        if not IS_GUID.fullmatch(group):
            fail(2, "name each group by its object id")
    for licence in args.licence or []:
        if not IS_SKU.fullmatch(licence):
            fail(2, f"{licence} is not a SKU part number, as licences prints them")
    if args.usage_location is not None:
        if not re.fullmatch(r"[A-Za-z]{2}", args.usage_location):
            fail(2, "--usage-location takes a two-letter country code, such as US")
        args.usage_location = args.usage_location.upper()
    if not (args.role or args.group or args.licence):
        fail(2, "name what to give: a --role file, a --group or a --licence")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Onboard and offboard people in Microsoft Entra through Microsoft Graph.")
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("licences", help="print the tenant's licences; sends nothing")
    sub.set_defaults(run=licences)
    sub = commands.add_parser("join", help="plan a joiner's groups and licences")
    sub.add_argument("user", nargs="+", help="a user's object id or user principal name")
    sub.add_argument("--role", action="append", metavar="FILE",
                     help="a role file: the groups and licences a role is given")
    sub.add_argument("--group", action="append", metavar="ID", help="a group's object id")
    sub.add_argument("--licence", action="append", metavar="SKU",
                     help="a licence's SKU part number, as licences prints it")
    sub.add_argument("--usage-location", metavar="CC",
                     help="the country set on a user who has none and is given a licence")
    sub.set_defaults(run=run_plan)
    sub = commands.add_parser("leave", help="plan a leaver's disable, revoke and removals")
    sub.add_argument("user", nargs="+", help="a user's object id or user principal name")
    sub.add_argument("--remove-licences", action="store_true",
                     help="also remove direct licences and leave the groups that assign one")
    sub.add_argument("--revoke", action="store_true",
                     help="revoke sign-in sessions of an account already disabled")
    sub.set_defaults(run=run_plan)
    for name in ("join", "leave"):
        commands.choices[name].add_argument(
            "--apply", metavar="DIGEST",
            help="send the plan, if its digest is this one: the plan the user approved")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        # A console code page that lacks a character of a name must not stop a run.
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")
    if args.command != "licences":
        checked_arguments(args)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
