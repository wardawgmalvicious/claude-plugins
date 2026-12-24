# Preparing to land

Part of the per-issue procedure, read once every commit is in:
`work-issue`'s step 8, and any other sender before a hand-off to a
lead. Its placeholders are [preflight.md](preflight.md)'s.

**Every session preps its branch in its worktree before handing it to a
lead**, and `work-issue` before any landing, so a lead takes a tip
already checked and reviewed, and a self-landing starts from one. A
`lead-sessions` worker does not: its coordinator marks it and reviews
the whole range at landing. **Another sender runs prep's commands and
its fix, not its gate**: `triage-inbox`, `capture-learning`,
`author-skill` and `test-skill` hand over behind a gate of their own,
whose yes covers a critical finding's fix, bar one [§ "When the review
loop stops"](#when-the-review-loop-stops) asks about, and the
deliverables check and the retest are `work-issue`'s. A plain
session handed a branch over unreviewed on 2026-11-03, and the lead's
review bounced it for findings its own would have caught. Every commit
is in, by `commit-changes`, and **the block below runs as one Bash
call**, `<default>...HEAD` standing for `<base>..<tip>`, the same range, and
`; echo "exit=$?"` after `pre-commit`: a dirty tree or a failure makes
the rest stale, so fix, commit and run it again. In the worktree its
guard ran it chained, exit 0 (2026-11-11, 2.1.322), where five calls
each re-read the session:

```bash
git status --porcelain          # must print nothing
pre-commit run --from-ref <default> --to-ref HEAD   # a fixer's edit or a failure: fix, commit, run again
git merge-base <default> HEAD   # <base>
git rev-parse HEAD              # <tip>
git diff --stat <base>..<tip>   # a language review-code's description names, Markdown among them: invoke it on this range, with the intent, less any files the repo's landing bullet gives another reviewer (below)
```

**Then run [preflight.md](preflight.md)'s § "Closing a parent" check
on the range it names**, before the review: it passes on a `checked:`
line counting 1 or more and no `stop:` line. A `did not read` line is
read by hand, and a `stop: … is a parent` line holds prep until the
user's word, each as that section says; a commit reworded on that word
runs prep again on the new tip. A keyword form that section lists as
unchecked, found in the range's messages, goes to the gate below, or
to another sender's own gate before its hand-off.

**The target carries the intent**: `git diff <base>..<tip> intent:
#<n>`, the issue being worked, or `intent: <path>` for a brief file, so
the review weighs a choice the issue made on purpose instead of
flagging it for the fixes to filter (2026-11-11). A sender with neither
passes the range alone, and `choosing-fixes.md` § 2 still screens what
it flags.

**Where `review-code` is not installed**, as in a repo that takes the
`git` plugin from a catalog without it, invoke the bundled
`/code-review` on the same range and its paths instead (Claude Code's
skills docs, read 2026-11-16), its arguments opening
`high --max-findings default --include-nits --include-pre-existing`, as
`commit-changes` does and says why, with what the report names on an
older CLI, and once more without the two include flags where it read
nothing. In
a terminal session it runs in the background, so end the turn and go on
only once its findings arrive; under `-p` it returns them inline
(code-review-local docs, § "Run in the foreground", read 2026-11-17).
Where the call returns them in the turn, as the desktop app's
model-invoked run did (observed 2026-11-21, 2.1.328), go on with them.
**It marks each finding Important, Pre-existing or Nit**
(code-review-local § "How findings are reported", read 2026-12-15),
and there is no `choosing-fixes.md`
to sort further: **an Important finding is a critical one**, fixed
here, and a Pre-existing or Nit one is left for the report and the
gate. **A finding carrying none of the three is a critical one**, as
Claude Code's 2.1.328 changelog marks them "on most models" only; the
desktop app's
review gave each a severity (observed 2026-11-21, 2.1.328). With
neither, the gate says no
review ran, and the range is unreviewed, never clean; at prep, the gate
says the same of commits whose second run read nothing too. **This is the
fallback every review in this procedure takes**, at the landing and a
lead's alike.

**Where the repo's landing bullet names another reviewer for some
files**, such as one for skills a catalog ships, that reviewer reads
the range's changes to those files, by the procedure the bullet names,
and `review-code` reads the rest: the same target, each of those paths
excluded, `git diff <base>..<tip> -- . ':!<path>'`, and no call where
nothing is left. The bullet is the one the preflight printed, or the
landing its fallback found; **a
sender that ran no preflight prints it first**, by
[preflight.md](preflight.md)'s landing `awk` line, and where that
prints nothing reads the repo's rule for briefs, if it exists, then
the repo's other instructions, its `CLAUDE.md` first, for the landing,
as the preflight's fallback does, bar its stop: finding none means no
other reviewer.
**Where that
reviewer cannot start**, as an agent a session never loaded answers
`not found`, `review-code` reads its files too, as before, and the
report and the gate say so. **Its findings are weighed as the
fallback's**: an Important one is critical, and the rest go to the
report and the gate, bar one it marks outside a skill's written scope,
an open item for `work-issue`'s report to file. A lead, with no gate,
and another sender put the rest in their own reports, naming each
out-of-scope one for the user to file. It too reads every review's
share of those files in this procedure: a fix's new commits, a lead's
landing, and where the rebased range holds a patch touching one that
changed or is new since the review, that file over the rebased range,
since it takes a range, not a patch.

**Lint the branch, never the whole tree, here and at landing.**
`--from-ref` checks the files `<default>...HEAD` changed, and a check over a
whole set still runs when one of its files did. Sessions in parallel each
running `--all-files` overlapped, four at once, and drove 5 CPU cores of
PSScriptAnalyzer (measured 2026-10-31). CI still runs the whole tree on
push and pull request.

**A critical finding is fixed here**, unless [§ "When the review loop
stops"](#when-the-review-loop-stops) asks the user first: commit the
fix, run prep again, reviewing only the new commits, and take the new
`<tip>`. **Then
`work-issue` fixes the lower findings, with no question**, where a
warning or a suggestion stands, by `review-code`'s
`references/choosing-fixes.md`: the set its § 2 recommends, each fix
committed here, its § 4 scope check and fix review run, the rest left
for the report. The fixes' new `<tip>` ends the reviewed range, so a
lead's `git range-diff` passes over them. Another sender puts its lower
findings in its report. `<base>..<tip>` is the reviewed range.
**The range is always the whole branch**, `<base>` the merge base,
since each pass reviews what no earlier one read: a fix's new commits,
or each patch a rebase changed, by `git range-diff` as the landing
reads one. All but the last commit is no range a lead reads: review the
rest first. **On the pull request route**, `git fetch origin` first,
and `origin/<default>` stands for `<default>`, which lags the server's
merges.

**Every deliverable the issue lists is committed before the gate**:
read the body's list again, a test record or a README line as much as
the edit, and commit what is missing, prepped as a fix is. A record of
a retest comes after the retest, before the gate is asked again. One issue
listed a retest record and wrote it after the hand-off, which cost a
second landing round (2026-11-03).

**What the gate says was checked, this session saw.** A subagent's
report that it made a change or that a check passed is its claim: read
the diff and run the check here before the gate names either. **A
regression test counts once it has failed**: undo the fix in the
worktree, run the test and see it fail, then restore the fix and see it
pass; a test that passes either way tests nothing. Both from
`obra/superpowers`' `verification-before-completion` (the user's call,
2026-12-21).

**Prep ends at the user's gate**, one `AskUserQuestion`, its question
naming how many lower findings were fixed and how many left, where the
review found any, each listed above it, a fix by its SHA, and each
keyword form the § "Closing a parent" check left unchecked, with its
commit: its yes is the user's word on the fixes, and one `git revert`
takes back a fix the user rejects.

- **With a retest owed**, as [§ "Retesting an edited
  skill"](retest.md#retesting-an-edited-skill) finds one, its first
  option, recommended: retest first, naming each skill, whether it owes
  a full retest or a smoke test, the batch size and the whole run's
  cost, as that section gives them, not one child's, and the budget,
  which caps each child alone, not its hand-run arms; each eval
  invocation has `test-skill`'s own `--max-cost-usd`. The
  route's own options follow, so a no hands the branch on untested.
- **On the pull request route**: open it, naming the reviewer to request
  with none an option, or park. **Where `main` requires no approving
  review**, read live by [§ "Merging where no approval is
  required"](pull-request-landing.md#merging-where-no-approval-is-required),
  **open and merge** is the route's first option, recommended where no
  retest is, and takes the named reviewer's place, since no merge waits on
  one: open alone stays, requesting none, and a reviewer comes by the
  gate's Other. It discloses what `land-branch`'s step 6 would, the
  merge and its method, a wait of up to 25 minutes for Claude Code
  Review where the repo runs it, the branch's deletion on `origin` and
  here, and the worktree's removal, and the question asks whether
  anything outside git is bound to the branch. Its yes is the user's
  word for the merge.
  **With a lead live there too**, hand off to it, by name, takes open
  and merge's place, since this session's merge would leave it in the
  main checkout, holding the lead's landings: the lead pushes, opens and
  merges, asking the user before the merge
  ([§ "A lead's landing"](pull-request-landing.md#a-leads-landing)).
  **Where an approval is required**, read
  [past-approval.md](past-approval.md) before the gate. Where the acting
  account's bypass covers it, the hand-off is offered as above, and with
  no lead live, open and merge with `--admin`, as that file's § "The yes"
  words and places it. Else no lead is asked, live or not: it could only
  open the pull request this session opens itself.
- **With a lead live**, as [§ "Handing a branch to a
  lead"](lead-hand-off.md#handing-a-branch-to-a-lead) finds one: hand
  off to it, by name, or park. Landing here is no option: the landing
  check stops on the lead, which sits in the main checkout.
- **With none**: land, naming the exit, the landing and the worktree's
  removal with its branch, or park.
- **A park keeps the worktree and asks nothing more**, as one issue's
  session did on 2026-10-29: the branch carries no mark, the claim
  holds, and `work-issue` on `<n>` resumes it. One taken at the stop
  below files its design too. **A park with no commit past `<default>`
  comes before this gate**, and offers to release the claim only in the
  session that claimed the card from Open, by
  [park.md](park.md#releasing-a-park-with-no-commit).

**Where the range carries `Closes #<n>` and the issue's body orders
steps past the merge**, such as an update of Dev, then of Test and
Prod, each with a step by hand, the gate's `AskUserQuestion` asks a
second question: file them as one issue, moving to it the `blocked-by`
link of each dependent that needs one, or not. The issue closes at the
merge, or at the user's push, leaving those steps no open card and each
dependent reading unblocked, though it may need what a step makes. A
deferral's range has no such line: its issue stays open and keeps its
steps. **A step past the merge is work the body orders that no other
step here owns.** Though a body may order them too, a retest is the
option above, a typed-only skill's run is named as owed by `work-issue`
step 5, and a run that only exercises the merged change is its step 9's
offer. A stage's update that takes work by hand is more than such a run,
so it counts. **So does a step whose output a dependent needs**, by hand
or not, such as an update by workflow dispatch or an export, bar a
retest: left to those steps, it would let the dependent read unblocked
at the merge.

**The question names each step, and each dependent printed `move`, with
the step it needs, or that it needs none.** An `elsewhere` one is
another repository's, whose number `set-card.py` would read as an issue
here: name it for the user to move. A `closed` one waits on nothing:

```bash
gh issue view <n> --json url,blocking -q '(.url | sub("[0-9]+$"; "")) as $here | .blocking.nodes[] | (if .state != "OPEN" then "closed" elif (.url | startswith($here)) then "move" else "elsewhere" end) + " " + .url + " " + .title'
```

**It asks only what is left**, since the gate can be asked again. An
open issue that already holds the steps, filed by this session or
printed above as `<m>`, itself blocked by `<n>`, leaves only the links
to move; one this session folded into, not yet blocked by `<n>`, leaves
its link first, then those. With none left either, or after a no in this
session, the question is dropped.

**A yes files only beside a route**, to open, merge, hand off or land,
and before that route's first step, so the issue and its links exist
before anything closes `<n>`. A hand-off is no exception: on the pull
request route `landed` comes after the lead's merge, so filing on that
reply, as step 9 files open items, is too late. **Beside "retest first"
or a park, a yes files nothing**, and the gate after the retest, or the
resume's, asks again.

From the worktree, Write the steps as one draft in `file-issue`'s brief
shape, citing `#<n>`, its `blocked-by` `<n>` and, where a step is by
hand, its `needs` `[user]`, which makes the issue the user's to start,
as `lead-sessions` reads it, so no lead launches a worker on it. Invoke
`file-issue` with that path alone, its reconcile table the user's yes
for the filing, and take the issue it reports, new or folded into, as
`<m>`. **A fold leaves `<m>` with no link to `<n>`**, which `file-issue`
writes only on an issue it files or puts on the board: link it first,
the comment Written to `<S>/<m>.blocked.md`, opening `Blocked by #<n>:`
and naming the steps folded in. A refusal saying `<m>` is already
blocked by `#<n>` is no failure:

```bash
uv run --no-project "<scripts>/set-card.py" . <m> --add-blocked-by <n> --comment "<S>/<m>.blocked.md"
```

Then move the link of each dependent `<d>` the yes named to `<m>`, the
comment Written first to `<S>/<d>.relink.md`, opening
`Blocked by #<m> in place of #<n>:` and naming the step `<d>` waits on:

```bash
uv run --no-project "<scripts>/set-card.py" . <d> --add-blocked-by <m> --remove-blocked-by <n> --comment "<S>/<d>.relink.md"
```

**A filing that fails, or a link or a move that exits 1, holds the
route**: take none of its steps, and ask the gate again with the error,
its second question what is left. A link or a move whose error says the
comment posted is rerun without `--comment`.

**A no, or a row the table declines, files nothing and moves no link**,
and the route goes on: step 9 names the steps among what landing owes,
offering none as its run. No `lead-sessions` worker reaches this gate:
its coordinator asks this question before it lands the branch, by that
skill's `references/landing-gate.md` § "An issue's steps past the
merge".

## When the review loop stops

**A critical finding is asked about, not fixed, where either holds**:

- **Its fix is new behaviour**, in any round: a choice nothing has made
  yet, such as a fallback order, a source of truth, what a failed read
  records, or a setup the text would recommend. A correction makes the
  change do what was already decided.
- **The review of a fix raised it**, correction or not. A fix is any
  commit made for a finding, critical or lower, whoever raised it, a
  lead's bounce and a pull request's reviewer included; after a resume,
  `git log <base>..HEAD` names them.

So one correction round runs unasked, on work no fix wrote. **The ask
is one `AskUserQuestion`**, before any fix of that review's, a question
per finding whose answer could differ, each naming its `file:line`, what
the fix would decide and how many rounds of fixes the branch has had,
with these answers:

1. **Fix it and review once more**, recommended for a correction. A
   critical from that review asks again.
2. **Narrow the change**, recommended for new behaviour where a smaller
   change leaves the choice out: first the variant that only reads and
   reports, or the part dropped that the finding is about. The cut is a
   fix, so it is reviewed as one.
3. **Land as is, the finding filed**: prep goes on, and the gate names
   the finding.
4. **Park, the design filed**, recommended for new behaviour no cut
   avoids: the branch stays unmarked with its worktree and claim. Once
   the design is filed as `<m>`, link it, and `work-issue` on `<n>`,
   whose resume reads it, goes on once it is settled:

   ```bash
   uv run --no-project "<scripts>/set-card.py" . <n> --add-blocked-by <m>
   ```

**Either of the last two files the finding as an open item**, a question
that waits on the user, whatever `choosing-fixes.md` § 5's bar and cap
say: by `work-issue` step 9, on a park at once and from the worktree,
and another sender's report names it for the user to file. Its draft
tables the cases, a row each with what each candidate rule does in it,
the rule that only reads and reports among them.

**Where it asks and no user can answer**, as in a headless run, leave the
finding unfixed and the branch unmarked, and report it with the answer
recommended.

**A design settled by fixes keeps raising findings**, since each fix
picks a rule nobody weighed and the next review finds its edge. One
branch took six rounds in six hours, each finding the last fix's
bookkeeping wrong, until the user cut the scope; another was deferred
after five, its work unlanded (both observed 2026-12-16).
