# An audit run: the due drift sources, a session each

`/github-issues:lead-sessions audit [days]` starts one session per due drift
source, each running `audit-source-drift` and `file-audit-findings` for it,
and lands each one's ledger rows from its own queue. Each is a headless
`claude -p` worker in a worktree this session makes, whose questions
this session asks (§ "A headless worker"), from a desktop session as
from a terminal, as `test-mode.md`'s testers are. It runs in place of
`SKILL.md` steps 2
to 5; step 6 lands what each marks, and step 7 reports, as § "The
report" adds. `$S` is the scratchpad; `<days>` is the number after
`audit`, 7 where none is given; `<id>` is a registry id, the stem of
its file in `.claude/skills/audit-source-drift/references/sources/`.

It replaced the offer `report-backlog` made after its picks under
`source` or `audit`, on the user's call of 2026-11-21;
§ "Why each choice" says why.

## Due sources

**Only where the repo holds the registry, the ledger and the
precheck**, as this one does; elsewhere say so, launch nothing, and go
on as a bare lead, landing what step 6's queue holds. `<precheck>` is
the drift precheck the repo's root `CLAUDE.md` gives, the line running
a `precheck` script, as written there less its comment; a root
`CLAUDE.md` giving none is no audit run here either:

```bash
test -d .claude/skills/audit-source-drift/references/sources && test -f docs/audits/ledger.md; echo "exit=$?"   # exit=1: no audit run here
<precheck> --json > "$S/precheck.json"
date +%F   # today, by the local clock: a UTC stamp reads a day's last hours as tomorrow
```

Then read what the precheck does not: `Glob` the registry for the ids,
`Read` `docs/audits/ledger.md` for each id's row, `Grep` the registry
for ``^- `on-demand`: true`` and for ``^- `with`: ``, and take the
waiting issues from the queue view's JSON, as `SKILL.md` § 2 runs it:
each deferred issue whose `reopen_when` names an id's next audit,
matching the longest id first, so that `fabric-iq-ontology` is not
counted as `fabric`. **Take each due source's open issues too**: each
number in its row's **Issues** column that the view
lists Open or In flight, which `audit-source-drift` § 2 audits past
only on the user's answer. **A precheck that exits non-zero or prints no
JSON** leaves the sources unchecked upstream: say so in the launch
table, and read each as `unknown`, due by its age, less one whose row's
**Next floor** is a date after today.

**Due** is each id whose ledger **Run** is `<days>` days before today
or earlier, or that has no row, less these, each named in the launch
table with why:

- **An on-demand source**: it runs only when named, as
  `audit-source-drift` with `--sources <id>`, typed.
- **A source riding its partner**: one whose `with` line names
  another, its partner. The two are one worker, launched under the
  partner's id with both in its prompts, as
  [audit-worker-prompt.md](audit-worker-prompt.md) says, so
  the pair is due where either is, and the rider's line in the table
  names its partner.
- **A source the precheck holds not due**: its `due` false, its `note`
  the why, `not due before <date>` for a Next floor ahead or `unchanged
  since <through>, checked <date>`, `<through>` the first value of
  the row's **Through**: a SHA, a feed item's token or a page's head.
  **An `unchanged` one is due all the
  same while an issue waits on its next audit, or its pair's**: that
  audit owes the issue its re-check. A floor ahead holds either way,
  as an audit before it has nothing past it to read. Place the
  script's `due`, never re-derive it: it already gives a pair one.
- **A source a worker's branch already audits**: `git branch
  --format='%(refname:short)' --list '*audit-*'` prints a name holding
  `audit-<id>`, matched longest id first, as this session names a
  worker's branch `worktree-audit-<id>`, a pair's by its partner's id.
  **List every one, merged or not**: a worker's branch sits at its
  base, which `<default>` holds, until its filing turn commits its
  ledger row, so `--no-merged` leaves out a worker still auditing,
  whose row a second worker would overwrite from the same base. A branch landed and not yet swept skips nothing
  new at any `<days>` above 0: its row's **Run** is today, which the
  age rule skips already.

`<days>` of `0` makes every source due by age, and the rest still
apply. **`unknown` is no skip**: such a source is due by its age.

## The launch table

**Print it, write it to `$S/launch.md`, and ask once**, as `SKILL.md`
step 2's table: each due source, one with no row first, then the oldest
**Run**, with its last run, its age in days, the precheck's verdict,
the issues waiting on it and the source riding it; each skipped source
with why; and `<days>`. **It adds the gate**:
each due source's open issues, and per source with any, whether to
work them first, which leaves that source out of this run, or audit
past them; and each worker's budget, `--max-budget-usd 20` across its
turns unless the user names another. Ask by `AskUserQuestion` where the
session has it, the launch's yes and each gate together, else end the
turn on the questions. A no launches nothing and records nothing, and
this session goes on as a bare lead. **With none due, ask nothing**:
supersede and record, below, print the table and go on as a bare
lead.

## Superseding an earlier run's Checked branch

**On every launch's yes, and with none due, before any worker
launches**, whether or not this run records a source, the lead
supersedes each earlier run's **Checked** branch still unlanded, from
the main checkout, one plain command each:

```bash
git branch --format='%(refname:short)' --list 'worktree-ledger-checked*'   # each an earlier run's, never landed
git config --unset "branch.<B>.landReady"   # per branch listed; exit 5: it had none
```

**Its mark unset, step 6's queue never lands it**: left marked, it
could land ahead of this run's worker for a source it recorded, and
that worker's filing turn, finding the row changed since its base,
would stop after its audit is paid for. Name each branch and the
folder `git worktree list` pairs with it in the report, for the user
to remove.

## Recording the skipped sources

**On the launch's yes, or with none due, the lead records each source
the precheck skipped**: each the launch table lists as skipped for its
`unchanged` alone, due by its age, held not due, and kept due by no
issue waiting on its next audit or its pair's; a pair only where both
its members' notes read `unchanged`. **No source this run launches a
worker for is recorded**: on 2026-12-15 power-bi read `unchanged`
with two issues waiting and launched, and a **Checked** cell beside
its worker's row would have stopped whichever landed second. A floor
ahead, a branch's, an age skip or a source the gate's answer leaves out
records nothing, as no check passed alone. **Where the ledger's column
table names no Checked**, as a ledger older than this step, record
nothing and say so in the report. It is one commit for them all, the
lead's own, with no worker, in a worktree cut as a worker's is, from
the main checkout, one plain command:

```bash
git worktree add -b worktree-ledger-checked<n> .claude/worktrees/ledger-checked<n> HEAD   # <n>: none, else the first of -2, -3 … the superseding list leaves free
```

**`fatal: '<path>' already exists` names a folder with no branch
listed**, left behind: the failed command still made
`worktree-ledger-checked<n>` at `HEAD`, with nothing on it, which
`git branch -D` deletes; name the folder in the report and take the
next free `<n>` (git 2.56.1, 2026-12-15). Read the branch's own name
for `worktree-ledger-checked`, and its folder for
`.claude/worktrees/ledger-checked`, below.

Read the worktree's `docs/audits/ledger.md` by its full path, the main
checkout's own joined to `.claude/worktrees/ledger-checked`, and Edit
each such row's **Checked** cell to today, by `date +%F` above, leaving
**Run** and every other cell as they are; the ledger's column table says
why. Then:

```bash
git -C .claude/worktrees/ledger-checked diff --numstat   # one line, <n> <n> docs/audits/ledger.md, <n> the sources recorded
git -C .claude/worktrees/ledger-checked add docs/audits/ledger.md
git -C .claude/worktrees/ledger-checked commit -m "docs(audit-source-drift): record the sources the precheck skipped on <today>"
```

Mark it by [landing-gate.md](landing-gate.md#the-landing-queue)'s mark
commands, with no description, as a worker's `filed` branch is. Step 6
lands it as § "Landing a headless worker's branch" lands a worker's, a
ledger conflict included, its commands reading `worktree-ledger-checked`
for `worktree-audit-<id>`, `.claude/worktrees/ledger-checked` for
`.claude/worktrees/audit-<id>`, and the rows it recorded for this run's
ids: no worker writes those rows, so either side landing first leaves
the other's alone. With no source skipped that way, cut no worktree.

## A headless worker

**Each due source gets a `claude -p` worker in a worktree this session
makes**, as `test-mode.md` runs a tester, which runs three turns, each
opening with its skill's slash command so that skill's pins run it:
the audit, the table, and the filing on the user's answer.
[audit-worker-prompt.md](audit-worker-prompt.md) holds the three
prompts. A pair is one worker under its partner's id.

**Launch what the cap allows, in the table's order**, once § "Superseding
an earlier run's Checked branch" has run, while fewer than four
workers' processes run: a worker counts while a turn runs, never
while it waits on the user. From the main checkout, one plain command
each:

```bash
git worktree add -b worktree-audit-<id> .claude/worktrees/audit-<id> HEAD
mkdir "$S/audit-<id>"   # "File exists": an earlier worker's; take audit-<id>-2, then -3
```

Fill that file's audit prompt, its `<dir>` the folder just made, by its
full path in long form, and write it to `$S/audit-<id>.prompt` with
Write. Launch it by `run_in_background`, from the worktree, in a
subshell, so this session's own cwd stays the main checkout:

```bash
(cd .claude/worktrees/audit-<id> && claude -p -n "audit: <id>" --permission-mode auto --permission-prompts none --output-format json --max-budget-usd <budget> < "$S/audit-<id>.prompt" > "$S/audit-<id>.json" 2> "$S/audit-<id>.err"); echo "exit=$?"
```

Pass no `--model` or `--effort`: the stdin slash expands
`audit-source-drift`, whose own pins run the turn.

**Each exit is one round**, as `test-mode.md`'s: read the turn's JSON,
by [landing-gate.md](landing-gate.md#reading-the-result)'s report read
and later-answers read, never `.result` alone, act on it, land the
queue, launch what the cap now allows. A later
turn resumes the worker from its worktree, by the `session_id` of its
latest JSON, with `-n` given again, as `work-issue`'s
`references/tester-prompt.md` § "Resuming a dead child" gives it, each
turn's files named for the turn, such as `$S/audit-<id>.file.json`:

```bash
(cd .claude/worktrees/audit-<id> && claude -p --resume <session_id> -n "audit: <id>" --permission-mode auto --permission-prompts none --output-format json --max-budget-usd <left> < "$S/audit-<id>.<turn>" > "$S/audit-<id>.<turn>.json" 2> "$S/audit-<id>.<turn>.err"); echo "exit=$?"
```

`<turn>` is `file` or `answer`, or `prompt` for an audit resumed on an
answer, its file written again with the answer added. `<left>` is the
budget less the latest turn's `total_cost_usd`, which counts every turn
before it: a resumed turn's reads the whole session, as its
`modelUsage` does (observed 2026-11-21, 2.1.330). The resumed run's
`--max-budget-usd` counts only its own spend, the restored totals
left out (cli-reference § `--max-budget-usd`, read 2026-12-02), so
`<left>` counts the spend once. A worker whose `<left>` is not
above 0 is not resumed: it stops. By the turn's `STATUS:` line:

- **`audited`**: the report is in the worker's conversation. With
  `DECIDE: none`, resume it at once with the table prompt; nothing is
  asked of the user. **A `DECIDE:` question beside `audited` is asked
  first**, by `AskUserQuestion`, as a report's question can change the
  audit itself, such as a re-run from an earlier date so a first row
  skips no commit: an answer asking for the audit again, or for another
  window, resumes the worker with the audit prompt and the answer, as a
  stopped audit's does; any other resumes it with the table prompt and
  the answer, as that file says. The same question a second time stops
  the worker.
- **`table written`**: Read the table file its `DECIDE:` line names,
  print it whole, with the lines under it, and ask the user by
  `AskUserQuestion`, one worker's table at a time: file it as shown,
  or their changes in their own words. Resume the worker with the
  filing prompt and the answer, word for word.
- **`filed`**: read the branch from here, `git log --oneline
  main..worktree-audit-<id>`, `git diff --name-only
  main...worktree-audit-<id>` and `git -C .claude/worktrees/audit-<id>
  status --porcelain`: one commit, `docs/audits/ledger.md` alone, and
  a clean worktree. Then mark it by
  [landing-gate.md](landing-gate.md#the-landing-queue)'s mark commands,
  with no description, and it joins step 6's queue. Anything else on
  the branch stops it for the user.
- **A `DECIDE:` line with `stopped`**, an audit's question or a
  `file-issue` question: ask it by `AskUserQuestion`, then resume with
  the prompt of the turn that stopped and the answer, as that file
  says. A second stop on the same question stops the worker.
- **Stopped, dead or anything else**: a JSON reading `is_error` true,
  no `STATUS:` line, a denial or a budget stop. Report it as step 5's
  stop does, its resume run from the worktree, which keeps the
  worker's session:

  ```powershell
  cd '<main checkout>/.claude/worktrees/audit-<id>' && claude --resume <session_id>
  ```

  Its worktree and branch stay, for the user to resume or remove, and
  the branch keeps the next run off the source, as § "Due sources"
  skips it.

**The worker files on the board itself**, through `file-issue`, on the
user's answer this session relays: the one exception to `SKILL.md`
§ 8's "every GitHub write is the coordinator's", since the drafts and
the report live in the worker's conversation alone.

## Landing a headless worker's branch

**Step 6 lands it as any marked branch**, its whole range reviewed,
with `test-mode.md`'s three changes, since the worker has exited:

- **A conflict in `docs/audits/ledger.md` alone is this session's to
  resolve**: another source's row landed first, a line or two away. In
  the stopped rebase, first check that `main` has not changed any of
  this run's ids' rows since the branch's merge base, `git show
  <base>:docs/audits/ledger.md` beside `git show
  main:docs/audits/ledger.md`, `<base>` being what `git merge-base main
  worktree-audit-<id>` prints: a row changed means another run of that
  source landed, so abort, unset the mark and stop the branch for the
  user. Otherwise take `main`'s side, then Edit the file in the
  worktree so each of this run's rows reads as `git show
  worktree-audit-<id>:docs/audits/ledger.md` has it, every other row
  as `main` has it, and commit under the stopped commit's own message
  before continuing:

  ```bash
  git -C .claude/worktrees/audit-<id> checkout --ours -- docs/audits/ledger.md
  git -C .claude/worktrees/audit-<id> diff main -- docs/audits/ledger.md   # after the Edit: this run's rows alone
  git -C .claude/worktrees/audit-<id> add docs/audits/ledger.md
  git -C .claude/worktrees/audit-<id> commit -C REBASE_HEAD
  git -C .claude/worktrees/audit-<id> -c core.editor=true rebase --continue
  ```

  **Never leave that commit to `rebase --continue`**: it opens the
  editor, even `true`, so git strips each message line starting `#` as
  a comment, a wrapped line opening with an issue number among them,
  at exit 0 and in silence (git 2.55.0, 2026-11-30). `commit -C` keeps
  the message and the author date, and runs the commit hooks.

- **Any other conflict, a failed hook or a critical finding stops that
  branch** for the user, unmarked, its worktree kept: there is no worker
  to bounce it to.
- **Item 6 tells no one**, and item 7 sweeps the worktree and its
  branch at once.

## While the workers run

**Nothing polls**: each worker's exit starts its round, and the run
ends once each worker's branch has landed or it has stopped, this
session staying the lead after it, as step 7 says. A worker that stops
stops its source alone.

## The report

Step 7's, per source: landed, with its post-rebase SHAs and its
worker's last `STATUS:`; stopped, with its resume command; skipped, and
why, with the **Checked** commit's post-rebase SHA beside each source
it recorded, or why it stopped, and any earlier run's branch it
superseded. Then **this session's own cost**, as `test-mode.md`
§ "The report" measures it. **A worker's cost** is its latest
turn's `total_cost_usd`, never a sum of its turns', since each resumed
turn's already counts the turns before it (§ "A headless worker"):
give each turn's own as the difference from the turn before it. Name
each model the latest turn's `modelUsage` names, cumulative too: a
model there other than its skills' `model: opus` is a slash run off its
pin or a call `modelUsage` counts as well, a subagent's or an internal
one such as compaction
(`code.claude.com/docs/en/agent-sdk/python#resultmessage`, read 2026-11-21);
the transcript's `message.model` on the turn's own records says which,
and the first turn's JSON to name it says when.

## Why each choice

- **The lead starts the audits, and `report-backlog` names the line**,
  the user's call of 2026-11-21. `report-backlog` runs on
  `haiku` at `medium` and until then was read-only but for that one
  offer. Its due
  rule was its three picks less a source run today: no age, and no look
  upstream. A lead lands the workers' rows as well.
- **A headless worker wherever the lead runs**, the user's call of
  2026-12-05, over a desktop child session per source where the lead
  could start one, as it did from 2026-11-14: one route to keep in
  step, not two, as `test-mode.md`'s testers already run from either
  app. The two forms cost alike: the same nine sources took $51.63 in
  workers under a lead on Fable 5.2 of at most $24.10 (2026-11-30), and
  $59.63 in desktop children under leads on Opus 5.5 of $12.43
  (2026-12-05). Each worker turn opens with its skill's slash, so its
  pins run it, where a child's bare-name call ran on its session's
  model, and one child read `file-issue`'s `SKILL.md` in place of
  calling it. **What it costs the user**: each audit's questions come
  through this session, one table at a time, not in a session per
  audit they can watch, and this session's context carries every
  worker's table: 2026-11-30's lead peaked at 356k and compacted once.
- **The gate in the launch table**: `audit-source-drift` § 2 audits no
  source past an open issue in its row without the user's answer, and
  the worker cannot ask, which first kept audits off `claude -p`
  (2026-11-14). It is the one question an audit asks that this session
  can foresee.
- **Filing in a resumed turn**: `file-audit-findings` § 1 needs the
  report in its own conversation, so the worker that audited files, and
  its § 4 stops before the yes where no one can answer, the table left
  in a file for this session to ask.
- **A slash opening each turn, and no `--model`**: the slash runs each
  turn on its skill's pins, as `test-mode.md`'s launch does, where a
  bare-name call, as a desktop child made, leaves them to its session.
- **This session resolves a ledger conflict alone**, as `test-mode.md`
  does the stamp file's: the worker has exited, and a row a line away
  is no change of its.
- **7 days by default**, a number after `audit` overriding it, the
  user's call of 2026-11-21.
- **The precheck's `due` as given**: it holds a floor ahead and
  an unchanged source not due and gives a pair one `due`, as
  `report-backlog` § 1 places it too.
- **A source a worker's branch already audits waits**: two workers of
  one source write one row from one base, so the first to land makes
  the second's row stale, which the filing prompt's ledger check stops
  on only after the audit is paid for.
- **A skipped source's check goes in Checked, not Run**, the user's
  call of 2026-12-15 that a skipped source be recorded: until then its
  row kept its old **Run**, and the precheck's note lived only in the
  launch table. Moving **Run** to today would reset its age, so a
  source that moved the next day would wait `<days>` more with nothing
  audited. **Checked** sits beside it, read by no due rule, and an
  audit's row puts `—` back. Its branch is named off `audit-`, so
  § "Due sources" never reads it as a worker's.
- **No route for a source owed only a re-check**, left out on
  2026-12-15. power-bi then launched with an empty window, since two
  issues waited on its next audit for a Learn re-check, and its three
  turns cost $2.38, the audit turn about $1.40 of it. A one-turn
  re-check worker saves at most the other two, under $1, on the runs
  where such a source turns up: one of 15 that day. That is less than
  a fourth prompt in [audit-worker-prompt.md](audit-worker-prompt.md),
  kept in step with the audit's re-check rules, would cost to keep
  true.

## Measured, and not

**Measured in two halves**, by the arms of an audit run up to the
launch table and of a headless audit worker up to its table
(observed 2026-11-21, 2.1.330): the due rows, each skip, the headless
launch table with its gate, a repo with no registry going on as a bare
lead, and, launched by hand, a worker's audit and table turns. The mode
and its headless form were written that day from reading. **It then
ran whole on 2026-11-30**, from a terminal lead on Fable 5.2 (CLI
2.1.332): seven workers for nine sources, each launched by the lead,
read by its JSON, its table asked by `AskUserQuestion` and filed on the
board under auto mode with `--permission-prompts none`, and each
branch landed through the lead. One filing turn stopped when the
GitHub CLI went missing mid-run, and a fourth turn filed once it was
back. Each worker cost $2.38 to $11.39 by its latest turn's
`total_cost_usd`, $51.63 in all, and none compacted; the lead cost
$24.10 at list prices, compacting once at 356k. Unmeasured:

- a lead in a desktop session launching audit workers, as
  `test-mode.md`'s testers are launched there;
- an `unchanged` source kept due by an issue waiting on its next audit,
  since the live board held none on `code-review`;
- a question asked beside `audited`, with the turn its answer resumes;
- whether a resumed `claude -p` turn whose stdin opens with a
  typed-only skill's slash runs on its `model` pin: it expands, on its
  `effort` pin, as a first turn's does (observed 2026-11-21, 2.1.330),
  and every 2026-11-30 worker's `modelUsage` named Opus 5.5 alone, but
  under a default model of `opus`, so the pin went unseparated again;
- what a resume costs after the user's answer took over an hour, when
  the conversation's cache is written again;
- the skipped sources' **Checked** commit and its landing beside the
  workers', written from reading on 2026-12-15.
