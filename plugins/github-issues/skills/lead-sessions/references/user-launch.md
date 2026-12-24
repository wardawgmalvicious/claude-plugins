# A target the user starts

Read at `SKILL.md` step 2 when an issue in the chain needs the user, to
build its row and the question, then after the answer and the launches
it leads to, to print its line by § "The line", and at step 7 to report
it. `$S` is the scratchpad. Past this file, the
CLI reference, read live: where it contradicts a line here it wins, bar
a dated measured line that names the page it overrules and the call
that measured it, which a page changed since its date sends back to
re-measure.

**An issue whose `needs` is `[user]` alone is the user's to start, not
a skip**: the launch table gives it the line that starts its
`work-issue` session, as a gate-stopped worker gets its resume line,
interactive in a terminal and never a `-p` worker, since the user
answers its question there. A lead given two such issues printed this line
for each, in place of the skip; the user started both, and each
session claimed its card, asked its question and handed its branch to
the lead, which landed both and swept each worktree once its session
closed (observed 2026-12-11, 2.1.346).

## Which targets take the line

- **An issue whose only `needs:*` label is `needs:user`**, its card not
  Deferred, and none of step 2's other skips applying, bar an `ask`
  rule's, below.
- **Any other `needs` stays a skip**, alone or beside `user`: a
  `tenant`, or an app's session such as `power-bi-desktop session`,
  names a login or an app a terminal session may lack.
- **A brief file stays a skip, whatever its `needs`**: `work-issue`,
  which hands its branch to a live lead at its gate, takes issues
  alone, and a brief file's own landing is held by the lead's row in
  the main checkout (`work-issue`'s `references/fast-forward-landing.md`).
- **The other skips stand**: a card In flight, a worktree or a modified
  brief means a session already holds it. A file a `deny` rule gates
  skips it too, but an `ask` rule's does not: that rule skips only a
  headless worker, which cannot answer the prompt
  ([permission-rules.md](permission-rules.md)), and here the user can.

## The line

```powershell
pushd "<main checkout>" && claude --model <work-model> --effort <work-effort> -n "issue: #<n>" "/github-issues:work-issue #<n>"
```

- **`<main checkout>`** is this session's own directory, absolute, as
  `git rev-parse --show-toplevel` prints it there: cmd and PowerShell 7
  each took its forward slashes (observed 2026-12-11). Started outside
  the repository, a session loses its hooks, as
  [landing-gate.md](landing-gate.md#the-stop) says of the resume
  line. `pushd` changes the drive in both shells, where cmd's `cd`
  changes it only with `/d` (its `cd /?`), a switch PowerShell refuses,
  and `&&` keeps a failed `pushd` from starting one, as in PowerShell 7
  (observed 2026-12-11).
- **`--model` and `--effort` are the card's** `work_model` and
  `work_effort` (CLI reference, read 2026-12-11), whatever the launch
  table's answer: `work-issue` compares the card's model with its
  session's before its claim and asks on a mismatch, so another pair
  would only raise that question again. Leave out a flag the card
  leaves blank.
- **`-n "issue: #<n>"`** is the name step 3 gives an issue's worker, so
  `ListAgents` and `claude agents --json` show whether the user has
  started it.
- **The command prints as the user types it**: `/github-issues:` and
  the skill's name where the plugin installs it.
- **Double quotes, no `$` and no `'`**, so the line runs pasted into
  cmd as into PowerShell.

The launch table's row names the issue as the user's, and
`$S/launch.md` takes the lines with the table. **Print the lines only
after the launch answer, a yes or a no, never before the question**:
once the claims and launches it leads to are made, as that turn's last
text, bar a closing status line, each in a `powershell` fence of its
own under its issue's number and what it waits for. Never point to them
as "above", or by `$S/launch.md` alone. The `AskUserQuestion` dialog
can hide every word written before it in the turn, as the tool's own
description warns, and its answer runs straight on to the claims and
launches: a lead that printed two lines under its table, asked,
launched a worker and ended its turn saying the lines were above and in
`$S/launch.md` left the user seeing neither, the second time it had
happened (observed 2026-12-15, 2.1.348).

## What the lead does with it

- **It claims nothing.** `work-issue` claims its own card at its step 4,
  and its step 1 would read a card already In flight and assigned to its
  account as its own resume, looking for a worktree that is not there.
- **Either answer prints the lines, and neither runs them**: the user
  starts each session, when they choose. A no launches no worker.
- **Its session is no worker of this one's**: it takes no place under
  the cap, since this session neither starts nor stops it, and has no
  JSON to gate. It hands its branch over by `work-issue`'s
  `references/lead-hand-off.md`, as any `work-issue` session does, and
  step 6 lands it from the mark: its review by `git range-diff` against
  its `landReviewed` range, `landed` by `SendMessage`, and its worktree
  swept by the background wait once the session closes.
- **What it holds back waits, never skipped**: a brief it blocks, or
  one after it in the chain sharing one of its files, waits as behind a
  marked branch. The landing of its branch, which its `land-ready`
  message wakes, ends a round as a worker's exit does, and step 3 then
  launches what it held back, after the run's report too while this
  session leads. A deferral in its session skips them, as step 5 skips
  what a deferral blocks: a hand-off whose range has no `Closes #<n>`,
  or its card read Deferred.
- **Three routes send no `land-ready`, so nothing wakes this session**:
  a deferral from the main checkout releases the card and marks
  nothing, a session whose `main` needs an approving review the user's
  bypass does not cover (`work-issue`'s `references/past-approval.md`)
  opens its own pull request, and a park marks nothing. So the report,
  beside what the issue holds
  back, tells the user to type this skill on the same targets again in
  this session, or in a new one in the main checkout once this one has
  ended, when that session defers, releases its park or its pull request
  merges: while the pull request is open, or a park keeps its claim, its
  card stays In flight, which a new
  run reads as a skip of the issue and all it blocks
  ([`SKILL.md`](../SKILL.md) step 2).
- **A released park is a worker's to run next**: `work-issue` put the
  user's answers on the issue, took `needs:user` off and, with nothing
  committed, offered to give the claim back, as it does only in the
  session that claimed the card from Open (its `references/park.md`), so
  the card reads Open and unassigned, with no worktree. This run
  launches no worker for it, since its launch table named the issue as
  the user's: a new run on it does, on that run's own yes.
- **Nothing holds back a line**: the issue's row names what it waits
  for, as any brief's does, a blocker in the chain, or a branch in
  flight or a brief before it sharing one of its files, for the user to
  start its session once that lands. Its `work-issue` warns again of a
  shared file at its claim, by its `references/claim.md` § "Checking
  for a shared file", which reads a worker's card In flight.

## Reporting it

Step 7 reports each such issue by what reads at the report: landed, as
any branch; released by a park, its card Open and unassigned with no
`needs:user`, whatever row still names it; started, a `ListAgents` row
named `issue: #<n>`, its card
In flight or a worktree whose description reads `#<n>`; deferred, its
card Deferred; else not yet started, its line printed again. Each brief
it holds back is named as waiting on it, not parked, with the line
above on running this skill again.
