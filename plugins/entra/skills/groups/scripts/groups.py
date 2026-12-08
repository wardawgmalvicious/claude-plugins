#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Keep Microsoft Entra groups as files, and reconcile them through Microsoft Graph.

    uv run --no-project <skill>/scripts/groups.py plan <folder>
    uv run --no-project <skill>/scripts/groups.py check <folder>     # CI: exit 4 on drift
    uv run --no-project <skill>/scripts/groups.py apply <folder> --plan <digest>   # on a yes
    uv run --no-project <skill>/scripts/groups.py export <folder> <group id> [--name <stem>]
    uv run --no-project <skill>/scripts/groups.py test <file> <user or device id>... [--details]

<skill> is the groups skill's folder, wherever it is installed; --no-project
keeps uv from syncing the Python project of whatever repo it runs in. <folder>
is a folder of a repo, one JSON file per group:

    {
      "id": "<the group's object id: written by apply and export, absent before>",
      "displayName": "sg-finance-all",
      "description": "Everyone in Finance",
      "type": "security",              security | microsoft365
      "mailNickname": "sg-finance-all",
      "membership": "dynamic",         dynamic | assigned
      "rule": "user.department -eq \\"Finance\\"",
      "priority": "standard",          only with a memberOf or Transitive Reports To rule
      "processing": "on",              on | paused; on where left out
      "visibility": "private",         microsoft365 only: private | public; private where left out,
                                       and a problem where left out against a Public group
      "owners": ["<a user's object id>"],
      "notes": "anything for the reader; never sent"
    }

A file holds object ids, never a person's name, and no member list: an assigned
group's members are neither read nor written here.

plan reads each file, checks it against what Learn documents (lengths, the
characters a mail nickname takes, what a rule may combine), reads the live
group and its owners, and prints what apply would send: a group to create, or
the properties and owners that differ. It sends nothing. A file without an id
is a group to create, unless a group of that display name exists, which is a
problem: adopt that one by export. Its last line holds a digest of the plan.

apply plans again and refuses unless --plan names that same digest, so it sends
only the plan the user saw. It creates with POST /v1.0/groups, or /beta/groups for a
file that sets priority (below), owners bound in the same call, and writes the new id into the file; updates with PATCH /groups/{id}
holding only what differs; then adds owners (POST /groups/{id}/owners/$ref)
before it removes any (DELETE /groups/{id}/owners/{id}/$ref). It stops at the
first refusal. It never deletes a group, never changes a group's type or its
membership type, and never touches members.

check is plan for a pipeline: exit 4 where the files and the tenant differ.

export writes the file of an existing group, to adopt it. test asks Graph's
beta evaluateDynamicMembership whether each id would be a member under the
file's rule; it takes a signed-in user's token, never an app's.

The token is GRAPH_TOKEN where set, as a CI identity's is, else the Azure
CLI's: `az account get-access-token --resource-type ms-graph`. The beta endpoint
is the only one that holds dynamicMembershipPriority, so a file that sets
priority to standard has it read there, and written there when it differs or
the group is new; everything else is v1.0. No redirect is followed.

GROUPS_GRAPH_BASE points every call at another Graph root, with no version in
it; the script's suite, in the repo this skill is authored in, uses it for a
local stand-in.

Exit codes: 0 done, or in sync; 1 Graph refused or failed a call; 2 a bad
argument or file, a plan with problems, or a digest that is not the plan's;
3 no token; 4 check found a difference.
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
BASE_ENV = "GROUPS_GRAPH_BASE"
TOKEN_ENV = "GRAPH_TOKEN"
GUID = r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}"
IS_GUID = re.compile(GUID)
KEYS = ("id", "displayName", "description", "type", "mailNickname", "membership", "rule",
        "priority", "processing", "visibility", "owners", "notes")
IS_TOKEN = re.compile(r"[\x21-\x7e]+")
IS_FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
SELECT = ("id,displayName,description,mailNickname,mailEnabled,securityEnabled,groupTypes,"
          "membershipRule,membershipRuleProcessingState,onPremisesSyncEnabled,"
          "isAssignableToRole,visibility")
# Graph creates a Microsoft 365 group with no visibility as Public, and reads an
# empty one as Public (the group resource; Update group), so a file that leaves
# the key out asks for Private, sent at create and compared on every plan; against
# a group that is Public, it is a problem until the file says which it means.
VISIBILITIES = ("private", "public")
# Each limit is the Learn page's: the group resource for the name and the mail
# nickname, the dynamic membership rules page for the rule, Create group for the
# relationships one create binds, the service limits page for a group's owners,
# and the MemberOf Next page for a rule's source groups.
MAX_NAME = 256
MAX_NICKNAME = 64
NICKNAME_BANNED = frozenset('@()\\[]";:<>, ')
MAX_RULE = 3072
MAX_BIND = 20
MAX_OWNERS = 100
MAX_SOURCE_GROUPS = 50
MAX_TRIES = 5
# A quoted span of a rule: double quotes, where a backtick escapes the next
# character, or single quotes, where two stand for one.
QUOTED = re.compile(r'"(?:`.|[^"`])*"|\'(?:\'\'|[^\'])*\'')
DIRECT_REPORTS = re.compile(rf'\s*Direct\s+Reports\s+for\s+"{GUID}"\s*', re.IGNORECASE)
TRANSITIVE = re.compile(rf"transitive reports to {GUID}", re.IGNORECASE)
# Operators are written "with or without the hyphen" (the rules page).
SOURCE_GROUPS = re.compile(r"group\.objectId\s+-?in\s+\[([^\]]*)\]", re.IGNORECASE)
MATCHES = re.compile(r"(?<![\w.])-?(?:not)?match\b")


class GraphError(Exception):
    """A Graph call that failed, with its HTTP status (0 where none came back)."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


@dataclass
class Spec:
    """One group file: its path, what it holds, and what is wrong with it."""

    path: Path
    data: dict = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


@dataclass
class Change:
    """What apply sends for one file."""

    file: str
    action: str  # create or update
    group_id: str | None
    body: dict
    beta: bool
    add_owners: list[str]
    remove_owners: list[str]
    lines: list[str]

    def key(self) -> list:
        return [self.file, self.action, self.group_id, self.body, self.beta,
                self.add_owners, self.remove_owners]


def fail(code: int, message: str) -> NoReturn:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def graph_base(beta: bool = False) -> str:
    root = os.environ.get(BASE_ENV, "").rstrip("/") or GRAPH
    return f"{root}/{'beta' if beta else 'v1.0'}"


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


def bare(rule: str) -> str:
    """The rule with every quoted value emptied, so a value cannot read as syntax."""
    return QUOTED.sub('""', rule)


def shape_of(rule: str) -> str:
    """The rule's syntax alone: values emptied, whitespace single, lower case."""
    return re.sub(r"\s+", " ", bare(rule)).casefold()


def rule_problems(rule: str, kind: str, priority: str | None) -> list[str]:
    """What Learn's rule pages say this rule cannot be."""
    found: list[str] = []
    if len(rule) > MAX_RULE:
        found.append(f"its rule is {len(rule)} characters, over the {MAX_RULE} a rule may be")
    lowered = shape_of(rule)
    users = re.search(r"\buser\.", lowered) is not None
    devices = re.search(r"\bdevice\.", lowered) is not None
    direct = "direct reports for" in lowered
    transitive = "transitive reports to" in lowered
    member_of = re.search(r"\.memberof\b", lowered) is not None
    if direct and not DIRECT_REPORTS.fullmatch(rule):
        found.append('a direct reports rule is exactly Direct Reports for "<the manager\'s '
                     'object id>", and combines with no other expression')
    if transitive and not TRANSITIVE.search(lowered):
        found.append("a Transitive Reports To rule names the manager's object id, unquoted")
    if users and devices:
        found.append("its rule names both user and device properties, and a group holds "
                     "one or the other")
    if devices and kind == "microsoft365":
        found.append("its rule names device properties, and a Microsoft 365 group holds "
                     "users only")
    if transitive and devices:
        found.append("Transitive Reports To takes users only, and its rule names a device "
                     "property")
    if (transitive or member_of) and MATCHES.search(lowered):
        found.append("a memberOf or Transitive Reports To rule cannot use -match or "
                     "-notMatch")
    if (transitive or member_of) and priority != "standard":
        found.append('a memberOf or Transitive Reports To rule needs "priority": '
                     '"standard", which is Microsoft Entra ID Governance\'s tier')
    if priority == "standard" and not (transitive or member_of):
        found.append("standard priority is only for a memberOf or Transitive Reports To "
                     "rule")
    count = sum(len(IS_GUID.findall(sources)) for sources in SOURCE_GROUPS.findall(rule))
    if count > MAX_SOURCE_GROUPS:
        found.append(f"its memberOf rule names {count} source groups, over the "
                     f"{MAX_SOURCE_GROUPS} one rule may name")
    return found


def validate(data: object) -> list[str]:
    """What is wrong with one file's contents, before Graph is asked anything."""
    if not isinstance(data, dict):
        return ["it is not a JSON object"]
    found = [f"it holds a key this script does not know, {name}"
             for name in data if name not in KEYS]
    for name in ("id", "displayName", "description", "type", "mailNickname", "membership",
                 "rule", "priority", "processing", "visibility", "notes"):
        if name in data and not isinstance(data[name], str):
            found.append(f"its {name} is not a string")
    if found:
        return found
    if "id" in data and not IS_GUID.fullmatch(data["id"]):
        found.append("its id is not an object id")
    name = data.get("displayName", "")
    if not name.strip():
        found.append("it has no displayName")
    elif len(name) > MAX_NAME:
        found.append(f"its displayName is {len(name)} characters, over {MAX_NAME}")
    kind = data.get("type")
    if kind not in ("security", "microsoft365"):
        found.append("its type is not security or microsoft365, the two Graph can write")
    nickname = data.get("mailNickname", "")
    if not nickname:
        found.append("it has no mailNickname, which Graph requires of every group")
    elif len(nickname) > MAX_NICKNAME:
        found.append(f"its mailNickname is {len(nickname)} characters, over {MAX_NICKNAME}")
    elif any(ord(char) > 127 or char in NICKNAME_BANNED for char in nickname):
        found.append('its mailNickname holds a character Graph refuses: ASCII only, and '
                     'none of @ ( ) \\ [ ] " ; : < > , or a space')
    membership = data.get("membership")
    priority = data.get("priority")
    if membership not in ("dynamic", "assigned"):
        found.append("its membership is not dynamic or assigned")
    if priority is not None and priority != "standard":
        found.append('its priority is not "standard": leave the key out for the default')
    if data.get("processing", "on") not in ("on", "paused"):
        found.append("its processing is not on or paused")
    if "visibility" in data:
        if kind != "microsoft365":
            found.append("it sets visibility, which is a Microsoft 365 group's")
        elif data["visibility"].casefold() not in VISIBILITIES:
            found.append("its visibility is not private or public: leave the key out "
                         "for private")
    if membership == "dynamic":
        rule = data.get("rule", "")
        if not rule.strip():
            found.append("it is dynamic and has no rule")
        else:
            found.extend(rule_problems(rule, kind or "", priority))
    elif membership == "assigned":
        for name in ("rule", "priority", "processing"):
            if name in data:
                found.append(f"it is assigned, and {name} is a dynamic group's")
    owners = data.get("owners")
    if not isinstance(owners, list) or not owners:
        found.append("it names no owner: list at least one user's object id")
    elif not all(isinstance(owner, str) and IS_GUID.fullmatch(owner) for owner in owners):
        found.append("an owner is not an object id: a file holds ids, never names")
    elif len({owner.casefold() for owner in owners}) != len(owners):
        found.append("it names an owner twice")
    elif len(owners) > MAX_OWNERS:
        found.append(f"it names {len(owners)} owners, over the {MAX_OWNERS} a group may have")
    return found


def load_files(folder: Path) -> list[Spec]:
    """Read every group file of the folder, each with its own problems."""
    if not folder.is_dir():
        fail(2, f"{folder} is not a folder")
    paths = sorted(folder.glob("*.json"))
    if not paths:
        fail(2, f"{folder} holds no group file (*.json)")
    specs: list[Spec] = []
    for path in paths:
        spec = Spec(path)
        try:
            spec.data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, RecursionError) as exc:
            spec.problems.append(f"it is not JSON this script can read ({exc})")
        else:
            spec.problems.extend(validate(spec.data))
        if not isinstance(spec.data, dict):
            spec.data = {}
        specs.append(spec)
    ids: dict[str, str] = {}
    names: dict[str, tuple[str, bool]] = {}
    for spec in specs:
        if spec.problems:
            continue
        group_id = spec.data.get("id", "")
        if group_id and ids.setdefault(group_id.casefold(), spec.path.name) != spec.path.name:
            spec.problems.append(f"its id is also {ids[group_id.casefold()]}'s")
        # Two groups may share a name; a file with no id is found by its name alone.
        name = spec.data["displayName"].casefold()
        first, first_has_id = names.setdefault(name, (spec.path.name, bool(group_id)))
        if first != spec.path.name and not (first_has_id and group_id):
            spec.problems.append(f"its displayName is also {first}'s, and a file with no "
                                 "id is matched by name")
    return specs


def live_type(group: dict) -> str:
    if "Unified" in (group.get("groupTypes") or []):
        return "microsoft365"
    mail, security = bool(group.get("mailEnabled")), bool(group.get("securityEnabled"))
    if security and not mail:
        return "security"
    return "mail-enabled security" if security else "distribution"


def live_membership(group: dict) -> str:
    return "dynamic" if "DynamicMembership" in (group.get("groupTypes") or []) else "assigned"


def read_owners(group_id: str, token: str) -> list[str]:
    """The ids of the group's owners, each checked: one becomes a path in a DELETE."""
    url = f"{graph_base()}/groups/{group_id}/owners?{query(**{'$select': 'id'})}"
    owners: list[str] = []
    for owner in pages(url, token):
        owner_id = owner.get("id")
        if not isinstance(owner_id, str) or not IS_GUID.fullmatch(owner_id):
            raise GraphError(0, "an owner came back with no object id, so the owners "
                                "were not read")
        owners.append(owner_id)
    return owners


def read_priority(group_id: str, token: str) -> str:
    """The group's dynamic membership priority, which only the beta endpoint holds."""
    url = (f"{graph_base(beta=True)}/groups/{group_id}?"
           f"{query(**{'$select': 'id,dynamicMembershipPriority'})}")
    return (call("GET", url, token) or {}).get("dynamicMembershipPriority") or "High"


def on_schedule(rule: str) -> bool:
    """Whether the rule is one of the two kinds that run at Standard priority."""
    shape = shape_of(rule)
    return "transitive reports to" in shape or re.search(r"\.memberof\b", shape) is not None


def hidden_problem(held: str) -> str:
    """Why a Microsoft 365 group whose visibility no file sets stays out of the files."""
    if held.casefold() == "hiddenmembership":
        return ("the group's membership is hidden, which Graph sets only when a group is "
                "created: it is kept in the admin center, not in a file")
    return (f"the group's visibility is {held}, which a file does not set: it is kept in "
            "the admin center, not in a file")


def create_body(data: dict) -> dict:
    """The create call's body for a file with no id: beta where it sets priority, else v1.0."""
    unified = data["type"] == "microsoft365"
    dynamic = data["membership"] == "dynamic"
    body: dict = {
        "displayName": data["displayName"],
        "mailEnabled": unified,
        "mailNickname": data["mailNickname"],
        # The admin center's own groups start security-enabled, Microsoft 365 ones too.
        "securityEnabled": True,
        "groupTypes": [name for name, wanted in (("Unified", unified),
                                                 ("DynamicMembership", dynamic)) if wanted],
        "owners@odata.bind": [f"{GRAPH}/v1.0/users/{owner}" for owner in data["owners"]],
    }
    if "description" in data:
        body["description"] = data["description"]
    if unified:
        body["visibility"] = data.get("visibility", "private").capitalize()
    if dynamic:
        body["membershipRule"] = data["rule"]
        body["membershipRuleProcessingState"] = data.get("processing", "on").capitalize()
    if data.get("priority") == "standard":
        body["dynamicMembershipPriority"] = "Standard"
    return body


def plan_create(spec: Spec, token: str) -> Change | None:
    data = spec.data
    name = data["displayName"]
    named = "displayName eq '" + name.replace("'", "''") + "'"
    url = f"{graph_base()}/groups?{query(**{'$filter': named, '$select': 'id'})}"
    existing = list(pages(url, token))
    if existing:
        spec.problems.append(
            f'{len(existing)} group{"s" if len(existing) != 1 else ""} named "{name}" '
            "already exist, and this file has no id: adopt one with export, or rename")
        return None
    if len(data["owners"]) > MAX_BIND:
        spec.problems.append(f"a create binds at most {MAX_BIND} owners, and it names "
                             f"{len(data['owners'])}: create with fewer, then add the rest")
        return None
    body = create_body(data)
    beta = "dynamicMembershipPriority" in body
    shape = f"{data['type']}, {data['membership']}"
    lines = [f'create   {spec.path.name}  "{name}"  ({shape}, {len(data["owners"])} '
             f'owner{"s" if len(data["owners"]) != 1 else ""})']
    if "visibility" in body:
        lines.append(f"         visibility: {body['visibility']}")
    if data["membership"] == "dynamic":
        lines.append(f"         rule: {data['rule']}")
    if beta:
        lines.append("         priority: Standard, sent to the beta endpoint")
    return Change(spec.path.name, "create", None, body, beta, [], [], lines)


def plan_update(spec: Spec, token: str) -> Change | None:
    data = spec.data
    group_id = data["id"]
    try:
        group = call("GET", f"{graph_base()}/groups/{group_id}?{query(**{'$select': SELECT})}",
                     token) or {}
    except GraphError as exc:
        if exc.status != 404:
            raise
        spec.problems.append("its id names no group in this tenant: deleted, or another "
                             "tenant's file. Nothing is created over an id")
        return None
    kind, membership = live_type(group), live_membership(group)
    if group.get("onPremisesSyncEnabled"):
        spec.problems.append("the group is synced from on-premises Active Directory, and "
                             "is changed there")
        return None
    if group.get("isAssignableToRole"):
        spec.problems.append("the group is role-assignable, so its owners decide who holds "
                             "a directory role: it is kept in the admin center, not in a file")
        return None
    if kind != data["type"]:
        spec.problems.append(f"the group is a {kind} group and the file says {data['type']}: "
                             "a group's type does not change"
                             + ("" if kind in ("security", "microsoft365")
                                else ", and Graph only reads this type"))
        return None
    if membership != data["membership"]:
        spec.problems.append(f"the group's membership is {membership} and the file says "
                             f"{data['membership']}: change the membership type in the "
                             "admin center, then plan again")
        return None
    held_visibility = group.get("visibility") or "Public"
    if kind == "microsoft365" and held_visibility.casefold() not in VISIBILITIES:
        spec.problems.append(hidden_problem(held_visibility))
        return None
    # A file written before the key asks for Private, so against a Public group it
    # would plan a switch no one chose: it says which it means before anything is sent.
    if (kind == "microsoft365" and "visibility" not in data
            and held_visibility.casefold() == "public"):
        spec.problems.append('the group is Public and the file sets no visibility, which '
                             'asks for Private: add "visibility": "public" to keep it '
                             'Public, or "private" to make it Private')
        return None
    body: dict = {}
    lines: list[str] = []

    def differ(key: str, wanted: str, held: str | None, label: str) -> None:
        if wanted != (held or ""):
            body[key] = wanted
            lines.append(f"         {label}: {held or '(none)'}  ->  {wanted}")

    differ("displayName", data["displayName"], group.get("displayName"), "displayName")
    if "description" in data:
        differ("description", data["description"], group.get("description"), "description")
    differ("mailNickname", data["mailNickname"], group.get("mailNickname"), "mailNickname")
    if membership == "dynamic":
        differ("membershipRule", data["rule"].strip(),
               (group.get("membershipRule") or "").strip(), "rule")
        wanted = data.get("processing", "on").capitalize()
        held = group.get("membershipRuleProcessingState") or "On"
        if wanted.casefold() != held.casefold():
            body["membershipRuleProcessingState"] = wanted
            lines.append(f"         processing: {held}  ->  {wanted}")
    if kind == "microsoft365":
        wanted = data.get("visibility", "private").capitalize()
        if wanted.casefold() != held_visibility.casefold():
            body["visibility"] = wanted
            lines.append(f"         visibility: {held_visibility}  ->  {wanted}")
    beta = False
    if data.get("priority") == "standard":
        held = read_priority(group_id, token)
        if held.casefold() != "standard":
            body["dynamicMembershipPriority"] = "Standard"
            beta = True
            lines.append(f"         priority: {held}  ->  Standard, sent to the beta endpoint")
    held_owners = {owner.casefold(): owner for owner in read_owners(group_id, token)}
    wanted_owners = {owner.casefold(): owner for owner in data["owners"]}
    add = sorted(wanted_owners[key] for key in wanted_owners.keys() - held_owners.keys())
    remove = sorted(held_owners[key] for key in held_owners.keys() - wanted_owners.keys())
    if add or remove:
        lines.append(f"         owners: {len(add)} to add, {len(remove)} to remove")
        lines.extend(f"           add {owner}" for owner in add)
        lines.extend(f"           remove {owner}" for owner in remove)
    if not (body or add or remove):
        return None
    head = f'update   {spec.path.name}  "{group.get("displayName") or data["displayName"]}"'
    return Change(spec.path.name, "update", group_id, body, beta, add, remove, [head, *lines])


def make_plan(folder: Path, token: str) -> tuple[list[Spec], list[Change], str]:
    """Read the files and the tenant, and return the specs, the changes and their digest."""
    specs = load_files(folder)
    changes: list[Change] = []
    for spec in specs:
        if spec.problems:
            continue
        try:
            change = plan_update(spec, token) if "id" in spec.data else plan_create(spec, token)
        except GraphError as exc:
            fail(1, f"reading the tenant for {spec.path.name} failed, so there is no plan: {exc}")
        if change is not None:
            changes.append(change)
    canonical = json.dumps([change.key() for change in changes], sort_keys=True)
    return specs, changes, hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def show_plan(specs: list[Spec], changes: list[Change], digest: str) -> int:
    """Print the plan, and return how many problems it holds."""
    for change in changes:
        print("\n".join(change.lines))
    problems = 0
    for spec in specs:
        for problem in spec.problems:
            print(f"problem: {spec.path.name}: {problem}")
            problems += 1
    creates = sum(1 for change in changes if change.action == "create")
    broken = sum(1 for spec in specs if spec.problems)
    in_sync = len(specs) - len(changes) - broken
    print(f"plan {digest}: {creates} to create, {len(changes) - creates} to update, "
          f"{in_sync} in sync, {broken} with problems")
    return problems


def plan(args: argparse.Namespace) -> int:
    specs, changes, digest = make_plan(Path(args.folder), get_token())
    if show_plan(specs, changes, digest):
        return 2
    return 4 if args.command == "check" and changes else 0


def write_id(path: Path, group_id: str) -> None:
    """Put the new group's id first in its file, so the next plan reads that group."""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    kept = {"id": group_id, **{key: value for key, value in data.items() if key != "id"}}
    write_file(path, kept)


def write_file(path: Path, data: dict) -> None:
    """Write a group file whole or not at all: a temporary file, then a rename over."""
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    scratch = path.with_name(path.name + ".tmp")
    try:
        scratch.write_text(text, encoding="utf-8", newline="\n")
        os.replace(scratch, path)
    finally:
        scratch.unlink(missing_ok=True)


def send(change: Change, folder: Path, token: str) -> None:
    """Send one file's calls, printing each as it returns."""
    base = graph_base(change.beta)
    group_id = change.group_id
    if change.action == "create":
        created = call("POST", f"{base}/groups", token, change.body) or {}
        group_id = created.get("id")
        if not isinstance(group_id, str) or not IS_GUID.fullmatch(group_id):
            raise GraphError(0, "the create answered with no id, so whether the group "
                                "exists is unknown")
        # The file first: a print that fails must not lose the only copy of the id.
        try:
            write_id(folder / change.file, group_id)
        except (OSError, ValueError) as exc:
            raise GraphError(0, f"the group exists as {group_id}, but its id could not be "
                                f"written into {change.file} ({exc}): add it by hand "
                                "before the next plan") from exc
        print(f"ok    POST groups  {change.file}  id {group_id}")
        return
    if change.body:
        call("PATCH", f"{base}/groups/{group_id}", token, change.body)
        print(f"ok    PATCH groups/{group_id}  {change.file}  {', '.join(sorted(change.body))}")
    for owner in change.add_owners:
        call("POST", f"{graph_base()}/groups/{group_id}/owners/$ref", token,
             {"@odata.id": f"{GRAPH}/v1.0/users/{owner}"})
        print(f"ok    POST groups/{group_id}/owners/$ref  {change.file}  {owner}")
    for owner in change.remove_owners:
        call("DELETE", f"{graph_base()}/groups/{group_id}/owners/{owner}/$ref", token)
        print(f"ok    DELETE groups/{group_id}/owners/{owner}/$ref  {change.file}")


def apply(args: argparse.Namespace) -> int:
    folder = Path(args.folder)
    token = get_token()
    specs, changes, digest = make_plan(folder, token)
    if any(spec.problems for spec in specs):
        show_plan(specs, changes, digest)
        fail(2, "the plan has problems, so nothing was sent")
    if not changes:
        print(f"plan {digest}: nothing to apply")
        return 0
    if args.plan != digest:
        show_plan(specs, changes, digest)
        fail(2, f"the plan is now {digest}, not {args.plan}: the files or the tenant changed "
                "since that plan was shown, so nothing was sent. Show this one and ask again")
    for index, change in enumerate(changes):
        try:
            send(change, folder, token)
        except GraphError as exc:
            left = len(changes) - index - 1
            fail(1, f"{change.file}: {exc}. Stopped there, with {left} more "
                    f"file{'s' if left != 1 else ''} not sent: plan again to see what stands")
    print(f"applied {digest}: {len(changes)} file{'s' if len(changes) != 1 else ''}")
    return 0


def export(args: argparse.Namespace) -> int:
    folder = Path(args.folder)
    if not IS_GUID.fullmatch(args.group):
        fail(2, "name the group by its object id")
    if args.name and not IS_FILE_NAME.fullmatch(args.name):
        fail(2, "--name is a file's name: letters, digits, dots, hyphens and underscores")
    token = get_token()
    try:
        group = call("GET", f"{graph_base()}/groups/{args.group}?{query(**{'$select': SELECT})}",
                     token) or {}
        owners = read_owners(args.group, token)
        rule = group.get("membershipRule") or ""
        standard = (live_membership(group) == "dynamic" and on_schedule(rule)
                    and read_priority(args.group, token).casefold() == "standard")
    except GraphError as exc:
        fail(1, f"reading the group failed: {exc}")
    kind = live_type(group)
    if kind not in ("security", "microsoft365"):
        fail(2, f"that is a {kind} group, which Graph only reads: it is kept in Exchange")
    if group.get("onPremisesSyncEnabled"):
        fail(2, "that group is synced from on-premises Active Directory, and is kept there")
    if group.get("isAssignableToRole"):
        fail(2, "that group is role-assignable, so its owners decide who holds a directory "
                "role: it is kept in the admin center, not in a file")
    visibility = (group.get("visibility") or "Public").casefold()
    if kind == "microsoft365" and visibility not in VISIBILITIES:
        fail(2, hidden_problem(group["visibility"]))
    name = group.get("displayName") or ""
    stem = args.name or re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-") or args.group
    path = folder / f"{stem}.json"
    if path.exists():
        fail(2, f"{path} exists: name another file with --name")
    data: dict = {"id": group["id"], "displayName": name}
    if group.get("description"):
        data["description"] = group["description"]
    data |= {"type": kind, "mailNickname": group.get("mailNickname") or "",
             "membership": live_membership(group)}
    if data["membership"] == "dynamic":
        data["rule"] = rule
        if standard:
            data["priority"] = "standard"
        if (group.get("membershipRuleProcessingState") or "On").casefold() == "paused":
            data["processing"] = "paused"
    if kind == "microsoft365":
        data["visibility"] = visibility
    data["owners"] = sorted(owners)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        write_file(path, data)
    except (OSError, ValueError) as exc:
        fail(2, f"{path} could not be written ({exc})")
    print(f"wrote {path}")
    for problem in validate(data):
        print(f"note: before a plan passes, {problem}")
    return 0


def test(args: argparse.Namespace) -> int:
    path = Path(args.file)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        fail(2, f"{path} is not JSON this script can read ({exc})")
    rule = data.get("rule") if isinstance(data, dict) else None
    if not isinstance(rule, str) or not rule.strip():
        fail(2, f"{path} holds no rule to test")
    if not all(IS_GUID.fullmatch(member) for member in args.member):
        fail(2, "name each user or device by its object id")
    token = get_token()
    url = f"{graph_base(beta=True)}/groups/evaluateDynamicMembership"
    for member in args.member:
        try:
            answer = call("POST", url, token, {"memberId": member, "membershipRule": rule}) or {}
        except GraphError as exc:
            fail(1, f"testing {member} failed: {exc}")
        result = answer.get("membershipRuleEvaluationResult")
        if result is True:
            verdict = "would be a member"
        elif result is False:
            verdict = "would not be a member"
        else:
            verdict = "no verdict came back"
        print(f"{member}: {verdict}")
        if args.details:
            print(json.dumps(answer.get("membershipRuleEvaluationDetails"), indent=1,
                             ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Keep Microsoft Entra groups as files and reconcile them through Graph.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("plan", "print what apply would send; sends nothing"),
                       ("check", "plan, with exit 4 where anything differs")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("folder")
        sub.set_defaults(run=plan)
    sub = commands.add_parser("apply", help="send the plan whose digest --plan names")
    sub.add_argument("folder")
    sub.add_argument("--plan", required=True, metavar="DIGEST",
                     help="the digest on the last line of the plan the user approved")
    sub.set_defaults(run=apply)
    sub = commands.add_parser("export", help="write the file of an existing group")
    sub.add_argument("folder")
    sub.add_argument("group", help="the group's object id")
    sub.add_argument("--name", help="the file's name, less .json")
    sub.set_defaults(run=export)
    sub = commands.add_parser("test", help="ask Graph whether each id matches a file's rule")
    sub.add_argument("file")
    sub.add_argument("member", nargs="+", help="a user's or device's object id")
    sub.add_argument("--details", action="store_true",
                     help="print what each expression read, which holds the person's values")
    sub.set_defaults(run=test)
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        # A console code page that lacks a character of a file's name must not stop a run.
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
