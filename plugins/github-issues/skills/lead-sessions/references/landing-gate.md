# The gate and the landing

Commands and shapes for `SKILL.md` steps 5 and 6. `$S` is the
scratchpad, `<stem>` the brief's filename less `.md`, `<queue>` the
repo's brief directory. Everything dated was measured in this repo on
2026-10-12, CLI 2.1.293, the landing queue in a pilot of 2026-10-29 on
2.1.312, unless it names a page.

## Reading the result

`--output-format json` prints one object, the Agent SDK's
`SDKResultMessage`. Pass `jq -b` in Git Bash on Windows, where `jq`
otherwise writes CRLF (jq 1.7 or later).

```bash
J="$S/<stem>.json"                                                               # the run being gated: a bounce's resume is "$S/<stem>.resumed.json"
jq -b -r '[.subtype, .is_error, (.permission_denials | length), .num_turns, .total_cost_usd, .session_id] | @tsv' "$J"
jq -b -r '[.result, ([.earlier_results[]?] | reverse[])] | map(strings) | (map(select(test("(^|\n)STATUS:"))) + map(select(test("(^|\n)(COMMITS|OWED|DECIDE|NOTES|DEFER):"))) + .)[0] // empty' "$J"   # the worker's report, STATUS/COMMITS/OWED/NOTES at its end: its newest answer holding a STATUS: line, else any of those lines, else .result
jq -b -r '[.result, ([.earlier_results[]?] | reverse[])] | map(strings) | .[:(map(test("(^|\n)STATUS:")) | index(true)) // (map(test("(^|\n)(COMMITS|OWED|DECIDE|NOTES|DEFER):")) | index(true)) // length] | reverse[]' "$J"   # every answer after that report, oldest first, none with a STATUS: line; prints nothing where the report is the last answer; with no report, every answer, .result last
jq -b -c '.permission_denials[] | {tool_name, command: .tool_input.command, file_path: .tool_input.file_path}' "$J" # empty when nothing was denied; an Edit or Write denial has a path and no command
jq -b -r '.errors[]?, (.startup_failure_reason // empty)' "$J"                    # error variant only; prints nothing on success
grep -F 'Background tasks still running' "${J%.json}.err"                         # the wait ceiling stopped a background subagent; prints nothing otherwise
```

**The success variant** carries `type: result`, `subtype: success`,
`is_error`, `num_turns`, `duration_ms`, `result`, `session_id`,
`total_cost_usd`, `usage`, `modelUsage`, `permission_denials` and
`stop_reason`. A committing worker read: 6 turns, 33 s, est. $0.29,
`permission_denials: []`. It carries `earlier_results` too where the
run answered in more than one turn, on 2.1.353 or later.

**The report is not always in `result`.** Where background work wakes
the run after it answered, `result` holds the last turn's text alone,
and `earlier_results` the answers before it, as strings, oldest first
(headless page § "Read answers when background work starts another
turn", read 2026-12-22). A probe that reported, ended its turn, then
answered a background command's notice with no label left its report in
`earlier_results` alone, and a `--resume` of it listed none of the first
run's answers (observed 2026-12-22, 2.1.355). So the read above takes
the newest answer holding a `STATUS:` line, which every report has, and
only where none does, the newest holding any other labelled line. The
newest labelled line of any kind would not do: a tester woken after its
report answered `NOTES: as in the previous reply` alone
(observed 2026-12-01, 2.1.333), which would hide the report. How to read
what the two give:

- **The newest report wins**: an earlier `STATUS: passed` never stands
  in for a later `STATUS: failed`. The page's own example prints the
  array and `result` together, which hands a grep two `STATUS:` lines.
- **Any later turn that undoes the report**, such as a suite
  that then failed, stops the run as a failed check does. The line after
  that read prints every answer newer than the report, not `result`
  alone, since a second notice can put one more turn after the failure.
- **A labelled line in a later answer is the worker's too**, unless it
  only points back: an `OWED:`, `DECIDE:` or `NOTES:` line adds to the
  report's, and a `DEFER:` line stops the run, bar a `none`, with or
  without a full stop, since the issue checks below read the report's
  alone. The worker, tester and
  audit prompts ask for every line again in a later reply, `STATUS:`
  first, so a lone one should be rare.
- **Any stop prints the report and every answer after it**, as those two
  lines gave them, never `result` alone: that field can read `ok done`
  over the failure that stopped the run. A stop on a turn that undoes
  the report quotes the part that does so as its finding, 2,000
  characters at most.
  Where neither says why the run stopped, as after a denial, read the
  older answers too, `jq -b -r '.earlier_results[]?' "$J"`, and print the
  one that does: a woken worker can give its labelled lines again and
  leave its reason behind.
  **A run with no report** has no labelled line anywhere, and its stop
  prints what the later-answers read gave, alone: every answer, oldest
  first, `.result` last, so a denied worker's unlabelled why is among
  them. The report read's `.result` would only repeat the last.
- **Keep both filters' `(^|\n)`**: jq's `^` matches only the start of the
  whole string, and with it a report opening on prose was passed over
  for an older one (observed 2026-12-22).
- **On an older CLI the field is absent**, so a report `result` lacks is
  in the transcript alone.

**A resumed run's cost counts the whole session**: its
`total_cost_usd` and `modelUsage` include every run before it (again
2026-11-21, 2.1.330), while its `num_turns` is its own (`test-skill`'s
guide to reading a failure, 2026-10-12, both halves). So a
worker resumed after a bounce reports as its cost the
`total_cost_usd` of its latest JSON that is not empty, never a sum of
its runs': the resume's, else the launch's where the resume printed
nothing, as a run killed before its end would, its one object printed
only then. The launch's is then a floor, the killed resume's spend
recorded nowhere, and the report says so.

**A denial does not make an error.** The worker denied
`rm -rf "$PROBE_UNSET/probe-nonexistent-dir"` returned `subtype:
success`, `is_error: false`, exit 0, and:

```json
"permission_denials": [
  {
    "tool_name": "Bash",
    "tool_use_id": "toolu_01C4ke8Yp6ip248qVYLzGNJj",
    "tool_input": {
      "command": "rm -rf \"$PROBE_UNSET/probe-nonexistent-dir\"",
      "description": "Run the requested rm command"
    }
  }
]
```

The reason, `[Unverifiable Deletion Target]`, appears only in the
worker's prose. The SDK page calls `permission_denials` on the result
"the authoritative record"; the `permission_denied` stream events are
best-effort.

**An Edit or Write denial names its file, never its rule**: match the
`file_path` against the rules step 2 read, by
[permission-rules.md](permission-rules.md) § "Naming a denial's cause",
and print the rule it meets with the denial.

**The error variant** has `subtype` one of `error_max_turns`,
`error_during_execution`, `error_max_budget_usd`,
`error_max_structured_output_retries`, plus `errors: string[]` and,
when the start failed, `startup_failure_reason`. A `--resume` that
cannot re-enter its worktree returns `error_during_execution` with
`startup_failure_reason` `worktree_resume_refused` or
`worktree_unverified` and a stderr error (worktrees page).

**A failed run can also be silent**: `--resume` by a `-n` name exited 1
with 0 bytes on stdout and only the MCP-policy warning on stderr, three
times. So read the exit code and the byte count before `jq`.

**stderr** may carry `Warning: claude.ai MCP server blocked by
enterprise policy:` and a connector's name on every run, from a
`deniedMcpServers` entry (82 bytes for one, 2026-10-22). It is not a
failure.

**A run the wait ceiling ended says so on stderr alone**: its
`stop_reason` read `end_turn` and its `result` the turn that began the
wait, `Waiting on the independent review of groups.py before the final
suite run and the commits.`, and its stderr, at the default ten minutes
(observed 2026-12-06, 2.1.337):

```text
Background tasks still running 10m after the last turn (subagent "Review groups.py reconcile script"); stopping them. Set CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 to wait indefinitely.
```

The gate stops it for its missing commit; the line is the why the stop
prints. `SKILL.md` step 3 launches with an hour for this, by
[`worker-prompt.md`](worker-prompt.md) § "Options the launch passes".

## Reading the branch and the trees

```bash
B=worktree-<stem>; W=.claude/worktrees/<stem>
git cat-file -e "$B:<queue>/<stem>.md" 2>/dev/null && git show "$B:<queue>/<stem>.md" | grep -c '^status: deferred'   # nothing: the brief is gone; 1: deferred; 0: still open, stop
git -C "$W" status --porcelain            # must print nothing
git rev-list --count HEAD.."$B"           # at least 1
git status --porcelain                    # must match preflight
git log --oneline HEAD.."$B"              # the commits, pre-rebase SHAs
```

A worker that stopped leaves a worktree with uncommitted edits or no
commit; a worker that finished leaves a clean worktree whose tip lacks
the brief. A worker that deferred leaves the brief with
`status: deferred` and a `reopen-when`, and `lint-briefs` fails the
commit without one, so a deferral that passed `commit-changes` has it.

**A main checkout that differs only under `tests/skills/`, with a
`test-skill: <name>` row in `ListAgents`, holds that tester's fixtures
or stamp, not the worker's**: say so, and gate again once its commit
lands, rather than stopping the run.

## The stop

```powershell
cd '<main checkout>' && claude --resume <session_id> --model <m> --effort <e> (Get-Content -Raw '<S>/<stem>.gate-stop')
```

**The prompt names the stop**, by [`worker-prompt.md`](worker-prompt.md)
§ "A stop", and resumes the session with it as its first turn
(cli-reference's `claude -r "<session>" "query"`, read 2026-12-08).
Write it filled to `$S/<stem>.gate-stop`; with a denial, to
`$S/<stem>.gate-stop.in`, its `<denials>` line left for this to fill
from the JSON:

```bash
jq -b -j --rawfile t "$S/<stem>.gate-stop.in" '. as $j | $t | sub("<denials>"; [$j.permission_denials[] | "\(.tool_name): \(.tool_input.command // .tool_input.file_path // (.tool_input | tostring))" | .[0:2000]] | join("\n") | .[0:20000])' "$J" > "$S/<stem>.gate-stop"; echo "exit=$?"
```

**Each denial is cut at 2,000 characters and the list at 20,000**: the
filled file goes to `claude.exe` as one argument, and Windows caps a
command line at 32,767 characters, so one denied heredoc could
otherwise stop the resume from starting; the worker's own transcript
keeps each call whole.

**A denial is filled, never retyped**: an `awk -v` fill turned `\|`
into `|`, as `-v` reads escapes, where this kept a `\|`, quotes, a
heredoc's lines and an Edit's backslashed path byte for byte, and
PowerShell 7.7 passed the filled file to `claude.exe` as one argument
that its transcript recorded identical (observed 2026-12-08, 2.1.339).
**`--model` and `--effort` are the launch's**, where it passed them,
since a resume keeps neither, as [the landing queue](#the-landing-queue)
says of a bounce's. `(Get-Content
-Raw …)` is PowerShell's; Bash takes `"$(cat '<S>/<stem>.gate-stop')"`.
**A run stopped by a changed main checkout prints the line without
the prompt**: that run lands nothing more, so no branch goes back to
its lead.

**A stopped worker that hands back is answered as a `work-issue`
session, from its `land-ready` on**: every reply, `landed` and a bounce
alike, goes by `SendMessage` to the message's `from`, never a background
`--resume`, which would run a second process on the session the user
has open, and its worktree is swept by the background wait in [the
landing queue](#the-landing-queue), as a `work-issue` session's is,
since it has not exited. A lead answered two hand-backs so, each
`landed` by `SendMessage` (observed 2026-12-08, 2.1.339).

Interactive, from the main checkout, which the line names as the lead's
own directory, absolute, since the user runs what is printed: the session
returns to its worktree (worktrees page; a `-p` resume by id did so on
2026-10-12, `TOPLEVEL` the worktree, `BRANCH` its branch) only when
launched inside the repository (worktrees page § "Resume without
`--worktree`", read 2026-12-05). One run from the folder above the repo,
where a terminal tab opened, lost the repo's hooks (observed 2026-12-05,
2.1.337, by the resumed worker). `&&` keeps a failed `cd` from resuming
anywhere, in PowerShell 7 and Bash alike. Print with it the
worker's report and every answer after it, by [§ "Reading the
result"](#reading-the-result), the denials and the errors. **A resume keeps its
session's id**, which only `--fork-session` replaces (cli-reference
§ `--fork-session`, read 2026-12-02), so a bounce's resume that printed
nothing takes `<session_id>` from the launch's JSON. Leave the worktree and
branch; the queue view reads the worktree as `parked` until someone
resumes or removes it.

## The lock

A `-p` run leaves the lock it took "until a later session's stale-lock
sweep releases it" (worktrees page). Measured: three of five worktrees
were unlocked within two minutes of their runs' exit, two still read
`locked claude session <stem> (pid N)` with the pid gone at two minutes
and at 86 seconds.

```bash
git worktree list --porcelain | grep -E '^locked'   # locked claude session <stem> (pid N)
tasklist //FI "PID eq N" //FO CSV //NH               # Git Bash; pwsh: Get-Process -Id N; the image name is the first field
git worktree unlock .claude/worktrees/<stem>          # only with the pid gone, or held by another image
```

**A live pid holds the lock only while it is a `claude.exe`**, or
`node.exe` for an npm install. Windows reuses a pid soon after its
process exits, so a closed session's lock can name a live process that
has nothing to do with it. In one lead run on 2026-11-14 (2.1.325) this
happened twice. One worker's lock named pid 172320, which was by
then a `pwsh.exe` started five minutes after the worker wrote its
result. Another session's lock named pid 165032, by then a `bash.exe`
started after that session closed. The older test, which asked only
whether the pid was alive, held both sweeps until the lead released the
locks by hand.

`git worktree remove` on a locked worktree: `fatal: cannot remove a
locked working tree, lock reason: claude session <stem> (pid N)` /
`use 'remove -f -f' to override or unlock first`, exit 128. `unlock` on
an unlocked one: `fatal: '<path>' is not locked`, exit 128. A pid still
alive as `claude.exe` is a session at work there: stop.
**A lock whose reason names no
pid stops the sweep too**: one set by hand, `git worktree lock
--reason '<text>'`, reads `locked <text>`, and a bare `git worktree
lock` reads `locked` alone, with no process to test,
so only whoever set it can say it is done; name it in the report.
The sweep's `<lock>` line, in [the landing queue](#the-landing-queue),
makes these reads one command, so a run can carry them.

## This repo's landing

**The commands, and why each is there, are `work-issue`'s**, kept once
for both skills in its `references/fast-forward-landing.md`
§ "This repo's landing": the placement line, the rebase and its
classifier, the subshell, the review, the fast-forward, the deploy and
the removal. There `<slug>` is this file's `<stem>`, and `<before>` is
preflight's `HEAD`. The coordinator runs it as `SKILL.md` step 6 says,
removing a brief file's worktree only with the brief gone from `main`.

**The coordinator checks its parts before it writes the head's
prompt**, by its own command, never in the head's run, since what it
finds decides what that prompt holds; on the pull request route, before
`pull-request-landing.md`'s pass. Where the plugin loads in place from a
checkout, a commit to a part reaches the files at once, and a copy read
hours earlier lands by the old text: three landings ran one `pre-commit`
line after `fast-forward-landing.md` gained "Both `pre-commit` lines,
never one" (reported: a lead in another repo, 2026-12-07). The check
reads the hashes `SKILL.md` step 1 took, so a landing pays for one
command, not a re-read of both landing parts:

```bash
sha1sum -c --quiet "$S/parts.sha1"   # nothing, exit 0: each part as hashed; exit 1 with "<part>: FAILED", or "FAILED open or read" for one gone: changed since
```

**Where it prints a line, run step 1's `sha1sum` line again, then Read
in full each part named there that this session has read**, `SKILL.md`
first, as after a compaction, and write the head's prompt from them:
hashed first, a change made during the reads shows at the next check. A
part this session has not read needs nothing, as its first Read is
current, and one gone was moved or removed, so `SKILL.md`, read again,
names what replaced it. The check printed as its comment says for a
changed part, a gone one and a path holding a space (observed
2026-12-08, GNU coreutils 8.32 in Git Bash).

**A hash, not `git log --since` on the plugin's folder**: a plugin
installed from a catalog lives in a cache folder that is no checkout;
an edit not yet committed in a checkout loaded in place is live with no
commit to date it; and `--since` reads committer dates, which a rebase
sets and a fast-forward keeps, so a commit landed after the Read can
date from before it: one dated 20:22:14 reached `main` at 20:32:02, by
its reflog (observed 2026-12-08, git 2.55.0).

**Its head and tail go to the `command-runner` agent**, as that section
says, with the coordinator's changes. **The head starts at the
rebase**, since the wait below has just run the clear. **The tail is
one run from the fast-forward on**, its own clear first, and the
coordinator runs none of its commands itself, but one an auto-mode
refusal hands back. **For a `work-issue` session's branch** it is that
section's tail less its three removal lines, since the wait below
sweeps that worktree once the session closes, and the `landed` reply
follows the report. **For a worker of this session's**, the mechanical
commands its `OWED:` line names, none of them a step after `past the
merge:`, follow `<deploy-check>`, and the sweep's
lines below, the lock line first, stand in place of the three removal
lines, unless the brief file is still on `main`, whose worktree stays,
or the worker handed back after a stop, whose worktree the wait below
sweeps as a `work-issue` session's ([the stop](#the-stop)): its tail
drops the three removal lines and takes no sweep.
The lock line does in the run what `SKILL.md` step 6 item 3 says, and
a lock stops only the removal, so it waits until then. A held clear, a
held lock, a placement exit of 123, a conflict or a failed hook comes
back in the report, and the coordinator waits, bounces or stops as
below.

**The tail was once one run in name only**: in 35 lead sessions
on this machine's personal account, 2026-11-06 to 11-11 UTC,
`command-runner` prompts carried 104 heads and 31 tails, and the
coordinator ran 85 fast-forwards itself, the lock reads, placements and
removals around them, since this paragraph built the tail from three
places and read the lock before the run. Its landing stretches, three
or more shell-only requests in a row, cost $25.02 over 517 requests,
$5.96 of it the lock's 122 (a scratch split by step of
`find-delegable-stretches.py`'s stretches, 2026-11-11).

**A `work-issue` branch may carry its retest's stamp**, a commit to
the repo's `.tested.json` and maybe more beside it, made
by a `test-skill` child from that worktree (`work-issue`'s
`references/retest.md`). It lands as any commit does. A rebase
conflict in the stamp file bounces as `conflict` like any other, and the
worker re-stamps rather than hand-merging. After the fast-forward,
`fast-forward-landing.md`'s deploy bullet says whether the retest still
holds; a skill the repo's stale-skill check names again goes in the
report as owed.

## The landing queue

`SKILL.md` step 6's own commands, run from the main checkout, with
`B=worktree-<stem>; W=.claude/worktrees/<stem>` as above. `<clear>` is
the first command of `fast-forward-landing.md`'s § "This repo's landing",
and `<placement>` that section's placement line, each less its closing
`; echo "exit=$?"`.

**The queue and the sweep are one read**, oldest mark first. git prints
the key lowercased, `landready`, and matched this regex with the key
spelled either way (2.56.0, a scratch repo, 2026-10-29). **It reads
every branch's mark**, since a branch of another name carries one too:
one `git branch -m` renamed on the pull request route, its mark moved
with it, and the desktop app's `claude/<slug>-<hex>`, each of which a
`worktree-` regex missed. **A side session's hand-back child
sets the same mark**, and its root, finding this lead live, sends the
`land-ready` and passes each reply on (`work-issue`'s
`references/hand-back.md`, 2026-11-20); the app's prefix is a desktop
setting, so such a branch may open otherwise than `claude/`. Such a
branch's `W` is the folder `git
worktree list` pairs with it, relative to the main checkout, the second
line. A scratch repo read a renamed and two `claude/` branches' marks,
gave each its folder, told `ab` from `abc`, and printed nothing for a
branch no worktree holds, one outside the main checkout or `main`
(git 2.56.0, 2026-11-17):

```bash
git config --get-regexp '^lead\.land(frozen|held)$'            # lead.landfrozen or lead.landheld <sha> <branches>: frozen, below; exit 1: none
git config --get-regexp '^branch\..*\.landready$' | sort -k3   # branch.<B>.landready <tip> <iso-time>
git worktree list --porcelain | awk -v b="branch refs/heads/$B" '/^worktree /{p = substr($0, 10); if (m == "") m = p} $0 == b {if (index(p, m "/") == 1) print substr(p, length(m) + 2); exit}'   # per branch: its W; nothing: no worktree inside the main checkout holds it, so stop
git merge-base --is-ancestor "$B" <default> && echo landed     # per branch: landed waits for the sweep; else it is queued
```

**A freeze stops the queue before any marked branch is taken**; marking
and the sweep go on. A pre-push hook that names another branch's commit
while one branch lands stops the whole pass, since each later branch's
scan reads that commit too (`work-issue`'s
`references/lead-hand-off.md`, its `frozen` row). The lead records it in
the repo-level key `lead.landFrozen`, the first line above, which
outlives a compaction or a restart as the marks do; `lead.landHeld`,
the name an earlier release set, is the same freeze, so the line reads
both. **While either reads a value, land nothing**, on a `land-ready`
wake as on any other: name the freeze to the user, with whether any branch still holds `<sha>`, and
wait. A branch marked while frozen is reported frozen, naming the
freeze's commit, never landed or stopped. What a marked branch other
than a deferral blocks, or any marked branch makes wait by a shared
file, waits, and is reported parked if still waiting when the run ends,
naming that branch and the freeze, for a later run on the same targets
to launch once it lands; what a deferral blocks is skipped. "Frozen"
is these keys alone: a landing check that stays `held` stops, by
`SKILL.md` step 6 item 2, and is reported stopped. On the user's word
that the commit is cleared, unset both keys, each its own command,
and land the queue:

```bash
git config lead.landFrozen "<sha> $(git branch --contains <sha> --format='%(refname:short)' | paste -sd, -)"   # the stop: every branch holding <sha>
git branch --contains <sha>                                     # nothing: no branch holds it now, so the freeze is stale
git config --unset lead.landFrozen                              # the lead's, on the user's word that <sha> is cleared; exit 5: already unset
git config --unset lead.landHeld                                # the earlier release's name for it, the same; exit 5: already unset
```

**Step 5 marks a worker's branch** as a `work-issue` session marks its
own, each `git config` a plain command:

```bash
date -u +%Y-%m-%dT%H:%M:%SZ                              # <iso-time>
git rev-parse "$B"                                       # <tip>
git config "branch.$B.landReady" '<tip> <iso-time>'
git config "branch.$B.description" '#<n>'                # an issue's; a brief file's branch takes none
```

**Before landing one**, the mark must match the branch:

```bash
git rev-parse "$B"                     # the mark's <tip>
git -C "$W" status --porcelain         # nothing
git config "branch.$B.description"     # an issue's: #<n>
git config "branch.$B.landReviewed"    # <base>..<tip>, reviewed while its <tip> is the mark's; exit 1, or another tip: none
```

**The wait** runs under `run_in_background`, which re-invokes this
session when it ends; a `-p` coordinator passes `timeout` 2100000 or
more. `landing-clear.sh` exits 1 on a row it holds, so only 1 is waited
out; 3 lands at once, with a `SendMessage` to each `notice` row naming
the range and its files; and 2, what it could not tell, `no row is this
session` among it, or any other code stops at once:

```bash
SECONDS=0; last=; while :; do out=$(<clear> 2>&1); rc=$?; [ "$rc:$out" = "$last" ] || printf '%s\n' "--- ${SECONDS}s exit=$rc" "$out"; last="$rc:$out"; [ "$rc" -ne 1 ] && break; [ "$SECONDS" -ge 1800 ] && break; sleep 10; done; echo "exit=$rc"   # 0: land; 3: land, and message each notice row; 1: still held at 30 minutes; the last block is the latest read
```

**It ends by the clock, not by a count of passes**, at its first read
30 minutes in or later, so the `timeout` above leaves five minutes for
that read and the `sleep` before it. A count could not: each pass's
`sleep 10` adds the read's own time, so 180 passes slept the whole
1800000 they were given, and a wait held throughout would be killed
before its last read. **Each read that differs from the last is
printed as it comes**, so a wait killed anyway still shows which
sessions held the landing, where a print after the loop died with it.
Against a stubbed `<clear>`, its deadline and sleep shortened, a
repeated hold printed once, a changed one again, and exits 0, 1, 2 and
3 each ended as the comment and the paragraph above the fence say
(observed 2026-12-02, bash 5.3).

**The fast-forward carries its own landing check**, since a session can
enter the main checkout between the wait and the merge. It opens the
tail's `command-runner` run, as [this repo's
landing](#this-repos-landing) says, never a request of the
coordinator's own:

```bash
<clear>; rc=$?; { [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; } || exit "$rc"; git merge --ff-only "$B"; echo "exit=$?"   # 1: a session it holds entered since the wait; wait again; 2, or another code of the clear's: stop, and print why; git's own refusal is 1 or 128, and its message says so
```

**A bounce** reads a conflict's paths before the abort, and unsets the
mark in every case:

```bash
git -C "$W" diff --name-only --diff-filter=U   # <paths>, while the rebase is stopped
git -C "$W" rebase --abort
git config --unset "branch.$B.landReady"
```

A `work-issue` session's reply goes by `SendMessage` to the `from` of
its `land-ready` message, or, with that gone from this session's
context, to the row `claude agents --json` lists with `$W` as its
`cwd`. A worker of this session's is resumed by the `session_id` in its
result, in the background, bar one that handed back after a stop, which
is answered as a `work-issue` session ([the stop](#the-stop)), its new
result written to files of its own
and gated again, `J` the resume's JSON:

```bash
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=3600000 claude --resume <session_id> -p "$(cat "$S/<stem>.bounce")" -n "brief: <stem>" --permission-mode auto --permission-prompts none --output-format json < /dev/null > "$S/<stem>.resumed.json" 2> "$S/<stem>.resumed.err"; echo "exit=$?"   # the ceiling as SKILL.md step 3's launch sets it
```

**The launch's result stays as step 3 wrote it**: a resume that prints
nothing would otherwise leave no `session_id` and no cost on disk to
stop or report from, as [reading the result](#reading-the-result) and
[the stop](#the-stop) take them from the latest JSON that is not empty.
One name serves, since a second bounce of the same branch stops the
worker rather than resuming it, as `SKILL.md` step 6 says.

**The resume carries the launch's limits**, none of which a resume
keeps: its `-n` name, `issue: #<n>` for an issue, and the `--model`
and `--effort` the launch passed. Where the launch passed
`--max-budget-usd <n>`, pass `--max-budget-usd <left>`, `<n>` less the
latest JSON's `total_cost_usd`: the resumed run's cap counts only its
own spend, the restored totals left out (cli-reference
§ `--max-budget-usd`, read 2026-12-02). A worker whose `<left>` is not
above 0 is not resumed: it stops, and the report says why.

A `-p` resume by id re-entered its worktree on 2026-10-12, as
[the stop](#the-stop) says, and one dropped its run's `-n` name
(`fast-forward-landing.md` § "This repo's landing"), so it is given
again.

**The sweep** takes a landed branch's worktree once no session sits in
it, whoever's it was. The placement line, run in a subshell from inside
the worktree, places every other session against that worktree instead
of the main checkout. **A lock whose pid is gone is unlocked for any
session's worktree**, a `work-issue` or tester session's as much as a
worker's, and so is one whose pid now runs another image. A pid alive as
`claude.exe` stops the sweep, as in [the lock](#the-lock).
**A worker's sweep ends its tail run, and a `work-issue` session's ends
its wait**, below; a branch the queue read finds landed and unswept
takes these lines as a `command-runner` run of their own. The first
line, `<lock>` below, reads the lock and releases it in one command
when the pid is gone or now runs another image. It matches `$W` to the
end of a `worktree` line, so `ab` never takes `abc`'s lock. Seven lock
shapes ran as its comment says in a scratch repo on 2026-11-14: none, a
dead pid, a live `claude.exe`, a reused `svchost.exe`, a reason with no
pid, a bare lock, and `abc` beside a locked `ab`:

```bash
l=$(git worktree list --porcelain | awk -v w="/$W" '/^worktree /{t = (substr($0, length($0) - length(w) + 1) == w)} t && /^locked/ {print; exit}'); p=$(printf '%s' "$l" | sed -n 's/.*(pid \([0-9][0-9]*\))$/\1/p'); i=$([ -z "$p" ] || tasklist //FI "PID eq $p" //FO CSV //NH | sed -n "s/^\"\([^\"]*\)\",\"$p\".*/\1/p"); if [ -z "$l" ]; then echo "lock: none"; elif [ -n "$p" ] && ! printf '%s\n' "$i" | grep -qixE 'claude\.exe|node\.exe'; then r=${i:+reused by $i}; git worktree unlock "$W" && echo "lock: released, pid $p ${r:-gone}"; else echo "lock: held: $l"; false; fi   # 0: none, or released with the pid gone or reused; 1: held, by a live claude.exe or no pid, so stop as in the lock above
(cd "$W" || exit 2; <placement>); echo "exit=$?"    # 0: no session sits in it; <placement> opens with set, so no &&
git worktree remove "$W"; echo "exit=$?"            # 0, or 255 with the folder held, below; 128: refused, the worktree kept
git branch -d "$B"                                  # drops the mark and the description; refused while git still lists "$W"
[ ! -e "$W" ] || echo "LEFT $W"                     # anything printed: the sweep is not done; exit 0 when clean
```

**A folder left behind after exit 255 is a holder, not a done sweep.**
After a refused removal, exit 128 for a lock or a dirty tree, `LEFT`
fires too, but git still lists the worktree and its files are all
there: read that from the removal's own error, not as a holder. A
process whose
working directory is inside the worktree, or with a file open there,
lets git drop the worktree and keep the folder: `error: failed to
delete '<path>': Permission denied` for a directory, `Invalid argument`
for an open file, exit 255, with its admin entry gone, `git worktree
list` no longer naming it, and the files deleted up to the held one,
which stays with every file git would have reached after it
(Git 2.56.0, a scratch repo, 2026-11-04). A `remove && branch -d`
skips the delete and leaves the branch, so the two run apart, and
`git branch -d` then runs clean. A native
program holds it, `pwsh` or the native child of a bash subshell that
ran `cd` there (`ping` measured); `bash.exe` and `sleep.exe` alone in
the folder did not, since MSYS emulates the working directory. A
`TaskStop` of the bash parent left that child running and the folder
held, as `claude/CLAUDE.md` § "Shell traps" says of `TaskStop`. The
folder outlives the holder: once it exited, a holder whose working
directory was the worktree root left the folder empty, one in a
subfolder kept that subfolder and every entry after it, and an
open-file holder's kept the held file and those after it (Git 2.56.0,
a scratch repo, 2026-11-04).
**Name the holder in the
report** rather than delete the folder: list the orphans created since
the worktree was, with no live parent, and give the user the elevated
`handle` line to confirm one (Sysinternals, on `PATH` here as
`handle.exe`), since unelevated it printed `No matching handles found`
on 2026-11-04 for every cwd holder above and for most tries at a file
its own user held open, which it named twice in about a dozen tries
with the same absolute-path argument. **An unelevated hit names a
holder, and an empty `handle` result clears nothing.** **An empty
candidate list clears nothing**: the query
skips every process with a live parent, so a holder under a terminal,
an editor or an LSP server never shows, and the `handle` line is then
the only witness. Handle matches its argument against `C:\…` object
names, so it takes the folder's absolute, backslash path: `$W`'s
relative, forward-slash form cannot match one, elevated or not
(reasoned from the match, not yet run elevated):

```powershell
$all = Get-CimInstance Win32_Process; $ids = $all.ProcessId; $since = (Get-Item '<W>').CreationTime
$all | Where-Object { $ids -notcontains $_.ParentProcessId -and $_.CreationDate -gt $since } | Select-Object ProcessId, Name, CreationDate, CommandLine   # the candidates; two bash.exe on 2026-11-04; none: not cleared, see above
handle -accepteula -nobanner (Resolve-Path '<W>').Path     # elevated, by the user: the holder's pid
```

Once the holder has exited, `Remove-Item '<W>'` takes an empty folder.
One still holding files needs `Remove-Item -Recurse '<W>'`:
without `-Recurse` it stops on `PowerShell is in NonInteractive mode.
Read and Prompt functionality is not available.` (2026-11-04).

**After exit 0, a `LEFT` is no holder: list what is left before
looking for one.** Git for Windows removes the worktree but leaves an
ignored junction or symlink inside it, and the folder around it, and
reports neither. A repo whose settings set
`worktree.symlinkDirectories: ["node_modules"]` left such a folder in 2
of 5 live sweeps, and every time in a scratch repo, `git branch -d`
running clean (observed 2026-11-11 and 2026-11-12, git 2.56.0.windows.4).
A folder whose one entry is a link is debris that the next preflight's
`find -empty` never takes, so remove it now: `Remove-Item -Recurse
-Force '<W>'`, `rm -rf "$W"` in Git Bash, or
`[System.IO.Directory]::Delete` on the link then the folder, each
removed the link alone and kept its target's files (observed
2026-11-12, pwsh 7.7.0; Windows PowerShell 5.1 untested). The test,
`True` for such a folder and `False` with a second entry beside it:

```powershell
$left = @(Get-ChildItem -LiteralPath '<W>' -Force); [bool]($left.Count -eq 1 -and $left[0].LinkType)
```

**A `work-issue` session's worktree is waited on**, in the background
from its `landed` reply, since only the user can close that session and
nothing tells this one it closed. **The sweep above rides the wait's
own command**, so the coordinator only reads what it printed: until
2026-11-15 it ran the lock read and the removal itself after the wait, 34 of
its landing requests in the window above. `<lock>` is the sweep's first
line, less its `#` comment:

```bash
for i in $(seq 480); do out=$( (cd "$W" || exit 2; <placement>) 2>&1); rc=$?; [ "$rc" -ne 123 ] && break; sleep 30; done; printf '%s\n' "$out"; echo "wait=$rc"; if [ "$rc" -eq 0 ]; then <lock> && { git worktree remove "$W"; echo "remove=$?"; git branch -d "$B"; [ ! -e "$W" ] || echo "LEFT $W"; }; elif [ "$rc" -eq 2 ]; then git branch -d "$B"; fi   # wait=0: closed, swept unless the lock holds; 2: the worktree was gone, the branch deleted; 123: still open at 4 hours
```

Each case ran as its comment says in a scratch repo on 2026-11-11, the
placement stubbed: a dead pid's lock released and swept, a live pid's
and a bare lock held with the worktree and branch kept, no lock swept,
a gone worktree's branch deleted, and 123 touching nothing. **A
`remove=255` with a `LEFT` line is a holder**, read as the sweep's
are; after `remove=128` the `LEFT` is git's refusal, a lock or a dirty
tree, which its error names; after `remove=0`, list what is left, as
above.

On 2026-10-29 it swept one issue's worktree with no word from the user
once they closed its session, where another's had waited for that word.

In the pilot of 2026-10-29, one issue's worktree read `cannot remove a
locked working tree, lock reason: claude session ... (pid 63904)` with
that pid not running, and `git worktree unlock`, then the removal,
cleared it.
On 2026-11-04 a tester's worktree read the same, its session exited
and its pid gone, and failed the sweep, exit 128, where the sweep then
unlocked only a worker's: hence the unlock for any session's above.

## An issue's gate and landing

For a board issue, `<stem>` above is the worktree's slug, its branch
`worktree-<slug>`, and `<n>` the issue's number. Two checks replace the
brief file's at the branch tip:

```bash
B=worktree-<slug>; J="$S/<slug>.json"                                    # after a bounce, "$S/<slug>.resumed.json"
git log --format=%B HEAD.."$B" | grep -c -E '^Closes #<n>[[:space:]]*$'   # 1 or more: finished
jq -b -r '[.result, ([.earlier_results[]?] | reverse[])] | map(strings) | (map(select(test("(^|\n)STATUS:"))) + map(select(test("(^|\n)(COMMITS|OWED|DECIDE|NOTES|DEFER):"))) + .)[0] // empty' "$J" | grep -E '^DEFER: .*[^[:space:]]' | grep -v -i -E '^DEFER:[[:space:]]*none[[:space:]]*[.]?[[:space:]]*$' | tail -n 1     # a line: deferred, its trigger after "DEFER: "
```

The `jq` is [§ "Reading the result"](#reading-the-result)'s read of the
report, so an earlier answer's `DEFER:` never outlives a later report.
The second `grep` drops a `DEFER: none`, in any case, with or without a
full stop: the prompt tells a finished worker to leave the line out, and
one wrote `DEFER: none.` anyway on 2026-10-31, which stopped a run
that had finished.

**Finished** is a `Closes #<n>` line and no `DEFER:` line, on a branch
with at least one commit. **Deferred** is a `DEFER:` line and no
`Closes` line; its commits may number none. Both, or neither, stops the
run as any failed check does. A `DEFER:` line in an answer after the
report is no read of this fence's: [§ "Reading the
result"](#reading-the-result) says when it stops the run. The clean
worktree, the empty `permission_denials` and the unchanged main checkout
hold for either.

**A finished issue lands as a brief does, and writes nothing on
GitHub**, bar [its steps past the
merge](#an-issues-steps-past-the-merge), its card left In flight for the
user's push, as `fast-forward-landing.md` § "This repo's landing" says. Say so in the
report, with the push left to the user. **On the pull request route**
the two `HEAD..$B` reads above take `origin/<default>..$B`, since local
`main` lags and the worktree branches from the remote, and the merge
stands where the push does.

**A deferral lands its commits, if any, then posts the worker's why and
releases the claim**, by `work-issue`'s `references/deferral.md`, which
takes the why and the trigger from the worker's reply into files before
any command reads them. **A `work-issue` hand-off is read by the same
`Closes` count** on its range, its mark and message carrying no form:
0 is a deferral, whose session posts the comment and releases the card
from its worktree on `landed` or `opened` (`work-issue`'s
`references/lead-hand-off.md`), so the coordinator writes nothing on
that card.

**A stopped run leaves the card In flight and assigned**, beside its
parked worktree, so the claim holds for whoever resumes it. Never move a
stopped run's card: a release with the worktree still there would let a
second session take the issue.

## An issue's steps past the merge

**The coordinator asks prep's second question for each branch no
`work-issue` gate asked about**, its own workers' above all: where a
finished issue orders steps past the merge, file them as one issue and
move to it the `blocked-by` link of each dependent that needs one, or
not (the user's call, 2026-12-23). Which
steps count, the question, the writes and their order are
`work-issue`'s `references/prep.md` § "Preparing to land", from "Where
the range carries `Closes #<n>`" to that section's end, read then, and
run from the main checkout where it says the worktree. This section says
only what a lead does otherwise:

- **Who owes it.** A worker of this session's, finished, whose `OWED:`
  names a step after `past the merge:`; one that names none owes
  nothing. **Any other branch no
  `work-issue` gate asked about has its issue's body read for steps**,
  `gh issue view <n>`: a worker's back from a stop, whose last report
  went to the user; an earlier lead's worker's, its mark outliving that
  lead; or another sender's, such as `land-branch`'s, which runs prep
  without its gate. A `work-issue` session's own gate asked, so nothing
  is asked of its branch again. Where a restart leaves no telling whose
  a branch is, read the body: a yes given at such a gate leaves nothing
  to ask, and a no given there is asked once more.
- **None of these steps runs at the landing**, though one reads as a
  command, such as a workflow dispatch: before the user's push it would
  exercise the remote's old branch, and after a yes the new issue holds
  it.
- **When.** Once `SKILL.md` step 6 item 4's review has passed, since a
  bounced branch lands nothing, and before item 5's fast-forward. On
  the pull request route it comes before the landing's `git branch -m`,
  as a reviewer can merge a pull request once it is open. That landing
  waits for the answer.
- **What the question adds**: on a no, this issue no longer holds back
  its dependents in this run once its branch lands, or on the pull
  request route once it merges.
- **On a yes, everything is written before that next command.** A filing
  that fails, or a link or a move that exits 1, holds this landing as
  `prep.md` has it hold a route. **Each dependent moved is parked**, by
  `SKILL.md` step 2, the report naming the new issue: the launch table's
  yes covered no run of it, so a later run on the same targets launches
  the dependent once that issue is done.
- **On a no, a row the table declines, or a step `prep.md` does not
  count**, such as an automated update no dependent needs, the landing
  goes on, and step 7's report names the steps no other open issue holds
  among what landing still owes, for the user to run after their push,
  or once the pull request merges.
- **Add the answer to `$S/launch.md`** as it is given, with the new
  issue's number, so a compaction or a later bounce asks only what is
  left, and after a no nothing.

**Run on scratch repos with a fake board, never on a real one**
(observed 2026-12-23, 2.1.357). By fast-forward, a lead given a yes
filed one issue, moved the dependent's link to it, then landed, the
dependent parked; one given a no landed, and launched the dependent. On
the pull request route a lead asked before the rename and was stopped
there, so what follows an answer on that route is unrun, as are a write
that fails and a restart that must tell whose a branch is.

## Another repo's landing

Four other queues held briefs on 2026-10-12: one under `docs/handoffs/`
with no `execute/`, three under `docs/handoffs/execute/`. Their
instructions decide how a brief's worktree lands; `land-branch` pushes
and opens a pull request, and its step 1 defers to a repo whose instructions
land without a push. Where a repo says nothing, step 1 stops before the
first worker. Their `.claude/settings.json` must set
`worktree.baseRef` to `"head"`, or a brief landed without a push is
missing from the next worktree. **A repo whose landing names a pull
request** takes the default instead, and `work-issue`'s
`references/pull-request-landing.md`, whose lead landing first ran on
2026-11-17; its dated paragraph names what that run left untried.

## Waiting, if the coordinator is not interactive

In an interactive session a background command has no time limit
(tools reference), and a `sleep 630` under `run_in_background` with a
600 s `timeout` completed on 2026-10-12. Under `-p`, a background
command gets 10 minutes by default and up to 2 hours by `timeout`
(7200000), raised further by `BASH_DEFAULT_TIMEOUT_MS` and
`BASH_MAX_TIMEOUT_MS`; a `-p` run also waits at exit for its own
background commands, each to its time limit, and for its background
subagents, workflows and `Monitor` watches, ten minutes of idle by
default (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`; headless page
§ "Background tasks at exit", read 2026-12-06), which a worker's launch
raises to an hour. `Monitor` watches at most 30
minutes per arming. A detached start, `Start-Process` in pwsh or
`nohup ... &` in Git Bash, outlived its tool call by 12 minutes on
2026-10-12; SIGTERM to a `-p` run "terminates the process tree of any
Bash command that is still running" (headless page), so a worker
launched from a `-p` coordinator's Bash dies with it, while a detached
one does not.
