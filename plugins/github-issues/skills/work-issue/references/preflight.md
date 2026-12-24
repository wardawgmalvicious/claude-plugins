# Preflight, the card and the ready order

The steps `work-issue` and `lead-sessions` take for each board issue,
in one home: the first works an issue by hand, the second's coordinator
claims one per headless worker and lands every branch, its workers' and
those the first hands it. Each skill's `SKILL.md` says when to run a
section; where a section differs for one of them, it says so. `<n>` is
the issue's number, `<slug>` its worktree's name, a brief file's stem
for a file, `<S>` the session's scratchpad, `<scripts>` the folder of
scripts at the plugin's root, and `<default>` the repo's default branch,
which the preflight reads.
**`main` in these parts names that branch**: a repo whose default is
`dev` reads each as `dev`. The main checkout is the repo's first
working tree, and holds `<default>`: the preflight stops on any other
branch there. These files are Read, so
nothing in them is substituted: the scripts the plugin carries, its
copies of `triage-inbox`'s and `land-branch`'s, are spelled from
`<scripts>`, so that `<scripts>/set-card.py` is the path a `SKILL.md`
spells `${CLAUDE_PLUGIN_ROOT}/scripts/set-card.py`, quoted in a command
as `SKILL.md` quotes it, since a profile path may hold a space.

**The procedure is split by phase, each part read at the step that runs
it and never before**: a file read early is re-read by every later call
of the session. Read whole at the start, the procedure was about 20k of
a `work-issue` session's first 87k tokens (2026-11-05). This
part comes first; the rest, in this folder:

| Part | Holds | Read |
| --- | --- | --- |
| [claim.md](claim.md) | the worktree's name, the shared-file check | before a claim or a worker's launch |
| [park.md](park.md) | the user's answers put on the issue, and the release of a park with no commit | once a `needs:user` question is answered, and on such a park |
| [deferral.md](deferral.md) | a deferral's comment and the card's release | on a deferral |
| [prep.md](prep.md) | prep and its gate | once the work is committed |
| [retest.md](retest.md) | the retest of a skill the range edited | on the gate's retest option |
| [lead-hand-off.md](lead-hand-off.md) | finding a live lead, the mark, the message, the replies | at the gate, and to hand a branch over |
| [fast-forward-landing.md](fast-forward-landing.md) | this repo's landing | to land where the repo's rule names it |
| [pull-request-landing.md](pull-request-landing.md) | landing by pull request, and merging it | from the preflight on, where the landing bullet names one |
| [past-approval.md](past-approval.md) | merging past a required approval, by the user's bypass | at the gate or a lead's pass, where an approval is required |

## Preflight, from the main checkout

**Run the section's blocks as one Bash call**, joined in their order
by newlines, never `&&`, since `printenv` exits 1 off the cloud, then
read each output against its stop below. Two outputs gate the rest: a
`true` from `printenv` ends this file, `cloud-session.md` taking over,
and the base check's `grep` is a fast-forward's alone, so a pull
request route ignores it for that section's own check. No other output
changes what a later command of the call runs, and each call re-reads
the whole session. Run as
five or six calls, preflight's stretches cost a `work-issue` session
$0.086 at the ceiling after 2026-11-06, 71 in 93 sessions, against
$0.021 before; this file's checks ran as one call, exit 0
(2026-11-11, 2.1.322). A fallback a stop names, such as reading the
rule, follows the call.

**In a cloud session, `CLAUDE_CODE_REMOTE=true`, follow
[cloud-session.md](cloud-session.md) instead of this file**: neither the
board nor a landing in the main checkout reaches a container.
Run the first line below to know: an arm with the variable set never
looked, and gave the Windows route (2026-11-02, 2.1.316).

```bash
printenv CLAUDE_CODE_REMOTE                                       # true: a cloud session
git rev-parse --path-format=absolute --git-dir --git-common-dir   # two equal paths: the main checkout
```

**Stop on anything else.** A worktree is not the main checkout: every
GitHub write and the landing run from the main checkout, a worktree
session's guard refuses git outside its own tree, and a coordinator's
workers hang their worktrees off the main checkout.

**Then read the default branch, `<default>`**, which every landing
integrates into: each part's commands spell it for the pull request's
base, the rebase, the range lint and each count against
`origin/<default>`, so a repo whose default moves from `main` to `dev`
lands into `dev`, with nothing here changed.

```bash
git ls-remote --symref origin HEAD                                # ref: refs/heads/<default>, then a SHA line
git branch --show-current                                         # must print <default>
```

**Stop where the main checkout holds another branch**, its fix
`git switch <default>` there, the user's: every landing merges into the
branch the main checkout holds, so after a change of default on GitHub,
which moves no local checkout, a main checkout left on `main` would take
`dev`'s unpromoted commits into `main`, or fail on a `dev` it lacks.

**It asks the remote, so it is current**, where `git symbolic-ref
refs/remotes/origin/HEAD` keeps the old name once the default moves: a
fetch creates `origin/HEAD` only where it is missing, and never moves it
(git-config's `remote.<name>.followRemoteHEAD`, default `create`, git
2.55's docs, read 2026-11-17). **No `ref:` line, or an error**: read
`gh repo view --json defaultBranchRef -q .defaultBranchRef.name` after
the call, and stop on that failing too.

**Then print the repo's landing**, since no issue loads it: its
instructions for landing a brief's worktree, the bullet of its rule for
briefs whose bold opening names the route, as `audit-repo`'s scaffold
writes it. In this repo it runs
[§ "This repo's landing"](fast-forward-landing.md#this-repos-landing).

```bash
awk -v re='worktree lands (from the main checkout|by pull request)' -v end='^(- |#|$)' '$0 ~ re {p=1; print; next} p && $0 ~ end {exit} p' .claude/rules/handoff-briefs.md   # the bullet; nothing, or no such file: find it below
```

**Print the bullet rather than Read the rule**: nothing else in it serves an
issue, whose re-measure and `needs:*` question `work-issue`'s own
steps carry, and a brief file's first Read loads the rule whole anyway.
A Read or a `head` of the rule loads three more by their globs,
`agent-instructions-scoping.md`, `coding-markdown.md` and this repo's
`editing-rules.md`, and the four added 11.35k tokens to each later call
of the sessions measured, where an `awk` loaded none (2026-11-05,
2.1.318). **With nothing printed**, Read the rule once if the file
exists, since its bullet may be worded by hand or its bold opening
wrapped across lines, then the repo's other instructions, its
`CLAUDE.md` first. A repo whose instructions say
nothing about it gets no worktree: say what is missing, name the fix,
and stop, since a branch would wait for a landing nobody
has written down. The fix is a landing bullet in the repo's rule for
briefs, which `audit-repo` offers a queue that lacks one, its default
a fast-forward from the main checkout with no push (its
`references/scaffolds.md` § "The handoff queue"), copied from the
template there for its route and never retyped. **A bullet that names
a pull request takes [§ "Landing by pull
request"](pull-request-landing.md#landing-by-pull-request)**, read
now, and every other a fast-forward.

**Then check the base the route needs.** A pull request's is that
section's own check. A fast-forward's:

```bash
grep -n -A1 '"worktree"' .claude/settings.json                     # must read "baseRef": "head"
```

**Stop on any other.** Under the default `worktree.baseRef`, `fresh`, a
worktree branches from the remote's default branch, missing every commit
landed here and not pushed, with nothing said. **A stop on the base
names its fix**, `"worktree": {"baseRef": "head"}` in the repo's
`.claude/settings.json`, a shared file the user writes or approves;
`audit-repo` offers it with its handoff-queue scaffold.

**Then check that the worktrees' folder is ignored**, on either route:
`EnterWorktree`, `claude --worktree` and `lead-sessions`' own `git
worktree add` each put a worktree under `.claude/worktrees/`.

```bash
git check-ignore -q .claude/worktrees/probe/; echo "exit=$?"     # must read exit=0
```

**Stop on any other, before any worktree.** git lists a worktree nested
in the main checkout as untracked, since its folder holds a `.git` file,
unless an ignore rule covers it: `?? .claude/` where `.claude/` holds no
tracked file, else `?? .claude/worktrees/<name>/`. So the first
worktree changes the main checkout's `git status --porcelain`, which
`lead-sessions`' gate holds to this preflight's, stopping a worker
nothing is wrong with, and which `landing-clear.sh` reads as a dirty
tree, holding a landing it would only have announced to a busy
session. A scratch repo's `git worktree add .claude/worktrees/w` read
`?? .claude/`, and `-uall` `?? .claude/worktrees/w/` (git 2.55.0,
2026-12-06); a lead run in a repo with tracked files there met the
second form once per worker (observed 2026-12-06, 2.1.337). **The stop
names its fix**: a `/.claude/worktrees/` line in the repo's
`.gitignore`, a shared file the user writes or approves; `audit-repo`
offers it with its handoff-queue scaffold. **The probe's trailing `/`
matters**: it reads the path as a folder, which a pattern such as
`.claude/worktrees/*/` needs, `check-ignore` exiting 1 against that
pattern without the `/` and 0 with it (git 2.55.0, 2026-12-06). A
global ignore file passes the check too, but serves only its own
machine.

**Then check the range lint's config**, on either route: prep and the
landing each run `pre-commit run --from-ref`, which reads one.

```bash
test -f .pre-commit-config.yaml; echo "exit=$?"                    # must read exit=0
```

**Stop on `exit=1`, before any worktree.** With no config, `pre-commit
run` exits 1, `InvalidConfigError: =====> .pre-commit-config.yaml is not
a file`, which prep would read as a failure to fix (pre-commit 4.7.0,
2026-11-03). **The stop names its fix**: a `.pre-commit-config.yaml` of
`repo: local` hooks running the repo's own checks, its CI's among them,
for the repo to write or approve, as one on a hand-written
`core.hooksPath` hook did (2026-11-03). **`core.hooksPath` is no bar**: it
refuses `pre-commit install`, not `pre-commit run`, and a scratch repo
with it set ran a local hook over the range's files, exit 0
(2026-11-03). A hook under that path cannot stand in where it reads
`git diff --cached`, as `audit-repo`'s `githooks-lint-briefs.sh` does,
since a range has nothing staged. `audit-repo` offers its pre-commit
baseline with the handoff-queue scaffold.

**Then sweep the empty worktree folders earlier sessions left.** A
session that removes its own worktree, as a lone `work-issue` does at
its landing, leaves the folder whenever a child it started there still
holds it, as the language server its first Edit of a `.py` file started
did. That child lives as long as the session's process, which the desktop
app replaces for a later message, so there the same session's later
`rmdir` can pass (observed 2026-12-22, 2.1.354); otherwise only a later
session removes it (2026-11-05).

```bash
[ ! -d .claude/worktrees ] || find .claude/worktrees -mindepth 1 -maxdepth 1 -type d -empty -mmin +10 -delete -print   # each folder removed; exit 1 naming one: still held
```

**It removes only debris**: a registered worktree holds its `.git`
file, so it is never empty, and a held folder is refused, `find: cannot
delete '<path>': Device or resource busy`, exit 1, which is no stop.
**The 10-minute floor spares a worktree being made**: `git worktree
add` creates the folder before it writes `.git`, and another session
may be adding one now. In a scratch repo it removed the old empty folder
alone, keeping a new empty one, a non-empty one, a registered worktree
and a held one (2026-11-05).

## Reading the card and the issue

```bash
uv run --no-project "<scripts>/set-card.py" . <n>
gh issue view <n>              # the title, labels, assignees and body
gh issue view <n> --comments   # the comments alone; nothing when there are none
```

**`--comments` replaces the body, never adds to it**: off a terminal, gh
2.102.0 printed one issue's comment with no body, and 0 bytes for
another with no comment (2026-10-29). So read both. **`update-issue` and
`file-issue` keep their own copies of these reads**, in `update-issue`'s
`SKILL.md` step 2, before stops that differ from these, and
`file-issue`'s step 3, so a change to any is made in all.

`set-card.py` prints `acting as <login>` and the card as JSON, checking
the board and the account once for the run. **Stop on any of these:**

- **Any `set-card.py` error**: no GitHub origin, no linked project
  carrying the contract, no such issue, `Could not resolve to an
  Issue`. Its
  `acting_as` must be the account `git config user.name` names; a `404`
  or `Could not resolve to a Repository` from `gh` is that check
  failing.
- **An open issue whose card's `item` reads `null`**: it is off the
  board. The read prints it at exit 0, and only a write refuses, `#<n>
  is not on board <b>`; `file-issue`'s board verb puts it on. A closed
  one's reads `null` once archived, or if it was never on the board:
  the next bullet's.
- **A card whose `state` reads `CLOSED`**: the read prints it at exit 0,
  and only a write refuses, `error: #<n> is closed` (2026-11-01). **On
  the pull request route, one with its branch still here is a merge to
  sweep**, by [§ "Landing by pull
  request"](pull-request-landing.md#landing-by-pull-request).
- **A mirror**: a body opening by naming a brief file that still
  exists, which `set-card.py` refuses. The file is the source until the
  queue's cutover: work it as a brief file, which its first Read loads
  the rule for, and `lead-sessions` by that file's stem.
- **A card In flight or assigned to someone else**: a session holds it,
  on this machine or another. Print its assignees. In flight and
  assigned to the acting account alone is `work-issue`'s resume, its
  step 1; `lead-sessions` stops on any card in flight.
- **A parent**: `gh issue view <n> --json subIssuesSummary` reads a
  `total` above 0. It is never claimed or worked, so take its open
  sub-issues instead, as [§ "The ready order"](#the-ready-order) lists
  them. With every one closed, the queue view reads `all <total>
  sub-issues closed: close it`: one
  [§ "Closing a parent"](#closing-a-parent) leaves to the user.
  **A body asking for work no sub-issue holds is filed, not worked
  there**: `work-issue`'s pick of sub-issues offers, by
  `AskUserQuestion`, to file that work by `file-issue` as a sub-issue
  of `<n>`, and on a yes works the new one as `<n>`, its card read
  again. Offered as the parent's own work, one such scope was worked on
  the parent, whose finishing commit then said `Closes #<n>` by
  `work-issue`'s step 6 (observed 2026-12-17, 2.1.352).

**Then `work-issue` compares the card's Work model with its session's,
before any write**, on the card it will work, a parent's picked
sub-issue's; `lead-sessions` skips it, passing `--model` and `--effort`
on each worker. **A session cannot switch its own model**: the user
does, by `/model <alias>` or the desktop app's picker, and a switch
writes the whole conversation to a new cache, cheapest now, before the
work grows it (`skill-authoring.md`, pin economics).

- **The session's model** is the latest line naming it, "The exact
  model ID is claude-opus-5-5", in the system prompt or a later `model`
  attachment, read by its family, the word after `claude-`: `haiku`,
  `sonnet`, `opus` or `fable`. A switch mid-session adds that
  attachment, which wins, though a mid-turn switch adds it one request
  late: one session gained "claude-opus-5-5" after "claude-fable-5-2",
  its transcript recording 11 entries on the first and the attachment
  after two on the second (observed 2026-11-21, 2.1.325, desktop app).
  A `claude -p` session carries the line too: four `--model opus` arms
  each read "claude-opus-5-5" off their own system prompt and took the
  family as `opus` (observed 2026-11-21, 2.1.330); an interactive CLI
  session's line is unmeasured.
- **A blank `work_model`**, an older brief's, is no mismatch, nor the
  same family: say which in one line, with the effort below, and go on.
- **A mismatch is asked by `AskUserQuestion`**, before the claim, so a
  stop leaves nothing to undo: go on here, or stop for the user to run
  `/model <alias>` and start this skill on `<n>` again. The pick follows
  the card table's best result first and cost second (`file-issue`'s
  § "2. Draft each item"), the families ranked `haiku`, `sonnet`,
  `opus`, `fable`: a card above the session recommends the stop, and
  one below it going on, naming the larger model's extra cost. **On a
  resume the claim already stands**, and a stop leaves it as a park
  does, so the skill on `<n>` after the switch resumes it.
- **The effort goes beside it**, in the line or the question: the
  card's `work_effort`; the skill's `xhigh` pin, which holds the
  invoking turn alone, raising a lower card and lowering a `max` one,
  which only the user's word sets; and that later turns run at the
  session's saved level for its model, which only the transcript's
  `effort` field shows.

## The ready order

**One order serves both skills**, from the queue view's JSON, which
already groups each issue by its card, labels and links:

```bash
uv run --no-project "<scripts>/handoff-status.py" . --no-inbox --json > "<S>/queue.json"
jq -b -r '.repos[0].briefs // [] | .[] | select(.group == "ready" and .in_flight == null and (.path | startswith("#"))) | [.path, "P" + .priority, .written, .parent // "-", .title] | @tsv' "<S>/queue.json"
```

**`ready` is open, unblocked and needing nothing.** The view puts a
Deferred card in `deferred`, a `needs:*` label in a needs group, and an
open blocker or an open sub-issue in `blocked`, so a parent waits on its
sub-issues. A card In flight stays `ready` with `in_flight` set, which
the filter drops. The JSON lists each group by Priority, then
`written`, then number, so the first line printed is the next issue.
Brief files take the same order from their frontmatter, `priority`,
then `written`, then the filename, which `lead-sessions` keeps within one
level of a chain.

**A parent's open sub-issues** are the entries whose `parent` is
`#<n>`; the view reads open issues alone, so no closed one is listed:

```bash
jq -b -r --arg p '#<n>' '.repos[0].briefs // [] | .[] | select(.parent == $p) | [.path, .group, (.in_flight // "-"), "P" + .priority, .title] | @tsv' "<S>/queue.json"
```

They print in the same order, `ready` first, each with its group, so a
blocked one names what it waits for in the view's table.

## Closing a parent

**No commit closes a parent**: a commit says `Closes #<n>` for its own
issue alone. A parent is never worked, and closes with its last sub-issue
(`provision-board`'s `references/board-contract.md` § "Parents and
sub-issues"), but a commit cannot know it is the last while a sibling
lands beside it, so no commit of one parent's four sub-issues carried the
line, its last three landing within 25 minutes (2026-11-01).

- **Where the repo has `.github/workflows/close-parent.yml`**, as this
  one does, that workflow closes the parent when its last sub-issue
  closes, bar one labelled `standing` or in another repository, which
  it leaves open. The board's Item closed workflow moves the card to
  Done: a close by `GITHUB_TOKEN` still fires it, as one parent's did
  (2026-11-02) and another's (2026-11-04).
- **Elsewhere, and for those two, the close is the user's**: once the
  push or the merge
  closes the last sub-issue, the queue view reads `all <total>
  sub-issues closed: close it`.

**A check holds the rule, since a default writes against it**:
`work-issue`'s step 6 puts `Closes #<n>` on the finishing commit, and
it did so on a parent worked by mistake, this section in context
(observed 2026-12-17, 2.1.352). So run this over the range right after
the finishing commit and at prep, `<range>` being `<default>..HEAD`, or
on the pull request route `origin/<default>..HEAD` after `git fetch
origin`, as local `<default>` lags there:

```bash
n=$(git rev-list --count <range>) && [ "$n" -gt 0 ] && git log --format=%B <range> | grep -ioE '(^|[^[:alnum:]_])(close[sd]?|fix(e[sd])?|resolve[sd]?):? *#[0-9]+' | grep -oE '[0-9]+$' | sort -un | while read -r m; do t=$(gh issue view "$m" --json subIssuesSummary -q .subIssuesSummary.total) || { echo "stop: #$m did not read"; continue; }; [ "$t" = 0 ] || echo "stop: #$m is a parent, $t sub-issues: ask the user"; done; echo "checked: ${n:-no} commits"   # a pass is a checked: line counting 1 or more, and no stop: line
```

**Only a `checked:` line counting 1 or more passes**: a range git
cannot read prints `checked: no commits` after its `fatal:`, an empty
one `checked: 0 commits`, and a missing line means the call never ran
whole (observed 2026-12-17). **A `stop: … is a parent` line holds the
landing until the user's word**: name the parent and each commit whose
message closes it, and ask, as this procedure rewords no commit itself.
**`did not read` is no pass**: read that number by hand. It reads each
keyword GitHub closes by, any casing, colon or not, before `#<m>` in
this repository, and passed a leaf issue, a `Refs` line and `disclosed
#<m>` while it stopped on two parents and an unknown number (observed
2026-12-17, gh 2.106.1). **A keyword naming `<owner>/<repo>#<m>` or a
URL, or with a tab before `#<m>`, goes unchecked**: name any the
range's messages hold in prep's gate question, or in a sender's own
gate before its hand-off where it runs prep without that one, each
coming before any hand-off, push or merge; never only in step 9's
report, which on the pull request route can follow the merge that
closes it.
