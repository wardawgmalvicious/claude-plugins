#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Audit Microsoft Entra user profiles and reporting lines through Microsoft Graph.

    uv run --no-project <skill>/scripts/org-data.py fetch <folder>
    uv run --no-project <skill>/scripts/org-data.py report <folder> [--names] [--include-guests]
    uv run --no-project <skill>/scripts/org-data.py apply <folder>     # the plan, nothing sent
    uv run --no-project <skill>/scripts/org-data.py apply <folder> --write <digest>   # on a yes
    uv run --no-project <skill>/scripts/org-data.py tree <folder> [--root <upn>] [--depth <n>]

<skill> is the org-data skill's folder, wherever it is installed; --no-project
keeps uv from syncing the Python project of whatever repo it runs in. <folder>
holds everything a run reads and writes, and it holds employees' personal data:
fetch refuses one that git would track.

fetch reads every user with $expand=manager, following @odata.nextLink until
none comes back, and writes users.json. It selects only what the audit reads
and keeps only the manager's id. The token is GRAPH_TOKEN where set, as a CI
identity's is, else the Azure CLI's: `az account get-access-token
--resource-type ms-graph`. The request goes out from here and not through
`az rest`, because from PowerShell az.cmd cuts a URL at its first `&`, so the
call goes out with one query parameter (observed 2026-12-06, az 2.90.0).

report counts, over enabled, licensed members: how many hold each attribute;
values spelled several ways; accounts with a licence and neither title nor
department; enabled members with no licence; managers disabled, unlicensed or
not among the users read; reporting cycles; and how many separate trees the
manager links make. It prints counts only, unless --names; the spellings go to
spellings.csv, the people behind each finding to findings.csv, and the sheet to
fill to fix-list.csv, which a second run keeps unless --new-list.

apply reads fix-list.csv back: a cell that differs from what report wrote into
it, which fix-list.base.json records, is a change, and an empty cell changes
nothing, so it never clears a value and a cell left alone never undoes what the
tenant changed since. A value a spreadsheet rewrote as a number or a date, 00123
as 123 or 3-14 as 14-Mar, is a problem, not a change. Bare,
it writes plan.csv and prints counts after a digest of the changes, as
`plan <digest>: ...`; a row it cannot apply is a problem, and --write refuses
while any stands. --write <digest> plans again and sends only where the digest
is the same, so a sheet saved, or users.json fetched, after the user approved
the plan sends nothing they did not see. It sends PATCH /users/{id} for the
attributes and PUT /users/{id}/manager/$ref for the manager, one user at a
time, and stops at the first refusal, logging each call to apply-log.csv.

tree writes tree.mmd, a Mermaid flowchart of the manager links, for mmdc.

ORG_DATA_GRAPH_BASE points every call at another Graph root; the script's
suite, in the repo this skill is authored in, uses it for a local stand-in.

Exit codes: 0 done; 1 Graph refused or failed a call; 2 a bad argument, input
or folder, a plan with problems, or a digest that is not the plan's; 3 no token.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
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
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import NoReturn

GRAPH = "https://graph.microsoft.com/v1.0"
BASE_ENV = "ORG_DATA_GRAPH_BASE"
TOKEN_ENV = "GRAPH_TOKEN"
ATTRIBUTES = (
    "department", "jobTitle", "companyName", "officeLocation", "employeeId", "employeeType",
)
SELECT = (
    "id", "userPrincipalName", "displayName", "userType", "accountEnabled",
    "assignedLicenses", "onPremisesSyncEnabled", *ATTRIBUTES,
)
VARIANT_ATTRIBUTES = ("department", "companyName", "officeLocation", "employeeType")
# The user resource's stated maximums; it states none for the other attributes.
MAX_LENGTH = {"department": 64, "companyName": 64, "jobTitle": 128, "employeeId": 16}
SHEET = ("id", "userPrincipalName", "displayName", "manager", *ATTRIBUTES)
# What report wrote into each cell of the sheet, so apply can tell a cell the
# user changed from one the tenant has changed since.
BASELINE = "fix-list.base.json"
# Every file a run writes: each holds names, so git must ignore each.
OUTPUTS = ("users.json", "findings.csv", "spellings.csv", "fix-list.csv", BASELINE, "plan.csv",
           "apply-log.csv", "tree.mmd")
# What Excel saved back for a cell nobody edited (observed 2026-12-06, Excel 16.0
# build 20625, en-US): 00123 as 123 and 12.50 as 12.5; 123456789012 as 1.23457E+11
# and 1E5 as 1.00E+05; 3-14, 3/14, 10-12, MAR1 and March 14 as 14-Mar, 12-Oct or
# 1-Mar; 3-2024 and Mar-2024 as Mar-24, and Mar-24 as 24-Mar; 14-Mar-2024 as
# 14-Mar-24; 1-2-3 and 2003-01-02 as 1/2/2003, the machine's short date. The other
# numeric forms below are short dates elsewhere, and another language's month
# names are not known here.
SCIENTIFIC = re.compile(r"\d(\.\d+)?E\+\d+", re.IGNORECASE)
PLAIN_NUMBER = re.compile(r"\d+(\.\d+)?")
MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
WRITTEN_DATE = re.compile(
    rf"\d{{1,2}}-(?:{MONTHS})(?:-\d{{2,4}})?|(?:{MONTHS})-\d{{2}}"
    r"|\d{1,2}[/.]\d{1,2}[/.]\d{4}|\d{1,2}-\d{1,2}-\d{4}|\d{4}[-/.]\d{1,2}[-/.]\d{1,2}",
    re.IGNORECASE)
MAX_TRIES = 5
WIDE_TREE = 80
IS_TOKEN = re.compile(r"[\x21-\x7e]+")
IS_DIGEST = re.compile(r"[0-9a-f]{12}")


class GraphError(Exception):
    """A Graph call that failed, with its HTTP status (0 where none came back)."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def fail(code: int, message: str) -> NoReturn:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def graph_base() -> str:
    return os.environ.get(BASE_ENV, "").rstrip("/") or GRAPH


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
        return min(float(value or ""), 120.0)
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
            raise GraphError(0, f"no answer from {urllib.parse.urlsplit(url).netloc}: {exc.reason}") from exc
        except (OSError, http.client.HTTPException, ValueError) as exc:
            # urlopen wraps only a failed send: a timeout or a dropped connection
            # while reading the answer, or a body that is not JSON, arrives bare.
            # Only its type is printed: its text can quote a header.
            raise GraphError(0, f"no complete answer from {urllib.parse.urlsplit(url).netloc} "
                                f"({type(exc).__name__}), so whether the call applied is "
                                "unknown") from exc
    raise GraphError(429, "HTTP 429 after every retry")


def refuse_tracked(folder: Path) -> None:
    """Stop where git would track the folder: its files hold personal data."""
    git = shutil.which("git")
    probe = folder
    while not probe.is_dir():
        if probe.parent == probe:  # a drive or share that is not there is its own parent
            fail(2, f"{folder} is on a drive or share that is not there")
        probe = probe.parent
    if git is None:
        return
    inside = subprocess.run([git, "-C", str(probe), "rev-parse", "--is-inside-work-tree"],
                            capture_output=True, text=True, check=False)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return
    for name in OUTPUTS:
        ignored = subprocess.run([git, "-C", str(probe), "check-ignore", "-q", str(folder / name)],
                                 capture_output=True, text=True, check=False)
        if ignored.returncode != 0:
            fail(2, f"{folder} is inside a git working tree that does not ignore its {name}, "
                    "and these files hold employees' personal data: name a folder outside the "
                    "repo, or ignore this one whole first")


def write_csv(path: Path, header: tuple[str, ...], rows: list[tuple]) -> None:
    # utf-8-sig, so Excel reads accented names; newline="" leaves the csv module's CRLF alone.
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def fetch(args: argparse.Namespace) -> int:
    folder = Path(args.folder).resolve()
    refuse_tracked(folder)
    token = get_token()
    base = graph_base()
    origin = urllib.parse.urlsplit(base)[:2]
    query = urllib.parse.urlencode(
        {"$select": ",".join(SELECT), "$expand": "manager", "$top": "999"}, safe="$,")
    url: str | None = f"{base}/users?{query}"
    users: list[dict] = []
    pages = 0
    while url:
        if urllib.parse.urlsplit(url)[:2] != origin:
            fail(1, "the next page's link points at another host, so it was not followed "
                    "and nothing was written")
        try:
            page = call("GET", url, token) or {}
        except GraphError as exc:
            fail(1, f"reading users failed on page {pages + 1}, so nothing was written: {exc}")
        for user in page.get("value", []):
            manager = user.get("manager") or {}
            kept = {name: user.get(name) for name in SELECT}
            kept["managerId"] = manager.get("id")
            kept["managerType"] = manager.get("@odata.type")
            users.append(kept)
        pages += 1
        url = page.get("@odata.nextLink")
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = json.dumps({"fetched": stamp, "users": users}, indent=1, ensure_ascii=False)
    (folder / "users.json").write_text(payload + "\n", encoding="utf-8", newline="\n")
    print(f"read {len(users)} users in {pages} page{'s' if pages != 1 else ''}")
    print(f"wrote {folder / 'users.json'}")
    return 0


def load(folder: Path) -> list[dict]:
    path = folder / "users.json"
    if not path.is_file():
        fail(2, f"{path} is missing: run fetch first")
    try:
        return json.loads(path.read_text(encoding="utf-8"))["users"]
    except (ValueError, KeyError, TypeError):
        fail(2, f"{path} is not what fetch writes: run fetch again")


def licensed(user: dict) -> bool:
    return bool(user.get("assignedLicenses"))


def people(users: list[dict], include_guests: bool) -> list[dict]:
    """The audit's population: enabled, licensed members, guests on request."""
    return [user for user in users
            if user.get("accountEnabled") and licensed(user)
            and (include_guests or user.get("userType") != "Guest")]


def spelling_key(value: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", value.casefold().replace("&", " and ")).split())


def variants(population: list[dict], attribute: str) -> list[Counter]:
    """Values of one attribute that differ only in case, spacing or punctuation."""
    groups: dict[str, Counter] = defaultdict(Counter)
    for user in population:
        value = user.get(attribute)
        if value:
            groups[spelling_key(value)][value] += 1
    return [spellings for _, spellings in sorted(groups.items()) if len(spellings) > 1]


def find_cycles(manager_of: dict[str, str | None]) -> list[list[str]]:
    """Each loop in the manager links, as the ids on it, found once."""
    state: dict[str, int] = {}
    cycles: list[list[str]] = []
    for start in manager_of:
        path: list[str] = []
        node: str | None = start
        while node is not None and node in manager_of and node not in state:
            state[node] = 1
            path.append(node)
            node = manager_of[node]
        if node is not None and state.get(node) == 1 and node in path:
            cycles.append(path[path.index(node):])
        for visited in path:
            state[visited] = 2
    return cycles


def label(user: dict) -> str:
    return user.get("userPrincipalName") or user["id"]


def report(args: argparse.Namespace) -> int:
    folder = Path(args.folder).resolve()
    users = load(folder)
    by_id = {user["id"]: user for user in users}
    population = people(users, args.include_guests)
    total = len(population)
    members = [user for user in users if user.get("userType") != "Guest"]
    print(f"users read: {len(users)} ({len(users) - len(members)} guests, "
          f"{sum(1 for user in members if not user.get('accountEnabled'))} disabled members)")
    kind = "accounts" if args.include_guests else "members"
    print(f"audited: {total} enabled, licensed {kind}")
    if not total:
        print("nothing to audit: no enabled, licensed account was read")
        return 0

    filled = {"manager": sum(1 for user in population if user.get("managerId"))}
    filled.update({name: sum(1 for user in population if user.get(name)) for name in ATTRIBUTES})
    print()
    print(f"{'attribute':<16}{'set':>6}{'of':>6}{'':>3}share")
    for name, count in filled.items():
        print(f"{name:<16}{count:>6}{total:>6}{'':>3}{round(100 * count / total)}%")
    unused = {name for name in ATTRIBUTES if not filled[name]}
    if unused:
        print(f"set on nobody, so left off the gap check: {', '.join(sorted(unused))}")

    spelled: dict[str, list[Counter]] = {name: variants(population, name) for name in VARIANT_ATTRIBUTES}
    if any(spelled.values()):
        print()
        print("spelled several ways:")
        for name, groups in spelled.items():
            for spellings in groups:
                if args.names:
                    shown = ", ".join(f"{json.dumps(value, ensure_ascii=False)} x{count}"
                                      for value, count in spellings.most_common())
                else:
                    shown = f"{len(spellings)} spellings, {sum(spellings.values())} users"
                print(f"  {name}: {shown}")
    variant_values = {name: {value for group in groups for value in group}
                      for name, groups in spelled.items()}

    findings: list[tuple[str, dict, str]] = []
    for user in population:
        if not user.get("jobTitle") and not user.get("department"):
            findings.append(("licensed-no-title-no-department", user, "shared or service account?"))
    for user in members:
        if user.get("accountEnabled") and not licensed(user):
            findings.append(("enabled-no-licence", user, ""))
    reports: dict[str, list[dict]] = defaultdict(list)
    for user in population:
        if user.get("managerId"):
            reports[user["managerId"]].append(user)
    for manager_id, direct in reports.items():
        manager = by_id.get(manager_id)
        note = f"{len(direct)} direct report{'s' if len(direct) != 1 else ''}"
        if manager is None:
            kind_read = (direct[0].get("managerType") or "unknown type").rsplit(".", 1)[-1]
            findings.extend(("manager-not-a-user-read", user, f"manager is a {kind_read}")
                            for user in direct)
        elif not manager.get("accountEnabled"):
            findings.append(("manager-disabled", manager, note))
        elif not licensed(manager):
            findings.append(("manager-unlicensed", manager, note))
    cycles = find_cycles({user["id"]: user.get("managerId") for user in users})
    for cycle in cycles:
        chain = " -> ".join(label(by_id[uid]) for uid in [*cycle, cycle[0]])
        findings.extend(("reporting-cycle", by_id[uid], chain) for uid in cycle)
    tops = [user for user in population if not user.get("managerId") and reports.get(user["id"])]
    alone = [user for user in population if not user.get("managerId") and not reports.get(user["id"])]

    counts = Counter(finding for finding, _, _ in findings)
    print()
    print("findings:")
    for finding in ("licensed-no-title-no-department", "enabled-no-licence", "manager-disabled",
                    "manager-unlicensed", "manager-not-a-user-read"):
        print(f"  {finding}: {counts[finding]}")
    print(f"  reporting-cycle: {len(cycles)} ({counts['reporting-cycle']} people)")
    print(f"  top of a tree (no manager, with reports): {len(tops)}")
    print(f"  in no tree (no manager, no reports): {len(alone)}")
    if args.names:
        for finding, user, detail in findings:
            print(f"  {finding}: {user.get('displayName') or ''} <{label(user)}> {detail}".rstrip())

    write_csv(folder / "findings.csv", ("finding", "id", "userPrincipalName", "displayName", "detail"),
              [(finding, user["id"], user.get("userPrincipalName") or "", user.get("displayName") or "",
                detail) for finding, user, detail in findings])
    spelling_rows = [(name, value, count) for name, groups in spelled.items()
                     for spellings in groups for value, count in spellings.most_common()]
    write_csv(folder / "spellings.csv", ("attribute", "spelling", "users"), spelling_rows)
    print()
    print(f"wrote {folder / 'findings.csv'} ({len(findings)} rows)")
    print(f"wrote {folder / 'spellings.csv'} ({len(spelling_rows)} rows)")

    sheet = folder / "fix-list.csv"
    if sheet.exists() and not args.new_list:
        print(f"kept {sheet} as it is: pass --new-list to replace it")
        return 0
    rows = []
    for user in sorted(population, key=lambda item: (item.get("department") or "", label(item))):
        gap = not user.get("managerId") or any(
            not user.get(name) for name in ATTRIBUTES if name not in unused)
        odd = any(user.get(name) in variant_values[name] for name in VARIANT_ATTRIBUTES)
        if args.all_rows or gap or odd:
            manager = by_id.get(user.get("managerId") or "")
            rows.append((user["id"], user.get("userPrincipalName") or "", user.get("displayName") or "",
                         label(manager) if manager else (user.get("managerId") or ""),
                         *(user.get(name) or "" for name in ATTRIBUTES)))
    write_csv(sheet, SHEET, rows)
    written = {row[0]: dict(zip(SHEET[3:], row[3:])) for row in rows}
    (folder / BASELINE).write_text(json.dumps(written, indent=1, ensure_ascii=False) + "\n",
                                   encoding="utf-8", newline="\n")
    print(f"wrote {sheet} ({len(rows)} rows)")
    return 0


def load_baseline(folder: Path) -> dict[str, dict[str, str]]:
    """What report wrote into the sheet, by user id; empty where it left no record."""
    path = folder / BASELINE
    if not path.is_file():
        print(f"note: {path.name} is missing, so each cell is compared with users.json instead")
        return {}
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        fail(2, f"{path} is not what report writes: run report --new-list and fill the sheet again")
    if not isinstance(baseline, dict):
        fail(2, f"{path} is not what report writes: run report --new-list and fill the sheet again")
    return baseline


def date_parts(value: str) -> tuple[list[int], str]:
    """A written date's numbers and month name, whatever their order.

    A four-digit year counts by its last two, since 14-Mar-2024 comes back 14-Mar-24.
    """
    month = re.search(MONTHS, value, re.IGNORECASE)
    numbers = sorted(int(number) % 100 if len(number) == 4 else int(number)
                     for number in re.findall(r"\d+", value))
    return numbers, month.group().lower() if month else ""


def spreadsheet_rewrite(before: str, after: str) -> str | None:
    """Name what a spreadsheet's conversion made of before, a number or a date, if after is that."""
    if not any(character.isdigit() for character in before):
        return None  # it converts nothing that holds no digit
    if SCIENTIFIC.fullmatch(after) and not SCIENTIFIC.fullmatch(before):
        return "number"
    # One number written shorter: zeros lost from the front, or after the point.
    if (PLAIN_NUMBER.fullmatch(before) and PLAIN_NUMBER.fullmatch(after)
            and len(after) < len(before) and Decimal(after) == Decimal(before)):
        return "number"
    if WRITTEN_DATE.fullmatch(after):
        # A value that was no date is one now; or one date came back written another way.
        if not WRITTEN_DATE.fullmatch(before) or date_parts(before) == date_parts(after):
            return "date"
    return None


def build_plan(folder: Path, users: list[dict]) -> tuple[list[dict], list[str], list[tuple]]:
    """Read fix-list.csv against users.json: the changes, the problems, plan.csv's rows."""
    sheet = folder / "fix-list.csv"
    if not sheet.is_file():
        fail(2, f"{sheet} is missing: run report first")
    by_id = {user["id"]: user for user in users}
    by_upn = {(user.get("userPrincipalName") or "").casefold(): user for user in users}
    by_upn.pop("", None)
    try:
        with sheet.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if "id" not in (reader.fieldnames or []):
                fail(2, f"{sheet} has no id column: it is not report's sheet")
            rows = list(reader)
    except UnicodeDecodeError:
        fail(2, f"{sheet} is not UTF-8: save it again as CSV UTF-8 (Comma delimited)")
    baseline = load_baseline(folder)
    changes: list[dict] = []
    problems: list[str] = []
    plan_rows: list[tuple] = []
    seen: set[str] = set()
    for line, row in enumerate(rows, start=2):
        uid = (row.get("id") or "").strip()
        user = by_id.get(uid)
        if user is None:
            problems.append(f"line {line}: its id is not among the users read")
            continue
        if uid in seen:
            problems.append(f"line {line}: a second row for one user")
            continue
        seen.add(uid)
        # A cell is a change where it differs from what report wrote into it, so one
        # left alone never undoes what the tenant changed since; a row report did not
        # write is held against users.json.
        written = baseline.get(uid) or {}
        properties: dict[str, str] = {}
        bad = False
        for name in ATTRIBUTES:
            raw = row.get(name)
            current = user.get(name) or ""
            before = str(written.get(name, current))
            if raw is None or raw == before:
                continue
            new = raw.strip()
            # A stray space deleted on the sheet, which report lists as a second
            # spelling, is sent while the tenant still holds the spaced value; a
            # spreadsheet trimming a cell nobody touched never undoes a later change.
            if not new or new in (before, current):
                continue
            if new == before.strip() and before != current:
                continue
            rewritten = spreadsheet_rewrite(before.strip(), new)
            if rewritten:
                problems.append(f"line {line}: {name} {before} came back as {new}, as a "
                                f"spreadsheet saves a {rewritten}: put it back")
                bad = True
                continue
            if len(new) > MAX_LENGTH.get(name, len(new)):
                problems.append(f"line {line}: {name} is {len(new)} characters, over its "
                                f"{MAX_LENGTH[name]}")
                bad = True
                continue
            properties[name] = new
        manager_id = None
        cell = (row.get("manager") or "").strip()
        manager_now = by_id.get(user.get("managerId") or "")
        manager_before = written.get(
            "manager", label(manager_now) if manager_now else (user.get("managerId") or ""))
        if cell and cell.casefold() != str(manager_before).strip().casefold():
            target = by_id.get(cell) or by_upn.get(cell.casefold())
            if target is None:
                problems.append(f"line {line}: its manager is not among the users read")
                bad = True
            elif target["id"] == uid:
                problems.append(f"line {line}: the user is their own manager")
                bad = True
            elif target["id"] != user.get("managerId"):
                manager_id = target["id"]
        if bad or not (properties or manager_id):
            continue
        if user.get("onPremisesSyncEnabled"):
            problems.append(f"line {line}: the user is synced from on-premises Active Directory, "
                            "so the change is made there")
            continue
        changes.append({"line": line, "id": uid, "properties": properties, "manager": manager_id})
        plan_rows.extend((line, label(user), name, user.get(name) or "", value)
                         for name, value in properties.items())
        if manager_id:
            old_manager = by_id.get(user.get("managerId") or "")
            plan_rows.append((line, label(user), "manager",
                              label(old_manager) if old_manager else (user.get("managerId") or ""),
                              label(by_id[manager_id])))
    manager_of = {user["id"]: user.get("managerId") for user in users}
    before = {frozenset(cycle) for cycle in find_cycles(manager_of)}
    manager_of.update({change["id"]: change["manager"] for change in changes if change["manager"]})
    lines = {change["id"]: change["line"] for change in changes if change["manager"]}
    for cycle in find_cycles(manager_of):
        if frozenset(cycle) not in before:
            where = sorted(lines[uid] for uid in cycle if uid in lines)
            problems.append(f"line {where[0]}: the new manager closes a reporting cycle of "
                            f"{len(cycle)} people")
    return changes, problems, plan_rows


def digest_of(changes: list[dict]) -> str:
    """Twelve hex characters naming what the plan would send, whatever row it sits on."""
    sent = sorted(({"id": change["id"], "properties": change["properties"],
                    "manager": change["manager"]} for change in changes),
                  key=lambda change: change["id"])
    canonical = json.dumps(sent, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def apply(args: argparse.Namespace) -> int:
    if args.write is not None and not IS_DIGEST.fullmatch(args.write):
        fail(2, "--write takes the digest on the plan's `plan <digest>:` line: twelve hex "
                "characters")
    folder = Path(args.folder).resolve()
    users = load(folder)
    changes, problems, plan_rows = build_plan(folder, users)
    digest = digest_of(changes)
    attribute_count = sum(len(change["properties"]) for change in changes)
    manager_count = sum(1 for change in changes if change["manager"])
    write_csv(folder / "plan.csv", ("line", "userPrincipalName", "change", "from", "to"), plan_rows)
    print(f"plan {digest}: {len(changes)} users, {attribute_count} attribute changes, "
          f"{manager_count} manager changes, {len(problems)} problems")
    print(f"wrote {folder / 'plan.csv'}")
    for problem in problems:
        print(f"problem: {problem}")
    if args.write is None:
        print("nothing sent: this was the plan")
        return 2 if problems else 0
    if problems:
        fail(2, "nothing sent: correct or remove each problem row first")
    if args.write != digest:
        fail(2, f"nothing sent: the plan is now {digest}, not {args.write}, as the sheet or "
                "users.json changed since: show plan.csv and ask again")
    if not changes:
        print("nothing to send")
        return 0
    token = get_token()
    base = graph_base()
    sent = 0
    failure = None
    # Each call is logged as it returns, so a run that dies partway leaves the
    # record of what it had already changed.
    with (folder / "apply-log.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        log = csv.writer(handle)
        log.writerow(("line", "id", "change", "result"))
        for change in changes:
            requests = []
            if change["properties"]:
                requests.append(("PATCH", f"{base}/users/{change['id']}", change["properties"]))
            if change["manager"]:
                requests.append(("PUT", f"{base}/users/{change['id']}/manager/$ref",
                                 {"@odata.id": f"{base}/users/{change['manager']}"}))
            for method, url, body in requests:
                what = "manager" if method == "PUT" else ",".join(body)
                try:
                    call(method, url, token, body)
                except GraphError as exc:
                    log.writerow((change["line"], change["id"], what, str(exc)))
                    failure = f"line {change['line']}: {exc}"
                    break
                log.writerow((change["line"], change["id"], what, "done"))
                handle.flush()
                sent += 1
            if failure:
                break
    owed = sum(1 for change in changes if change["properties"]) + manager_count
    print(f"sent {sent} of {owed} calls")
    print(f"wrote {folder / 'apply-log.csv'}")
    if failure:
        print(f"error: stopped at {failure}", file=sys.stderr)
        print("fetch again before another plan: users.json no longer matches the tenant",
              file=sys.stderr)
        return 1
    print("fetch again before another report or plan: users.json no longer matches the tenant")
    return 0


def tree(args: argparse.Namespace) -> int:
    folder = Path(args.folder).resolve()
    users = load(folder)
    by_id = {user["id"]: user for user in users}
    population = people(users, args.include_guests)
    children: dict[str, list[dict]] = defaultdict(list)
    for user in population:
        if user.get("managerId") in by_id:
            children[user["managerId"]].append(user)
    if args.root:
        roots = [user for user in users
                 if args.root.casefold() in ((user.get("userPrincipalName") or "").casefold(), user["id"])]
        if not roots:
            fail(2, f"--root {args.root} is not among the users read")
    else:
        # A root has reports drawn and is nobody's report here; a cycle has none, and
        # report names it instead.
        reporting = {child["id"] for direct in children.values() for child in direct}
        roots = [by_id[uid] for uid in children if uid not in reporting]
    names: dict[str, str] = {}
    lines = ["flowchart TD"]
    edges: list[str] = []

    def node(user: dict) -> str:
        if user["id"] not in names:
            names[user["id"]] = f"n{len(names)}"
            text = user.get("displayName") or label(user)
            if user.get("jobTitle"):
                text = f"{text}<br/>{user['jobTitle']}"
            text = text.replace('"', "#quot;").replace("`", "'")
            lines.append(f'    {names[user["id"]]}["{text}"]')
        return names[user["id"]]

    queue = [(user, 0) for user in sorted(roots, key=label)]
    walked: set[str] = set()
    while queue:
        user, depth = queue.pop(0)
        if user["id"] in walked:
            continue
        walked.add(user["id"])
        parent = node(user)
        if args.depth is not None and depth >= args.depth:
            continue
        for child in sorted(children.get(user["id"], []), key=label):
            if child["id"] not in walked:
                edges.append(f"    {parent} --> {node(child)}")
                queue.append((child, depth + 1))
    if not edges:
        fail(2, "no manager link to draw: nobody audited reports to a user read")
    path = folder / "tree.mmd"
    path.write_text("\n".join([*lines, *edges]) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {path} ({len(names)} people, {len(edges)} links)")
    if len(names) > WIDE_TREE:
        print(f"note: {len(names)} boxes draw too small to read: pass --root or --depth")
    return 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(
        description="Audit Entra user profiles and reporting lines through Microsoft Graph.")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_parser = commands.add_parser("fetch", help="read every user into <folder>/users.json")
    report_parser = commands.add_parser("report", help="count the gaps and write the fix list")
    report_parser.add_argument("--names", action="store_true", help="print the people behind each finding")
    report_parser.add_argument("--all-rows", action="store_true",
                               help="put every audited person on the fix list, not only those with a gap")
    report_parser.add_argument("--new-list", action="store_true", help="replace an existing fix-list.csv")
    apply_parser = commands.add_parser("apply", help="plan the fix list's changes; --write sends them")
    apply_parser.add_argument(
        "--write", metavar="DIGEST",
        help="send the plan to Microsoft Graph, if its digest is this one: the plan the user approved")
    tree_parser = commands.add_parser("tree", help="write the reporting tree as Mermaid")
    tree_parser.add_argument("--root", help="draw only the tree under this user principal name or id")
    tree_parser.add_argument("--depth", type=int, help="levels to draw below each root")
    for sub in (fetch_parser, report_parser, apply_parser, tree_parser):
        sub.add_argument("folder", help="the folder this run reads and writes")
    for sub in (report_parser, tree_parser):
        sub.add_argument("--include-guests", action="store_true", help="audit guests as well as members")
    args = parser.parse_args()
    if getattr(args, "depth", None) is not None and args.depth < 1:
        fail(2, "--depth must be 1 or more")
    return {"fetch": fetch, "report": report, "apply": apply, "tree": tree}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
