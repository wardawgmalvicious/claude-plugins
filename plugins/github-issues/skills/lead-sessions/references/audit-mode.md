# An audit run: the due drift sources, a session each

`/github-issues:lead-sessions audit [days]` starts one session per due drift
source, each running `audit-source-drift` and `file-audit-findings` for it,
and lands each one's ledger rows from its own queue. Where this session can
start a Claude desktop session, each is a desktop child, by
`work-issue`'s
[audit-session.md](../../work-issue/references/audit-session.md);
where it cannot, as in a terminal, each is a headless `claude -p`
worker in a worktree this session makes, whose questions this session
asks (§ "A headless worker"). It runs in place of `SKILL.md` steps 2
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
counted as `fabric`. **For a headless run, take each due source's open
issues too**: each number in its row's **Issues** column that the view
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
  another, its partner. The two are one session, launched under the
  partner's id with both in its brief, as `audit-session.md` says, so
  the pair is due where either is, and the rider's line in the table
  names its partner.
- **A source the precheck holds not due**: its `due` false, its `note`
  the why, `not due before <date>` for a Next floor ahead or `unchanged
  since <sha>, checked <date>`. **An `unchanged` one is due all the
  same while an issue waits on its next audit, or its pair's**: that
  audit owes the issue its re-check. A floor ahead holds either way,
  as an audit before it has nothing past it to read. Place the
  script's `due`, never re-derive it: it already gives a pair one.
- **A source a child's branch already audits**: `git branch
  --format='%(refname:short)' --list '*audit-*'` prints a name holding
  `audit-<id>`, matched longest id first, as the app names a child's
  branch `<prefix>/audit-<id>-<hex>` and this session a headless
  worker's `worktree-audit-<id>`, a pair's by its partner's id.
  **List every one, merged or not**: a child's branch sits at its base,
  which `<default>` holds, until `file-audit-findings` commits its
  ledger row at the end of its first turn, so `--no-merged` leaves out
  a child still auditing, whose row a second child would overwrite
  from the same base. A branch landed and not yet swept skips nothing
  new at any `<days>` above 0: its row's **Run** is today, which the
  age rule skips already.

`<days>` of `0` makes every source due by age, and the rest still
apply. **`unknown` is no skip**: such a source is due by its age.

## The launch table

**Print it, write it to `$S/launch.md`, and ask once**, as `SKILL.md`
step 2's table: each due source, one with no row first, then the oldest
**Run**, with its last run, its age in days, the precheck's verdict,
the issues waiting on it and the source riding it; each skipped source
with why; `<days>`; and the worker form the next section picks, with
each child's model, `opus`. **A headless run's table adds the gate**:
each due source's open issues, and per source with any, whether to
work them first, which leaves that source out of this run, or audit
past them; and each worker's budget, `--max-budget-usd 20` across its
turns unless the user names another. Ask by `AskUserQuestion` where the
session has it, the launch's yes and each gate together, else end the
turn on the questions. A no launches nothing, and this session goes on
as a bare lead. **With none due, ask nothing**: print the table and go
on as a bare lead.

## Starting the children

**The worker form follows where this session runs.** With
`mcp__ccd_session__start_session` among its tools, loaded or deferred,
start one child per due source, a rider in its partner's, by
`audit-session.md` § "Starting the sessions", every one at once, on the
turn the user's yes opens or returns into: the app refuses a start on a
turn another session's message or an automated event started
(`side-session.md` § "Starting one"). That section's table passes
`model` `opus`, and its `<issues>` are the launch table's. This
session, which the user started, is not held to its 5 at once, which
binds a session Claude started.

**Without the tool**, as in a terminal session or a `claude -p`, run a
headless worker per due source, by § "A headless worker". The
environment is no guide: `CLAUDE_CODE_ENTRYPOINT` reads
`claude-desktop` in the app (`claude/hooks/account-guard.sh`) and read
`cli` in a terminal session, but a `claude -p` launched from a desktop
session's shell inherits `claude-desktop` with no start tool (observed
2026-11-21, 2.1.330); the tool decides.

**The cap of four counts no child**: a child waits on the user's
answers, not on this session, so every due source starts at once, as
that section says. Whether the cap should count it is the first run's
to settle (§ "Measured, and not").

## A headless worker

**Each due source gets a `claude -p` worker in a worktree this session
makes**, as `test-mode.md` runs a tester, which runs three turns, each
opening with its skill's slash command so that skill's pins run it:
the audit, the table, and the filing on the user's answer.
[audit-worker-prompt.md](audit-worker-prompt.md) holds the three
prompts. A pair is one worker under its partner's id, as a desktop
child is.

**Launch what the cap allows, in the table's order**, while fewer than
four workers' processes run: a worker counts while a turn runs, never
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
act on it, land the queue, launch what the cap now allows. A later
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

  ```text
  cd .claude/worktrees/audit-<id> && claude --resume <session_id>
  ```

  Its worktree and branch stay, for the user to resume or remove, and
  the branch keeps the next run off the source, as § "Due sources"
  skips it.

**The worker files on the board itself**, through `file-issue`, on the
user's answer this session relays: the one exception to `SKILL.md`
§ 8's "every GitHub write is the coordinator's", since the drafts and
the report live in the worker's conversation alone, as they do in a
desktop child's.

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

## While the children run

**Each child hands its branch to this session**, by
`audit-session.md` § "The child's steps": it commits its ledger rows on
its own branch, marks it and sends `land-ready (no issue) <branch> …`,
as `lead-hand-off.md`'s "A branch with no issue" says, its prep
recording a `landReviewed` range. Step 6 lands it by its mark as any
marked branch, item 4 reading `git range-diff` against that range and
`review-code` only a patch it shows changed or new, and replies
`landed <branch> <first>..<last>`. A `conflict` naming
`docs/audits/ledger.md` is another source's row landed first: the child
rebases and marks again, by its step 4. A child that stops for the
user, on an audit's question or a refused call, stops its source alone.

**A child's note is one line of the report**, as its turns end, its
first line as the child wrote it (the child's step 5). Nothing polls: a
mark's message wakes step 6, or a headless worker's exit its round, and
the run ends once each child's or worker's branch has landed or it has
stopped, this session staying the lead after it, as step 7 says.

## The report

Step 7's, per source: landed, with its post-rebase SHAs and its
child's note or its worker's last `STATUS:`; stopped, with its note or
its resume command; skipped, and why. Then **this session's own cost**,
as `test-mode.md` § "The report" measures it, and each child's, by the
same script on the `sessionId` of the child's row in `claude agents
--json` where one lists it, which no run has tried for a desktop child:
where none does, say so. **A headless worker's cost** is its latest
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
  upstream. A lead lands the children's rows as well.
- **Desktop children still**: the user likes answering each audit in a
  session of its own, and works in the desktop app as much as in a
  terminal. A terminal lead's form is the next bullet's.
- **Headless workers where no child can start**, since the user
  works as much in a terminal, where `/github-issues:lead-sessions audit`
  launched nothing: a `claude -p` per source, as `test-mode.md`'s testers
  are, whose lead was about a fifth of its first run's $76.50
  (2026-11-17). **What it costs the user**: each audit's questions come
  through this session, one table at a time, not in a session per
  audit.
- **The gate in the launch table**: `audit-source-drift` § 2 audits no
  source past an open issue in its row without the user's answer, and
  the worker cannot ask, which first kept audits off `claude -p`
  (`audit-session.md` § "Why each choice"). It is the one question an
  audit asks that this session can foresee.
- **Filing in a resumed turn**: `file-audit-findings` § 1 needs the
  report in its own conversation, so the worker that audited files, and
  its § 4 stops before the yes where no one can answer, the table left
  in a file for this session to ask.
- **A slash opening each turn, and no `--model`**: the slash runs each
  turn on its skill's pins, as `test-mode.md`'s launch does, where a
  desktop child's bare-name call leaves them to its session.
- **This session resolves a ledger conflict alone**, as `test-mode.md`
  does the stamp file's: the worker has exited, and a row a line away
  is no change of its.
- **7 days by default**, a number after `audit` overriding it, the
  user's call of 2026-11-21.
- **`model` `opus` on each start**: a child's bare-name call leaves the
  two audit skills' `model: opus` unapplied, so a child runs on the
  model it starts on, and the user's default became Fable on
  2026-11-21. `audit-source-drift`'s frontmatter prices a typed run at
  $7.07 on Fable against $2.15 on Opus 5.5 (2026-11-06).
- **The precheck's `due` as given**: it holds a floor ahead and
  an unchanged source not due and gives a pair one `due`, as
  `report-backlog` § 1 places it too.
- **A source a child's branch already audits waits**: two children of
  one source write one row from one base, so the first to land makes
  the second's row stale, which its step 2 stops on only after the
  audit is paid for.

## Measured, and not

**Measured in two halves**, by the arms of an audit run up to the
launch table and of a headless audit worker up to its table
(observed 2026-11-21, 2.1.330): the due rows, each skip, the headless
launch table with its gate, a repo with no registry going on as a bare
lead, and, launched by hand, a worker's audit and table turns. The mode
and its headless form were written that day from reading. **The
desktop form then ran whole on 2026-11-21**: five due
sources at `audit 7`, a child each, all five landed through the lead,
one after a ledger-conflict bounce, their models, levels and costs in
`audit-session.md` § "Measured, and not". Unmeasured:

- this session's own launch and rounds: the lead's arms were denied
  `git worktree add` and `claude -p`, and the workers ran by hand on
  `stream-json`, so no lead has launched a worker, read its JSON or
  asked a `table written` table;
- an `unchanged` source kept due by an issue waiting on its next audit,
  since the live board held none on `code-review`;
- the filing turn, which writes on GitHub, and its branch's landing; a
  `DECIDE:` stop's resume, and a question asked beside `audited` with
  the turn its answer resumes; and a source with findings, whose drafts
  land under `<dir>/file-issue/drafts/`;
- whether a resumed `claude -p` turn whose stdin opens with a
  typed-only skill's slash runs on its `model` pin: it expands, on its
  `effort` pin, as a first turn's does (observed 2026-11-21, 2.1.330),
  but that arm and
  `file-audit-findings`' were already on `opus`;
- what a resume costs after the user's answer took over an hour, when
  the conversation's cache is written again;
- whether auto mode under `--permission-prompts none` lets the worker's
  `file-issue` write on GitHub, and each worker's `total_cost_usd`,
  beside the desktop children's $3.57 to $10.43 of 2026-11-14;
- whether `start_session` takes `model: opus` from a lead on Fable,
  which `audit-session.md` § "Measured, and not" lists;
- whether the cap of four should count a desktop child, which waits on
  the user rather than on this session.
