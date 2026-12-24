---
name: report-backlog
description: "Gives a rundown of the work pending in this repo, grouped by where each item can be done and naming the command that does it. Reads the handoff queue, board and failing workflows (handoff-status.py), worktrees and the live sessions holding them, unpushed and uncommitted work, and the repo's inbox note count. In the repo it is authored in it also reads the skills needing a test (its stale-skill check), claude/ payload copies its deploy line has not yet copied, and when each audit-source-drift source last ran; a repo without them says so in one line. Joins them: a brief named for a stale skill is one test-skill run, a retest under a brief in flight waits, an issue deferred to a source's next audit joins that source's line. Ends with at most three picks. One optional category, board, test, source or mine, narrows the report. Runs none of the commands it names: retests are a lead-sessions test line, and due audits a lead-sessions audit line. On request, checks whether each deferred brief's reopen-when holds."
when_to_use: "Use when asked what is pending, open, left, queued or next in a repo with a handoff queue or board, for a rundown, status or backlog, what to work on, which briefs are ready, which skills need testing, or what is assigned to them or awaits their review. Not to run a brief (lead-sessions), test a skill (test-skill) or drain the inbox (triage-inbox)."
allowed-tools: Bash(uv run --no-project "${CLAUDE_PLUGIN_ROOT}/scripts/handoff-status.py" *) Bash(git status *) Bash(git log *) Bash(git ls-remote --symref origin HEAD) Bash(git worktree list *) Bash(diff -rq *) Bash(cmp *) Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/placed-elsewhere.sh" *) Bash(git config user.name) Bash(gh api user -q .login) Bash(gh pr list --search "review-requested:@me" --json number,title,url) Read Glob Grep ListAgents
argument-hint: "[board | test | source | audit | mine]"
model: haiku  # one read-only turn, typed at a session's start, where a Haiku cache write costs an Opus cache hit (editing-skills.md); held only once test-skill's cold arm passes on it
effort: medium  # the user's call, 2026-11-03: at low, Haiku's full report dropped two ready briefs in one cold arm and quit early on a budget it invented in the next; below the repo ladder's high, held only once test-skill's cold arm passes at medium
disable-model-invocation: true  # typed only: the user runs it only by typing its name and no skill invokes it (2026-11-02); listed at user scope, its description and when_to_use would join every session's listing
---

# Report the backlog

Say what is pending in this repo, where each item can be done, and what
command does it. The data is the scripts': `handoff-status.py` groups
the briefs and the stale-skill check rates the skills, so never
re-derive a group or a verdict. This skill adds the sources no script
reads, the joins across them, and the next command. It is read-only
from start to finish.

**Three sources exist only in the repo this skill is authored in**:
the stale skills (a stale-skill check), the undeployed payload (`claude/`
and a deploy line), each run by a command its root `CLAUDE.md`
gives, and the drift sources (`.claude/skills/audit-source-drift/` and
`docs/audits/ledger.md`, with a drift precheck its root `CLAUDE.md`
may give).
§ 1 looks for each. In a repo without one,
skip that source and everything that reads it, and say so once, in the
line under the report's heading (§ 6): never print its section empty,
and never fail on it.

**Argument given**: $ARGUMENTS

## 0. Read the argument

One optional argument narrows the report. None is the full report, every
section of § 3.

| Argument | Prints, after Findings |
| --- | --- |
| none | every section of § 3 |
| `board` | each brief and board issue in its group: ready ones, issues off the board and the regroup cues under Do now, Needs you, Needs `<need>`, and Waiting's blocked, in-flight and deferred ones |
| `test` | each item naming a stale skill: a pair under its brief's group, a retest under Waiting by § 2 rule 2, a stale skill alone under Do now |
| `source`, or its alias `audit` | Drift sources, each with the issues waiting on its next audit |
| `mine` | Mine: the board issues assigned to the acting login, in whatever group they sit, and this repo's pull requests requesting its review |

- **Any other argument names the valid ones and stops**, gathering
  nothing: "`<argument>` is no category: give none, `board`, `test`,
  `source` (or `audit`) or `mine`." Never fall back to the full report.
- **`test` or `source` where § 1 finds no source for it** prints the
  findings, then "`<argument>` reads `<source>`, which this repo
  lacks", and stops, with no picks.
- **Findings print whatever valid argument is given**, since they fail
  the next commit.
- **An argument filters the output, never the gathering.** § 2's rules
  cross categories, so § 1 still runs `handoff-status.py`, and
  the stale-skill check and the drift sources where it found them, and § 2
  runs whole bar rule 3, whose worktrees print on a run with no
  argument alone, and the rules it drops with a source: under `test`,
  a retest rule 2 holds still goes under Waiting, never Do now.
- **Worktrees, the undeployed payload, unpushed and uncommitted work,
  failing workflows and the inbox print on a run with no argument
  alone.** With one, skip
  what only they read: § 1's five `git` lines, `ListAgents` and its
  placements, and the undeployed payload. Under `board`, `test` or
  `mine`, skip the drift precheck too, which only Drift sources read.
  Under `test` alone, keep
  `git ls-remote` and `git worktree list --porcelain`, since § 2 rule
  2's worktree hold reads both.

## 1. Gather

First look for the three sources only the repo this skill is authored
in has, from the repo root: `Grep` its root `CLAUDE.md` for the three
commands it gives, each by what it passes: the stale-skill check, a
line ending `--stale` before its comment; the deploy line, one passing
`-SkillGroups`; and the drift precheck, one running a `precheck`
script. Then `Glob`
`.claude/skills/audit-source-drift/references/sources/*.md`. A miss
drops that source: the stale-skill check is not run, or the undeployed
payload or the drift sources are not read. A miss of the precheck
alone drops only the precheck: the drift sources print as they would
without it.

Run each command from the repo root, spelled exactly as here, the path
quoted, since `allowed-tools` matches the command text; the stale
skills' is the `--stale` line the Grep found, spelled as there, less
its comment, with ` --json` after it, which that repo's own settings
allow. The first below
reaches the copy of `triage-inbox`'s script this plugin carries, so it
runs wherever the plugin is installed:

```bash
uv run --no-project "${CLAUDE_PLUGIN_ROOT}/scripts/handoff-status.py" . --json
git status --short
git ls-remote --symref origin HEAD
git log --oneline origin/<default>..<default>
git log -1 --format=%h refs/heads/<default> --
git worktree list --porcelain
```

- **Read `repos[0]` and ignore `inbox.orphans`.** Swept alone, one
  repo makes every other repo's inbox directory an orphan, which says
  nothing about them. An empty `repos` means no brief or note is open. `repos[0].findings` is real: `lint-briefs` fails the
  next commit on it. `repos[0].off_board` lists each open issue with no
  card, apart from `briefs` and from `findings`, and blocks no commit.
- **`repos[0].workflows.failing` is each GitHub workflow whose last
  verdict on the default branch was no pass**, with its `name`,
  `conclusion`, `date` and `url`. It is no finding, and blocks no commit.
  `workflows.note` says what went unread: with one, never say that no
  workflow is failing. A null `workflows` means none was asked about, as
  in a repo off GitHub: say nothing of it.
- The stale-skill check exits 1 when its `orphans` is non-empty: a
  stamp whose skill was renamed or deleted, and a finding too.
- **`<default>` is the default branch**, from the `ref:
  refs/heads/<default>` line `git ls-remote` prints, which asks the
  remote, since a local `origin/HEAD` keeps an old default; fill it into
  the next two lines by hand. `origin/<default>..<default>` is as of the
  last fetch. Say so, and never fetch. Where either exits non-zero, or
  prints no `ref:` line, the heading reads "unpushed: unknown", and the
  report goes on. **The heading's `<sha>` is local `<default>`'s tip**,
  from `git log -1`; the SHA `git ls-remote` prints is the remote's,
  never the heading's, and differing from it says nothing new. Where
  `git log -1` exits non-zero, as with no local branch named
  `<default>`, the heading prints `<default>` with no SHA: `refs/heads/`
  and the `--` keep a root folder of that name from answering, exit 0,
  for the branch (observed 2026-11-17, git 2.55).
- **Print `repos[0].counts`, never a tally of your own.** It holds
  `briefs`, `groups` (one count per group, zero included), `needs` (the
  `needs something else` briefs by their heading), `in_flight`,
  `off_board`, `failing_workflows`, `notes`, `findings` and
  `standalone`, the board issues
  `group-issues` would group. A count read off the rows came
  out 48 and 49 against the script's 50 deferred (2026-11-02).
- **`repos[0].regroup` is the script's cues to regroup**, empty when
  none holds: it prints an entry only past its own floor, so print
  every entry and judge none. `kind` `standalone` carries `count`, and
  `kind` `parent` carries `path`, `open`, `triggers` and `places`.

Then call `ListAgents`, and for **every** row not this session, however
clean the tree looks, run `land-branch`'s script from the copy this
plugin carries,
`bash "${CLAUDE_PLUGIN_ROOT}/scripts/placed-elsewhere.sh" <name>`,
with the name whole: everything the row prints before its `[id]`,
timestamp included, as `test-skill: prune-installs 2026-11-02 T19:01:53`
and never `test-skill: prune-installs`. A bare name answers "in doubt,
no registry entry under this name; one is named …": rerun once with the
name it gives, and never report the row as unplaced. A row it keeps in
this tree is a peer, whose edits may be among the uncommitted changes.

**Undeployed payload.** `Read` `~/.config/claude-accounts.json`. For
**each** account's `configDir`, written with forward slashes, run all
seven lines below, each as its own command (a loop loses
`allowed-tools`' grant). Two accounts is fourteen commands.
Say "the payload copies match" for an account only after its seven have
run, and name the accounts you diffed:

```bash
diff -rq claude/agents <configDir>/agents
diff -rq claude/hooks <configDir>/hooks
diff -rq claude/rules <configDir>/rules
diff -rq claude/mcp <configDir>/mcp
diff -rq claude/plugin-register <configDir>/plugin-register
diff -rq <land-branch-scripts> <configDir>/land-branch-scripts
cmp claude/CLAUDE.md <configDir>/CLAUDE.md
```

`<land-branch-scripts>` is the source folder the root `CLAUDE.md`'s
table gives for `land-branch-scripts`, by its repo path. With no map,
`~/.claude` is the one target, as it is for the deploy line. Exit 1
with output is drift. `Files … differ` and
`Only in claude/…` are what the next deploy copies. `Only in
<configDir>/…` is a file that exists only in the target, which a deploy
removes only with `-Force`. Leave `settings.json` out: the deploy merges
it by key and reports its own drift. In a worktree, compare the main
checkout's `claude/`, the first `worktree` line of the porcelain,
because only the main checkout deploys.

**Drift sources.** `Glob` `.claude/skills/audit-source-drift/references/sources/*.md`
for the ids, since the directory is the set, and `Read`
`docs/audits/ledger.md`, one row per source. A source's last run is its
row's **Run** date, and `never` when it has no row. `Grep` the sources
directory for ``^- `on-demand`: true``, output mode
`files_with_matches`: those sources run only when named, so their age
is no reason to run them. Then `Grep` it for ``^- `with`: ``, output
mode `content`: each such source is audited beside the source its line
names, its partner, and never picked alone.

**Then check them upstream**, where the Grep found the precheck
line: run it as there, less its comment, with ` --json` after it.
Each of its `sources` gives
an id's `verdict`, `unchanged`, `moved` or `unknown`, its `due`, and
where `due` is false a `note`, the words § 3.6 prints. Place them and
never re-derive them: the script already holds a source not due while
its Next floor lies ahead, and gives a pair one `due`. Where it exits
non-zero or prints no JSON, say "upstream unchecked" once under Drift
sources and print every line as before. A source's `unknown` is no
failure: its line follows its `due` as any other's does, keeping its
command where `due` is true.

**Mine**, for `mine` alone. Run the first two, each on its own Bash
call, never chained with `;` or `&&`, since a chain matches no
`allowed-tools` rule:

```bash
git config user.name
gh api user -q .login
gh pr list --search "review-requested:@me" --json number,title,url
```

**The two must print the same login**, since `gh` can act as another
account and return another person's work (`~/.claude/CLAUDE.md`
§ "Git identity is folder-scoped"). On a mismatch, run no `gh pr list`:
print the findings and both names, and stop, since switching the
account is the user's. On a match, run the third, which reads this
repo's pull requests alone. The assigned issues are the
`repos[0].briefs` entries whose `assignees` holds that login. A brief
file and an issue in `off_board` carry no assignees, so neither is
checked; and with `repos[0].board.note` set, the board went unread, so
say that rather than "none assigned".

## 2. Join

Apply each rule, then place every item once. Rules 1 and 5, rule 2's
retest holds and rule 4 read a source only the repo this skill is
authored in has: with that source dropped, skip them.

1. **A brief and a stale skill pair.** A queue brief whose stem is a
   stale skill's name, or that name plus `-skill`, means `test-skill`
   has not run on it (`.claude/rules/handoff-briefs.md`). Show one item,
   under the brief's group, since its `needs` decide where it can be
   done. Its command is `test-skill` on `<name>`, which deletes the
   brief at its last step.
2. **A retest waits on its pair's brief in flight.** If rule 1's brief
   for the skill reads `in_flight` `held` or `parked`, the skill is
   still being worked on: put it under Waiting, never Do now. `merged`
   means the branch has landed, so the test runs next, on `main`. A
   board issue, whose `path` is `#<n>`, pairs with no skill: its
   `board` or `board: <logins>` there says its card is In flight,
   claimed by those assignees, and holds no retest.

   **An In flight issue whose title names a stale skill holds nothing
   on its own.** With no pair's brief held or parked above and no
   worktree whose branch edits the skill, that retest stays under Do
   now, its `test-skill` line adding "title names #<n>". Only that
   brief or the branch test below puts it under Waiting: a probe clone
   with no worktree put one there on an In flight issue's title alone
   (2026-11-14).

   **A retest also waits on an unlanded worktree that edits the skill.**
   An issue's title is weak evidence, so read the branch instead: for
   each worktree rule 3 lists, with its branch from the porcelain, run
   `git log --name-only --format= <default>..<branch>` once. A path under a
   stale skill's `dir` (from the stale-skill check's rows) puts that skill's
   retest under Waiting, "edited on `<branch>`, unlanded", naming the
   In flight issue the worktree may be, by rule 3's title match, which
   applies under `test` too. This
   sees commits only: an uncommitted edit shows nowhere, so the retest
   stays under Do now with no claim made either way.
3. **A worktree no brief claims.** For each worktree in the porcelain
   other than the first, if no brief's stem matches its name:
   - Locked `claude session <name> (pid <n>)`: held by `<name>` while a
     `ListAgents` row carries that name. Otherwise the lock may be
     stale, and the command is `prune-branches`.
   - Unlocked, with no session: parked, with `prune-branches`.

   A worktree takes its issue's subject, never its number, so nothing
   joins it to a board issue: where an issue is In flight, say the
   worktree may be that issue's, by its title.
4. **An issue waits on a source's next audit.** A deferred board issue
   whose `reopen_when` names a source id's next audit joins that
   source's last-run line, matching the longest id first, so that
   `fabric-iq-ontology` is not counted as `fabric`.
5. **Stale skills that share a newest commit** collapse to one line of
   that commit when two or more share it, **whatever their verdicts**:
   group every stale row by `last_commit.commit`, and each group of two
   or more becomes "`<n>` stale since `<sha>` `<subject>`", with their
   names after it, each with its verdict (`retest-routing`,
   `retest-behaviour`, `untested`). Under `test` as under no argument,
   say "no two share a newest commit" only after grouping every row.
6. **An issue off the board joins nothing.** It has no card, so no
   priority, needs or status to read, and no rule above applies to it.

## 3. Group

Sections in this order, each one left out when empty, when § 0's
argument hides it, or when § 1 dropped its source:

1. **Findings**: `repos[0].findings` and the orphan stamps. Fix these
   first, since they block commits.
2. **Do now**: items no decision and no other surface holds up.
   - A failing workflow, ahead of the rest: its `name`, `conclusion` and
     `date`, and `gh run view <id> -R <owner>/<repo>`, each read from its
     `url`, `https://github.com/<owner>/<repo>/actions/runs/<id>`, since
     in a fork's checkout `gh` may ask the parent. The same command with
     `--log-failed` comes second, never first: a `startup_failure` run,
     or one whose logs have expired, has no log to print. A
     `workflows.note` prints here too, on a line of
     its own opening "workflows:", with no command.
   - A ready brief: `lead-sessions` on `<stem>`, or on `#<n>` for a
     board issue, which the user types, since it only runs typed.
   - A pair, or a stale skill on its own: `test-skill` on `<name>`,
     unless rule 2 holds it.
   - An issue in `off_board`, never under Findings: its `path` and
     `title`, "not on the board", `file-issue` with `put <path> on the
     board`.
   - Undeployed copies: `pwsh -NoProfile -Command '<line>'`, `<line>`
     being the deploy line § 1's Grep found in the root `CLAUDE.md`
     without `-Force`, less its comment, its groups as written there,
     never guessed. A stale list prunes a group. Add `-Force` only when
     `CLAUDE.md` differs.
   - Unpushed commits: the count. Pushing is the user's call.
   - Uncommitted changes: `commit-changes`, flagged as possibly a
     peer's when step 1 found one in this tree. With the tree clean, a
     peer prints on its own line under the heading instead (§ 6), since
     a landing from this tree may wait on it.
   - A regroup cue, last, one line per `repos[0].regroup` entry: a
     `standalone` one `<count> standalone issues`, `group-issues` with
     no argument; a `parent` one `<path>: <open> open sub-issues across
     <triggers> triggers`, adding `, <places> places` where `places` is
     not 0, `group-issues` on the path's number. The user types it,
     since it only runs typed.
3. **Needs you**: briefs whose group is `needs you`, each with its
   path. A decision is the user's, so name it and leave it
   there.
4. **Needs `<need>`**: one heading per distinct `needs` list among the
   `needs something else` briefs, as the script's tables split them, with
   its count from `counts.needs`.
5. **Waiting**: blocked briefs, with what blocks each; work in flight,
   with who holds it; and the deferred briefs, one line each with its `reopen_when` cut to about
   60 characters. Head each with its count from `counts.groups`
   (`blocked`, `deferred`) or `counts.in_flight`, never one you counted.
   **What blocks a brief is either of two things the script reads**,
   in its table's words: `blocked by <blocked_by>`, and on a parent
   `<k> of <n> sub-issues open`, `<k>` being `sub_issues.total` less
   `sub_issues.completed`; both print where both hold. A parent held
   only by its sub-issues has `blocked_by` `[]`, so it is never "no
   blocker recorded".
6. **Drift sources**: one line per id with its last run, its age in
   days and the issues that wait on it, ending
   `audit-source-drift` with `--sources <id>`; an on-demand source says `on demand`
   in place of its age, and a source with a partner says `with
   <partner>` in place of its command, which its partner's line ends
   with instead, as `--sources <partner>,<id>`. **A source the
   precheck reads `due` false ends with its `note` in place of its
   command**, `unchanged since <sha>, checked <date>` or `not due
   before <date>`, unless rule 4 joins an issue to it or to a source
   paired with it: the audit owes that issue its re-check, so the line
   keeps its command. A source with a partner keeps `with <partner>`
   either way.
7. **Inbox**: the number of `repos[0].notes`, their names and ages, and
   `triage-inbox` for the user to run. Open none of them.
8. **Mine**, under `mine` alone, as the login § 1 checked: each
   assigned issue with its group and the command that group gives it,
   one In flight `work-issue` on `<n>`, which resumes it when that login is
   its only assignee, and one with another assignee naming them; then
   each pull
   request requesting a review, its number, title and URL,
   `/code-review <n>`. With neither, Mine is one line, "nothing
   assigned to `<login>`, no review requested". With the board unread
   (`repos[0].board.note` set), its note stands in for the assigned
   issues, whether or not a review is requested.

## 4. Pick three

Close with at most three items to start with, taken in this order:

1. findings, then a failing workflow
2. Do now items by priority, P1 first, with a retest ranked as P2, an
   untested skill ahead of a retest, and an issue off the board, which
   has no priority, last
3. within a priority, a pair ahead of a single item, and a blocker of
   another brief ahead of a brief that blocks nothing
4. then the oldest `written`
5. then the order `repos[0].briefs` lists them in, whose last key is
   the issue number, or a brief file's filename; an item outside it
   keeps the order of its own list: `repos[0].workflows.failing`,
   `repos[0].off_board`, the stale rows, `gh pr list`

**A regroup cue is never picked**: it tidies the board, and moves no
work forward.

**With an argument, pick only from what its report printed**, in the
same order. `source` ranks its sources by the issues waiting on each,
most first, then by the oldest run, and leaves out an on-demand one,
one whose line reads `with <partner>`, whose waiting issues count as
that partner's, the partner itself not left out for it, and one whose
line ends in the precheck's `note`;
`mine` ranks a pull request as an issue off the board, last. **With
nothing left to pick**, as under an empty Mine with no findings, leave
**Start with** out.

Give one line of reason for each pick, saying it was a tie where step 5
decided it. **Under each pick whose command is a skill's, print the line
that starts it in a new terminal session**, as § 6 spells it: a
`powershell` fence of its own, **at the left margin on the line right
after the reason, no blank line between them even below a pick with no
fence, and a blank line after it**. **`<path>` is the repo root this
report ran from**, absolute, with forward slashes: on Windows `C:/…`,
never Git Bash's `/c/…`. `<command>` is the pick's own. A failing
workflow's pick takes no fence, nor does a collapsed group's, whose line
names several skills. **Every line takes `--model opus --effort xhigh`**,
whatever a card's `work_model` says (the user's call, 2026-12-23). Double
quotes, no `$`, no `'`: it pastes into cmd or PowerShell 7. Start nothing.

**Then name the retest run, under `test` or no argument**, where a
stale skill under Do now reads `retest-activation`, `retest-routing`
or `retest-behaviour`, other than a pair and the self-tests
`lead-sessions`, `test-skill` and `work-issue`, which its launch table
skips: one line after **Start with**, `/github-issues:lead-sessions
test` for the user to type, which retests each due one by a headless
tester and lands its stamp, its launch table naming which are due and
asking its own yes. Start nothing, and ask nothing: the report's
`<test-skill> <name>` lines stand beside it.

**Then name the audit run, under `source`, `audit` or no argument**,
where a drift source's line other than an on-demand one's ends in its
command: one line after **Start with**, `/github-issues:lead-sessions audit`
for the user to type, which starts a session per drift source due by
its age and the precheck, its launch table naming which are due and
asking its own yes. Start nothing, and ask nothing: the report's
`<audit-source-drift> --sources <id>` lines stand beside it.

## 5. Reopen check, only when asked

Run this only when the user asks whether deferred work can reopen. For
each deferred brief, read its full `reopen_when` from the JSON and test
what a tool already allowed here can test:

- that a file or folder exists, with `Glob`, under the folder that
  holds the repos, for another repo
- that a string is present, with `Grep`
- that a commit exists, with `git log`

Report "may now hold" with the evidence, or "can't check from here"
for anything that depends on a tenant's state or the user's plans.
Change no status. Reopening a brief is the user's decision: a board
issue's by `update-issue` with `<n> reopen`, a brief file's by a frontmatter
edit in a commit. Name the one that applies beside each "may now hold".

## 6. Output

Markdown, in the order of § 3, each item on one line ending in its
command in a code span. **A skill's command prints as the user types
it**: `/` and the skill's name, or `/<plugin>:` and its name where a
plugin installs it, then the arguments § 3 gives it. With an argument, the heading names it in place
of the `<default>` part, which needs the skipped `git` lines. The line under
the heading names each source § 1 dropped, and is left out when none
was. The next names each peer § 1 placed in this tree, on a run with no
argument and a clean tree alone (§ 3.2):

````markdown
**Backlog: <repo>, <date>** (<default> <sha>, <n> unpushed as of the last fetch)
Not in this repo: stale skills, undeployed payload, drift sources.
Peers in this tree: <name>, ….

**Do now**
- Workflow <name>, <conclusion> on <date>: `gh run view <id> -R <owner>/<repo>`, then `gh run view <id> -R <owner>/<repo> --log-failed`
- P1 `<stem>.md` and skill `<stem>`, untested: `<test-skill> <stem>`
- <n> stale since <sha> <subject> (<name> <verdict>, …): `<test-skill> <name>` each
- <count> standalone issues: `/github-issues:group-issues`
- #<n>: <open> open sub-issues across <triggers> triggers: `/github-issues:group-issues <n>`

**Drift sources**
- <id>: <date>, <n> days ago, <k> issues waiting: `<audit-source-drift> --sources <id>`
- <id>: <date>, <n> days ago: unchanged since <sha>, checked <date>

**Start with**
1. <a pick whose command is no skill's>, because …

2. …, because …
```powershell
pushd "<path>" && claude --model opus --effort xhigh "<command>"
```

3. …

Retest the due stale skills: `/github-issues:lead-sessions test`

Audit the due drift sources: `/github-issues:lead-sessions audit`

<b> briefs, <s> stale skills, <n> inbox notes.
````

`<test-skill>` and `<audit-source-drift>` are those skills' commands,
as the user types them: `/` and the skill's name alone, never a
`/<plugin>:` prefix, since each is a skill of the repo's own
`.claude/skills/`, which no plugin installs. `<b>` is `counts.briefs`,
`<n>` is `counts.notes`, and `<s>` is the sum of the stale-skill check's
`counts` values, its clause left out where the stale skills were
dropped.

**With an argument, the closing line keeps its own clause alone**:
`board` closes on `<b> briefs.` and `test` on `<s> stale skills.`, while
`source` and `mine` print none, since no script counts their lines. The
inbox clause needs the inbox, which prints on a run with no argument
alone (§ 0).

## 7. Constraints

- **Read-only.** No Write, no Edit, no commit, push or fetch, no
  deploy, no message to a peer, no session started. It names commands
  and runs none of them.
- **The JSON, never the tables.** A column scraped from a table breaks
  silently when the layout changes.
- **Open no inbox note.** Draining them is `triage-inbox`'s, and the
  notes of the repo this skill is authored in wait for the user's word
  (its root `CLAUDE.md`), so a name and an age are all it reports.
- **Never decide for the user.** A `needs you` item is a question to put
  to them, and a reopen condition that holds is a fact to report.
