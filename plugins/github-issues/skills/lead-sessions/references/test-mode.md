# A test run: the due retests, landed by the lead

`/github-issues:lead-sessions test` retests each due stale skill by a
headless `test-skill` tester, one per skill, in a worktree this session
makes, reads each result, and lands each stamp from its own queue. It runs
in place of `SKILL.md` steps 2 to 5; step 6 lands what it marks, and step
7 reports, as § "The report" adds. `$S` is the scratchpad; `<name>`,
`<verdict>` and `<skill-dir>` are a stale-skill row's `skill`,
`verdict` and `dir`. `<stamp-script>` is the script the repo's
stale-skill check runs, by the path its root `CLAUDE.md` gives it on
the line ending `--stale`, as `work-issue`'s
[retest.md](../../work-issue/references/retest.md) reads it, and
`<stamp-file>` the repo's `.tested.json`, where that script keeps its
retest stamps.

It replaced the route `report-backlog` offered, a desktop session per
retest wrapping its tester, on the user's call of 2026-11-15;
§ "Why each choice" says why.

## Due skills

**Only where the repo holds the stamp script and the skill the tester
runs**, as this one does; elsewhere say so and stop, launching nothing.
A root `CLAUDE.md` naming no stamp script is that stop too:

```bash
test -f <stamp-script> && test -f .claude/skills/test-skill/SKILL.md; echo "exit=$?"   # exit=1: no test run here
uv run --with pyyaml <stamp-script> --stale --json > "$S/stale.json"
jq -b -r '.rows[] | [.skill, .verdict, .dir] | @tsv' "$S/stale.json"
```

**Due** is each row whose verdict is `retest-activation`,
`retest-routing` or `retest-behaviour`, less these, each named in the
launch table with why:

- **The self-tests**, `lead-sessions`, `test-skill` and `work-issue`,
  whose arms would run the session they sit under: each stays the
  user's `test-skill` on `<name>`, typed by hand.
- **A pair**: a brief file named `<name>.md` or `<name>-skill.md` in
  the queue directory, whose `test-skill` run deletes it: typed as
  `test-skill` on `<name>`.
- **A skill a `test-skill: <name>` row in `ListAgents` holds**: a
  tester is already on it.
- **A skill an unlanded branch edits**: `git diff --name-only
  <default>...<branch> -- <skill-dir>` prints a line for a `worktree-*`
  branch `main` does not hold. A stamp now certifies the body that
  branch replaces, and its landing makes the skill stale again.
- **A worktree at `.claude/worktrees/retest-<name>`**, whatever its
  state, as step 2 skips a worktree at a brief's stem: an earlier run's
  stopped tester, or one in flight.

`untested` and `untested-behaviour` rows are never due: a first test
asks the user about pins, so each is `test-skill` on `<name>`, typed.

## The launch table

**Print it, write it to `$S/launch.md`, and ask once**, as step 2's
table: each due skill in the JSON's order with its verdict and its
slug, `retest-<name>`; each skipped row with why; the cap, four at
once, testers and briefs alike; and each tester's budget,
`--max-budget-usd 20` unless the user names another, which caps the
tester alone, never its hand-run arms or eval runs (`work-issue`'s
`references/retest.md`). A no launches nothing, and this session goes
on as a bare lead.

**The stamp file waits for nothing**: every tester commits to
`<stamp-file>`, which, like an evidence ledger, holds no
launch back under step 2's same-file rule. Each stamp rewrites only its
own entry, so a rebase merges them; a conflict comes back at step 6,
which § "Landing a tester's branch" resolves.

## Launching a tester

**Launch what the cap allows, in the table's order**, each its own
background command, while fewer than four workers are in flight, a
tester counting as one. From the main checkout, one plain command each:

```bash
git worktree add -b worktree-retest-<name> .claude/worktrees/retest-<name> HEAD
mkdir "$S/tester-<name>"   # "File exists": an earlier tester's; take tester-<name>-2, then -3
```

Fill `work-issue`'s
[tester-prompt.md](../../work-issue/references/tester-prompt.md) for
the skill as it says, its `<dir>` the folder just made, its `<group>`
`<skill-dir>`'s second segment, its `<stamp-script>` this file's,
the one group paragraph its group's kind takes, read by that file's
numbered list: a plugin group's, a skills-directory plugin's or a
standing group's, a skill in none taking none, and no smoke paragraph,
since a backlog
row has no `owed`; write it to `$S/<name>.prompt` with Write. Launch it
by `run_in_background`, from the worktree, in a subshell, so this
session's own cwd stays the main checkout:

```bash
(cd .claude/worktrees/retest-<name> && claude -p -n "test-skill: <name>" --permission-mode auto --permission-prompts none --output-format json --max-budget-usd <budget> < "$S/<name>.prompt" > "$S/<name>.json" 2> "$S/<name>.err"); echo "exit=$?"
```

Pass no `--model` or `--effort` unless the user names them: the stdin
slash expands `test-skill`, whose own pin runs the tester.

## Gating a tester

**Each exit is one round**, as step 4's: gate that tester, land the
queue, launch what the cap now allows. Read its result by `work-issue`'s
[retest.md](../../work-issue/references/retest.md) block after "Read
it, with `<tip>` prep's", its git lines replaced, from here, by
`git log --oneline <default>..worktree-retest-<name>`, `git diff
--name-only <default>...worktree-retest-<name>` (three dots: from the
merge base, so nothing landed since the launch is listed) and `git -C
.claude/worktrees/retest-<name> status --porcelain`, beside step 5's
read of this checkout's `git status --porcelain`. **Read against
`main`, never the run's first `HEAD`**: each worktree is cut at its
own launch, after earlier rounds' stamps and hand-offs have landed, so
a fixed base would list their commits and paths as the tester's. Then
act by that file's list of outcomes, with these changes:

- **Passed**: mark the branch by
  [landing-gate.md](landing-gate.md#the-landing-queue)'s mark commands,
  with no description, as a brief file's branch takes none, and it
  joins step 6's queue.
- **Failed**: report its findings and its `NOTES:`, and fix nothing:
  the fix is an edit to the skill, which the user starts apart.
- **Stopped, or anything else that stops it**: report it as step 5's
  stop does, its resume run from the worktree, since the tester's
  session belongs to that folder:

  ```powershell
  cd '<main checkout>/.claude/worktrees/retest-<name>' && claude --resume <session_id>
  ```

  A failed or stopped tester's worktree stays, for the user to resume
  or remove, as a stopped worker's does.
- **A dead tester** and **a denied fixture setup** are resumed as that
  list says, from the worktree in a subshell, as the launch is. The
  fixture script runs only on the user's yes to its question: the user
  is the route `SKILL.md` § 8's "Never work around a denial" names.
- **Each `DECIDE:` line is asked here**, by `AskUserQuestion`, before
  the branch is marked. An answer that needs the skill edited is
  reported for the user to start apart, and the stamp still lands.

## Landing a tester's branch

**Step 6 lands it as any marked branch**, its whole range reviewed, as
a worker's of this session's is, with three changes, since the tester
has exited and its prompt forbids a rebase:

- **A conflict in `<stamp-file>` alone is this session's
  to resolve**, the one fix the coordinator makes, never bounced. In the
  stopped rebase, check the fingerprint, take `main`'s side and
  re-stamp, as `test-skill`'s guide to reading a failure says
  under "Two testers' worktree stamps land apart":

  ```bash
  git -C .claude/worktrees/retest-<name> checkout --ours -- <stamp-file>
  ```

  Then, in the worktree, `uv run --with pyyaml <stamp-script>
  --stamp <name> --phase <phases> --at <commit> --date <date>`, with
  the phases, commit and date the branch's entry for `<name>` records
  (`git show worktree-retest-<name>:<stamp-file>`), then
  `git add` that file, `git commit -C REBASE_HEAD` and `git rebase
  --continue`, the commit first for the reason `audit-mode.md`'s ledger
  bullet gives. A fingerprint that
  moved means `main` changed the skill since the run: abort, unset the
  mark, and report the retest owed again.
- **Any other conflict, a failed hook or a critical finding stops that
  branch** for the user, unmarked, its worktree kept: there is no worker
  to bounce it to.
- **Item 6 tells no one**, and item 7 sweeps the worktree and its
  branch at once, since the tester has exited.

## The report

Step 7's, per skill: landed with its post-rebase SHA, failed with its
findings, stopped, or skipped and why; each tester's `total_cost_usd`,
a resumed one's from its resumed JSON alone, which counts the first
run's too (`audit-mode.md` § "A headless worker"), the arm and eval
costs its `NOTES:` line names, and their sum. Then
**this session's own cost**, by `measure-session-cost`'s script on
this session's id, the `sessionId` of the row `claude agents --json`
lists with this checkout as its `cwd` and this session's name.
`<cost-script>` is the `measure-session-cost.py` that skill bundles,
where it is installed; with that skill not installed, the report says
this session's cost went unmeasured:

```bash
uv run --no-project <cost-script> <sessionId>
```

Then each self-test left owed, as a `test-skill` on `<name>` line, as
the user types it.

## Why each choice

- **No wrapper sessions.** On 2026-11-15 `report-backlog test` started
  13 desktop sessions by `start_session`, one per due skill, each
  wrapping one tester: all 13 passed, and the testers cost about
  $48.05, about $3.70 a skill. Each wrapper ran at the app's default
  model and effort, `test-skill`'s pin reaching only its tester; the
  wrappers' own cost went unmeasured; and the app named their branches
  `claude/<slug>-<hex>`, which the queue's regex never lists, so each
  reached the lead by message alone, and two were handed twice.
- **The lead makes the worktree**: the tester's prompt forbids
  `EnterWorktree`, and a `worktree-*` branch is one step 6's queue
  lists by its mark.
- **Four at once, testers counted**: the user's call of 2026-11-15,
  raising the lead's cap from three, for briefs and testers alike.
- **The stamp file waits for nothing**: three stamp branches off one
  base landed by rebase, adjacent entries included, and only a second
  stamp of one skill conflicted (`reading-a-failure.md`, measured
  2026-11-02); 2026-11-15's 13 landed one at a time with no conflict.
- **What is lost**: a sidebar session per retest, and a `DECIDE:` asked
  live in its own session; this session asks each instead.

## Measured, and not

**Measured up to the launch table**, on 2026-11-16: the due rows, each
skip and the stop where the stamp script is missing. **Measured from
the launch on**, on 2026-11-17 (2.1.326), by the first run: 6 due
skills and 8 testers, since a change to `file-issue` and `group-issues`
landed after their first stamps and each was retested again. Every
tester ran from a worktree `git worktree add` made, exited 0 with
`subtype: success` and no denial, and passed. Each stamp landed by
rebase with no conflict in `<stamp-file>`, with two `work-issue`
hand-offs landed among them. The landing check held twice, each time on
a `test-skill` probe row it could not place (`in doubt, no registry
entry under this name`), and the background wait saw both clear.

**This session's own cost** was $16.85 at list prices, by
`measure-session-cost.py` at the run's end, the session still running:
$8.03 in its main thread over 109 calls, and $8.82 in 19 subagents,
$8.67 of it in 5 `review-code` forks and $0.14 in 14 `command-runner`
runs on Haiku. Its testers cost $32.97, and the hand-run arms and evals
their `NOTES:` lines name $26.68, so the lead was about a fifth of the
run's $76.50.

**Unmeasured**: this session's re-stamp of a conflict, which none of
the 8 stamps raised. `claude agents --json` listing a `sessionId` per
row was observed 2026-11-15, 2.1.325, and found this session's row on
2026-11-17.
