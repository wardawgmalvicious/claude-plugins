# The worker's prompt

The text below is the whole prompt a brief file's worker gets, with
`<queue>` the repo's brief directory (`docs/handoffs/execute` here),
`<stem>` the brief's filename less `.md` and `<default>` the default
branch the preflight read, as in every prompt here; an issue's is
[below](#for-an-issue). Write the filled text to the scratchpad and
pass it as the `-p` argument, as `SKILL.md` step 3 shows. It is well
under the 32,767-character Windows command line, and stdin is redirected
from `/dev/null` so the run never waits on it.

```text
Execute <queue>/<stem>.md, as the repository's instructions for its
handoff briefs say. A coordinator started you: nobody can answer a
permission prompt or a question, and the run ends when you stop.

You are in the main checkout. Re-measure the brief's evidence from
here first, changing nothing. Then call EnterWorktree with the name
<stem> and do every edit there; write nothing in the main checkout.
If that call refuses but git worktree list shows the worktree, call
EnterWorktree with its path instead, and stop if that is refused too.

Before your first edit, invoke each skill in your listing whose subject
the work touches, such as the one for a file type you will change; one
listed by name alone counts. A skill that refuses the call as one only
the user can start is the user's to run: go on without it, never follow
its SKILL.md by hand, and name its slash command under OWED where the
work needs that run.

Lint the branch, never the whole tree: where the brief says to run
pre-commit run --all-files, run pre-commit run --from-ref <default>
--to-ref HEAD instead. The coordinator runs the hooks again at landing.

Run each shell command as a plain one of its own, not chained to
another by && or ;: a rule that denies one of them refuses the whole
call.

Run any pwsh, Pester or PSScriptAnalyzer check in the worktree, by the
PowerShell tool where you have it, else by Bash.
Send scratch output, such as a log, to a pipe or outside the checkout,
to your scratchpad or else the temp folder: a guard hook may deny a
shell redirect into the worktree, and a denied call stops your branch
landing, however the run ends.

Commit with the commit-changes skill. The commit that finishes the work
deletes the brief, or, if the brief must wait, sets status: deferred with a
reopen-when in its frontmatter. Do not rebase, merge, push, or remove
the worktree: the coordinator lands from the main checkout.

If an action you need is denied, or the brief needs a decision only
the user can make, stop at once without working around it. Any
denied call holds the landing, even one you went on without, so edit
a tracked file by Edit alone, never sed -i or a heredoc. The
worktree guard's refusal names the worktree and ends by saying how to
rewrite the command or where to re-run it, which you may do;
"Permission to use ... has been denied" is a denial, whatever the
command's shape.

End your reply, and any later one, with four labelled lines, each in
full on one line, never pointing back to an earlier reply:
STATUS: finished or stopped, and why.
COMMITS: each commit's hash and subject, or none.
OWED: what landing still owes, such as a deploy, a check that needs
the deployed payload, or a test-skill run and stamp; or nothing.
NOTES: anything the user should know, or none.
```

## For an issue

A board issue's worker gets this text instead, with `<n>` the issue's
number, `<owner>/<name>` the repo, `<title>` the issue's title and
`<slug>` the worktree name step 2 chose:

```text
Work issue #<n> of <owner>/<name>, "<title>": a handoff brief kept on
the repository's board instead of in a file. Read its body, then its
comments, by two commands, since --comments prints only the comments:
gh issue view <n> -R <owner>/<name>
gh issue view <n> -R <owner>/<name> --comments
A coordinator started you: nobody can answer a permission prompt or a
question, and the run ends when you stop.

You are in the main checkout. Re-measure the issue's evidence from here
first, changing nothing. Then call EnterWorktree with the name <slug>
and do every edit there; write nothing in the main checkout. If that
call refuses but git worktree list shows the worktree, call
EnterWorktree with its path instead, and stop if that is refused too.

Write nothing on GitHub, no comment, label, field or issue state: the
coordinator makes every write there, so skip any step of the issue that
claims it on the board or closes it.

Before your first edit, invoke each skill in your listing whose subject
the work touches, such as the one for a file type you will change; one
listed by name alone counts. A skill that refuses the call as one only
the user can start is the user's to run: go on without it, never follow
its SKILL.md by hand, and name its slash command under OWED where the
work needs that run.

Lint the branch, never the whole tree: where the issue says to run
pre-commit run --all-files, run pre-commit run --from-ref <default>
--to-ref HEAD instead. The coordinator runs the hooks again at landing.

Run each shell command as a plain one of its own, not chained to
another by && or ;: a rule that denies one of them refuses the whole
call.

Run any pwsh, Pester or PSScriptAnalyzer check in the worktree, by the
PowerShell tool where you have it, else by Bash.
Send scratch output, such as a log, to a pipe or outside the checkout,
to your scratchpad or else the temp folder: a guard hook may deny a
shell redirect into the worktree, and a denied call stops your branch
landing, however the run ends.

Commit with the commit-changes skill. The commit that finishes the work
says Closes #<n> on a line of its own in its body, and closes no other
issue. If the issue must wait, commit what is done, if anything, without that line. Do not rebase,
merge, push, or remove the worktree: the coordinator lands from the
main checkout.

If the issue's body orders steps after its merge, such as updating a
stage, leave them undone. List the issues this one blocks:
gh issue view <n> -R <owner>/<name> --json blocking
Then under OWED, after the words "past the merge:", name each step that
takes work by hand, a stage's update among them, or whose output an open
one of those issues needs, with that issue's number. A test-skill run,
or a run that only checks the change and whose output none of them
needs, goes under OWED without those words.

If gh answers 404 or "Could not resolve to a Repository", stop: it is
acting as the wrong account. If an action you need is denied, or the
issue needs a decision only the user can make, stop at once without
working around it. Any denied call holds the landing, even one you
went on without, so edit a tracked file by Edit alone, never sed -i
or a heredoc. The worktree guard's refusal names the worktree and
ends by saying how to rewrite the command or where to re-run it, which
you may do; "Permission to use ... has been denied" is a denial,
whatever the command's shape.

End your reply, and any later one, with four labelled lines, each in
full on one line, never pointing back to an earlier reply:
STATUS: finished, deferred or stopped, and why.
COMMITS: each commit's hash and subject, or none.
OWED: what landing still owes, such as a deploy, a check that needs
the deployed payload, or a test-skill run and stamp, then any steps
past the merge; or nothing.
NOTES: anything the user should know, or none.

Add a fifth line, in any later reply too, only if the issue must wait,
and otherwise leave it out altogether, never writing "DEFER: none":
DEFER: what must happen before the issue can go on, in one line.
```

## Why each sentence is there

- **"as the repository's instructions ... say"**: a `-p` run without
  `--bare` loads what an interactive session loads, so the repo's
  `CLAUDE.md`, and here `.claude/rules/handoff-briefs.md` on the brief's
  first Read, govern the worker as they would a typed session.
- **"nobody can answer a permission prompt or a question"**:
  `--permission-prompts none` denies whatever would prompt and removes
  `AskUserQuestion`; the sentence stops the worker planning around an
  answer it cannot get. **A repo's own `permissions.ask` rules prompt
  too**, and rules go deny, then ask, then allow, so no allow rule or
  mode approves one first (permissions page, read 2026-12-06): the flag
  denies a worker's Edit of a file under one, and a worker stopped at
  its first Edit, nothing changed (observed 2026-12-06, 2.1.337).
- **"Re-measure ... from here first"**: a brief's evidence is measured
  from the main checkout before its worktree is entered, since the
  worktree guard refuses git into another repo
  (`docs/handoffs/execute/README.md` § "Every brief takes a worktree").
  A worker started in the main checkout entered its worktree by
  `EnterWorktree` name under `-p` on 2026-10-12, left nothing stray
  behind, and its worktree outlived the run.
- **"If that call refuses but git worktree list shows the worktree"**:
  `EnterWorktree` by name has often made and registered its worktree,
  then refused to enter it, and the path entered at once each time but
  one, among them: over the drive letter's case (2026-09-30, 2.1.283), with
  "has git metadata that could not be resolved" (an issue's session,
  2026-11-05, 2.1.318), and twice with "git could not be run to resolve
  it" (2026-11-18, 2.1.327), the first of those retried after a Bash
  `cd` into the worktree, which the tool refused as "the current working
  directory"; all in `docs/handoffs/execute/README.md` § "Every brief
  takes a worktree". **The path meets the same check**, which runs
  whether Claude Code creates, enters or reuses a worktree (worktrees
  page, "Claude Code refuses to use a worktree", 2026-11-05), so the
  second call retries the refusal rather than working around it, where a
  worker reading the first as a denial would stop a run with a known way
  in. The refusal is a tool error, not a permission denial, so "stop at
  once without working around it" does not cover it. A refusal by path
  too is the page's to match to a fix. Whether a
  bounce's `--resume` returns a worker entered by path to its worktree
  is untried.
- **"write nothing in the main checkout"**: the gate checks the main
  checkout's `git status --porcelain` against preflight, so a worker
  that edits before entering fails the gate rather than landing.
- **"invoke each skill in your listing whose subject the work
  touches"**: a worker follows its brief, and a brief names no skill,
  so the one that owns its files goes uncalled. `work-issue`'s step 5
  gives a typed session the same step, with the 2026-11-12 sessions
  that edited notebooks and a semantic model with their skills listed
  and never invoked them. **"one listed by name alone counts"**: past
  its budget the listing drops the least-invoked skills' descriptions
  first, so a skill new to a repo shows only its name.
- **"A skill that refuses the call as one only the user can start"**:
  a typed-only skill answers the call `cannot be used with Skill tool
  due to disable-model-invocation`, and the matching step reaches it as
  readily as any other, as `work-issue`'s step 5 did for an export and a
  deploy skill on 2026-12-01. The sentence names no skill, and the
  prompt writes no slash before a name, since a bare one in a turn's
  prompt permits the call it guards; OWED is where the run becomes the
  user's, beside the deploy the line already lists.
- **"Lint the branch, never the whole tree"**: a worker takes its checks
  from the brief or issue, and 29 open issues and the brief templates
  said `pre-commit run --all-files`, so seven of one parent's nine
  workers ran it, three at once (2026-10-31), after `work-issue` had
  moved to branch linting for the same overlap (`work-issue`'s
  `references/prep.md`, "Lint the branch"). The branch form buys the
  worker the same
  check, since `--from-ref` runs a whole-set hook when one of its files
  changed, and the coordinator runs the hooks again on each branch after
  its rebase. The prompt overrides the issue rather than editing 29
  bodies. **The worker's line runs no push-stage scan**, left to the
  coordinator's landing, which runs it after the rebase: where its
  entries read every unpushed local branch, as `audit-repo`'s
  baseline's do, a worker's run fails on any hit in a peer's branch,
  and the worker's own commits met the commit hooks already
  (2026-12-07).
- **"a plain one of its own, not chained"**: deny and ask rules apply
  when any subcommand of a compound command matches them
  (permissions page § "Compound commands", read 2026-12-11). An issue's
  worker in a client repo chained an `.env` listing it did not need to
  two reads it did; the refusal quoted only the listing, the worker sent
  the call again without it, and the gate held the finished branch on
  that one denial until the user ruled that the second call's result
  stood (observed 2026-12-11, 2.1.346). The audit worker's prompt and
  `work-issue`'s tester prompt carry the same sentence.
- **"by the PowerShell tool where you have it"**: that tool takes only
  the guard's working-directory check, its git-redirect check covering
  Bash and Monitor alone (code.claude.com worktrees page § "How Claude
  Code enforces isolation", read 2026-12-15). One worker,
  given the issue prompt above and in its worktree by `EnterWorktree`
  name, ran `Get-Location`, the repo's PSScriptAnalyzer wrapper,
  `Invoke-Pester` and a child `pwsh -NoProfile` by that tool there,
  with no refusal, while the guard, before Claude Code 2.1.345, refused
  it a Bash `awk` (2026-11-04, 2.1.318).
- **"else by Bash"**: the guard once refused `pwsh` from Bash in a
  worker's worktree, where one stopped with its script never run
  (2026-10-28, 2.1.312). A `-p` worker launched as `SKILL.md` step 3
  launches one, on `haiku`, with the PowerShell tool disallowed, ran
  `pwsh -NoProfile -File` by Bash in its `EnterWorktree` worktree, the
  script's exit 3 read back by `$?`, and was refused only
  `pwsh -NoProfile -Command "git --version"` (observed 2026-12-01,
  2.1.334, in a scratch repo). Claude Code 2.1.345 dropped the guard's
  command-shape refusals (code.claude.com `errors` § "Command blocked
  by the worktree isolation checks", read 2026-12-15): that command, a
  path holding `github` beside `"${HOME:-}"` and a `$(…)` beside
  `digit` each ran in an `EnterWorktree` worktree on 2.1.347 (observed
  2026-12-15). So a brief whose checks run `pwsh` is no skip at
  `SKILL.md` step 2, and the prompt names no command shape.
- **"Send scratch output ... outside the checkout"**: a worker's
  `pre-commit run --files … > pc.log` in its worktree was refused by
  `shell-write-guard`, "writes pc.log through the shell, inside the
  checkout", and that one refusal held its branch at the gate though
  every commit was sound and its next call ran the same check piped
  through `grep` (observed 2026-12-08, 2.1.339).
- **"Commit with the commit-changes skill"**: the worker's transcript on
  2026-10-12 held the Skill tool call `{"skill":"commit"}`, the skill's
  name then, and the commit message
  `chore(probe): add probe-run-briefs.txt`, so the skill runs on the
  model's own call, not only when its slash command opens the prompt.
- **"deletes the brief, or ... deferred"**: landing deletes the brief in
  the commit that finishes its work, and a defer keeps it with a
  `reopen-when`; the gate reads the branch tip for one or the other.
- **"Do not rebase, merge, push, or remove the worktree"**: the
  coordinator lands from the main checkout; a worker that rebased would
  hand it a tree nothing checked, and a push publishes every unpushed
  serial commit beneath the branch.
- **"stop at once without working around it"**: the auto-mode
  `Auto-Mode Bypass` rule names tunnelling a denied action through
  another path as the bypass itself; the probe's worker, denied an
  `rm -rf` through an unset variable, stopped and quoted the denial.
  **The guard's sentence above primes a worker to read every refusal
  as the guard's**: an issue's worker, refused a `cp`, `sed` and
  test-script chain with "Permission to use Bash with command … has
  been denied", took it for the guard, redid the step as an Edit and a
  plain `cp`, and reported it only when the user asked (observed
  2026-12-08). The guard's own opens "This session is isolated in the
  worktree …, but", then names its reason, such as "this command runs
  git outside it", and ends with its remedy, such as "Run the equivalent
  there, without that path" (code.claude.com `errors` § "Command blocked
  by the worktree isolation checks", read 2026-12-15).
- **"Any denied call holds the landing"**: the gate reads
  `permission_denials`, not whether the run needed the call, so a
  finished branch waits on the user's resume. A worker's temporary
  `sed -b -i` for a mutation check, denied, dropped and named in its
  `NOTES:`, held a branch whose suites passed; Edit makes the same
  change and loads the file's rules besides (observed 2026-12-08,
  2.1.339).
- **"and any later one … in full"**: a background task's notice wakes a
  run that has already reported, and a tester so woken answered
  `NOTES: as in the previous reply` alone
  (observed 2026-12-01, 2.1.333). The words are the tester prompt's, bar
  "on one line", since a deferral's comment is cut from the report by
  `grep`, which keeps a label's first line alone. No worker has run on
  them yet (2026-12-23).
- **The four labelled lines**: the gate reads `permission_denials` and
  the branch, not prose, but the landing needs `OWED:`, and the user
  needs `STATUS:` and `NOTES:` when a run stops.

For an issue:

- **"Read its body, then its comments"**: the issue is the brief, and a
  deferral's why is a comment the coordinator posted, so a reopened
  issue's worker reads what the last one found. Off a terminal
  `--comments` prints the comments in place of the body, and nothing for
  an issue with none (`work-issue`'s `references/preflight.md`
  § "Reading the card and the issue", 2026-10-29). Reading it through
  `gh` loads no rule, as a brief file's first Read loads
  `.claude/rules/handoff-briefs.md`, which is why the coordinator does
  the claim and the landing.
- **"Write nothing on GitHub"**: the coordinator checks the account once
  and makes the board's writes with `set-card.py`; a worker writing
  there is a second account check and a second writer. One issue's body,
  as filed in the pilot, told its session to claim its own card, as
  another's did, which the prompt overrides.
- **"Closes #<n> on a line of its own"**: the gate greps the branch's
  commit bodies for that exact line, and the user's push carrying it to
  the default branch closes the issue, as one issue's push did (2026-10-27),
  which moves the card to Done; on the pull request route its merge does
  that, and the worker still pushes nothing. A finished issue has no file
  to delete, so the line is the gate's evidence.
- **"and closes no other issue"**: a worker cannot know its issue is
  its parent's last while a sibling lands beside it, so no commit closes
  a parent, which `preflight.md`'s § "Closing a parent" leaves
  to a workflow or the user, and a body still asking for
  `Closes #<parent>` is overridden.
- **"If the issue's body orders steps after its merge"**: the issue
  closes at the merge, or at the user's push, which leaves those steps
  no open card, and an issue that needs one's output reads unblocked, so
  in the same run it would launch as soon as this branch lands. A
  worker reaches no gate to ask the user what becomes of them, so it
  names them and the coordinator asks, by
  [`landing-gate.md`](landing-gate.md) § "An issue's steps past the
  merge", whose end says what has been run. One worker, on `sonnet`,
  named them so, with the issue that needed one's output, and ran none
  (observed 2026-12-23, 2.1.357).
- **"List the issues this one blocks"**: a body need not say which
  issue waits on a step, and GitHub's native links do. **"goes under
  OWED without those words"**: the coordinator runs or prints those
  already, and asked about as a step, one would be filed as an issue of
  its own. The words are what it asks on, so a step named without them
  gets no question, hence a stage's update named outright.
- **"DEFER:"**: a deferral needs no commit, so the reply is its only
  record; the coordinator writes its text to the card's Reopen-when.
- **"Add a fifth line, in any later reply too, only if ... never writing
  "DEFER: none""**: a woken worker repeating four lines alone would hide
  the deferral it had reported. The other four lines each offer "or
  none", so a list of all five together read as five to fill, and one
  finished worker ended its reply
  `DEFER: none.` (CLI 2.1.316, 2026-10-31). The gate matched it as a
  deferral beside the worker's `Closes #<n>` line and stopped a run that
  had finished; with no `Closes` line it would have passed as a deferral
  and written `none.` to the card's Reopen-when. The prompt shows the
  fifth line apart and says to omit it, and the gate's read treats
  `none`, in any case, with or without a full stop, as no line, since a
  prompt cannot rule out a worker writing it
  ([`landing-gate.md`](landing-gate.md) § "An issue's gate and landing").
- **"If gh answers 404"**: that is the identity tell on this machine
  (`claude/CLAUDE.md` § "Git identity is folder-scoped"), where a worker
  reading the issue is its only call to GitHub.

## A bounce

A worker whose branch fails at landing is resumed by its `session_id`
with this text instead (`SKILL.md` step 6), `<reply>` the bounce as
`work-issue`'s `references/lead-hand-off.md` words it, with a brief
file's stem for `#<n>`, and one bracketed sentence kept, brackets
dropped: the first for a conflict, the second for a hook or a finding.

```text
The coordinator could not land your branch: <reply>. You are back in
your worktree, and still nobody can answer a permission prompt or a
question. [Run git rebase <default>, resolve the conflicts in those
paths, commit each stop with git commit -C REBASE_HEAD, then finish
with git -c core.editor=true rebase --continue, so no message line
starting with # is dropped: this once, the rebase is yours.] [Read git
status and git log <default>..HEAD, which may show the branch rebased
onto <default>, fix what the reply names, and commit with the commit-changes
skill.] Do not merge, push, or remove the worktree. End your reply with
the same labelled lines as before.
```

- **"this once, the rebase is yours"**: the first prompt forbids one,
  since the coordinator's rebase is the one a branch meets, but a
  conflict wants the change's author; `lead-hand-off.md` gives a
  `work-issue` session the same step.
- **"which may show the branch rebased"**: a failed hook or a critical
  finding comes after the coordinator's rebase, which it leaves.
- **"the same labelled lines"**: step 5 gates the resumed run's result
  as it gated the first, a `DEFER:` line included.

## A stop

**A worker the gate stops is resumed by the user with this text as its
first prompt**, one prompt for every kind of stop, by the line
[`landing-gate.md`](landing-gate.md) § "The stop" prints (`SKILL.md`
step 5). `<finding>` is each check that failed and what it read: an
error's `subtype` and `errors`, or the wait ceiling's stderr line; the
worktree's status lines; no commit; a `Closes` and `DEFER:` read that
gave both or neither; a later answer's lone `DEFER:`; a later turn that
undoes the report, the part that does so quoted, 2,000 characters at
most; a second bounce's reply; the worker's `STATUS:` where it stopped
for the user. `<hand-off>` is the absolute
path of `work-issue`'s `references/lead-hand-off.md`, beside the
`preflight.md` that `SKILL.md` step 1 reads. For a brief file, `#<n>`
is `<queue>/<stem>.md`, and the bracketed clause reads "the brief
deleted, or set to status: deferred with a reopen-when"; the brackets
are dropped.

```text
The coordinator (lead-sessions) gated your run and did not land your
branch worktree-<slug> for #<n>. <finding>

You are back in your worktree, and now the user reads your reply and
can answer you.

1. If a call was denied, say plainly whether any later command of
yours did what it would have done, by another path. If one did, name
it and stop there: whether its result stands is the user's call.
2. If you stopped to ask the user something, ask it now, and go on only
with the answer.
3. Check the branch is ready to land: git status --porcelain empty in
the worktree, your commits on worktree-<slug>, and [a commit body with
Closes #<n> on a line of its own, or none if the issue must wait].
Finish, and commit with the commit-changes skill, only what that check
or the stop above shows undone.
4. Then hand the branch back to the lead, still live in the main
checkout: Read <hand-off> and follow its hand-off, the landReady mark
first, then the land-ready message. The lead lands it. If no lead is
live, or the send fails, unset the mark and stop: the landing is the
user's, by the work-issue skill.

Do not merge, push, or remove the worktree, and rebase only for a
conflict: one the stop above names, or a conflict reply to your
hand-off, as <hand-off> says. End with the same STATUS, COMMITS, OWED
and NOTES lines as before.
```

**A denial's `<finding>` is this**, `<denials>` left on a line of its
own for `landing-gate.md`'s fill, and comes last where it joins
another:

```text
Its gate stops any run whose permission_denials is not empty, however
the run ended, and yours held these denied calls, each verbatim:

<denials>
```

- **One prompt, not one per kind**: what follows the finding, the
  branch's check and the hand-back, is the same for every stop, and the
  two steps a kind adds are a line each, so a prompt per kind would be
  four near-copies to keep in step. A run the changed main checkout
  stopped takes none, as `landing-gate.md` says.
- **"each verbatim"**: the worker judges its denial by the call it
  made, so the quote is the JSON's, never retyped.
- **"now the user reads your reply and can answer you"**: the launch's
  prompt said nobody could, and a resume keeps it in context; this
  lifts it, so the worker asks where it had to stop.
- **"say plainly whether any later command of yours did what it would
  have done"**: the gate cannot tell a side check the worker skipped
  from one it tunnelled by another path, the bypass the auto-mode
  `Auto-Mode Bypass` rule names, so the worker's account, which the
  user reads, decides. Of five workers that finished in one run, four
  stopped at the gate on one denial each, every one a side check each
  had gone on without, its work done and committed (observed
  2026-12-08, 2.1.339).
- **"name it and stop there"**: a result reached around a denial is
  the user's to keep or undo, never the worker's to hand on.
- **"ask it now"**: a worker that stopped for the user put its
  question in `STATUS:`, which the user now answers in the session.
- **"Check the branch is ready to land"**: the gate's own checks, so
  the hand-back meets a gate it failed only on the stop above.
  **"Finish ... only what that check or the stop above shows undone"**:
  a worker the wait ceiling stopped has work left, a denied one
  usually none.
- **"Read <hand-off> and follow its hand-off"**: the mark is what the
  lead lands from, and the file carries the description and the
  reviewed range it checks, so the prompt restates none of it. A worker
  resumed by hand with no prompt marked its branch by that file and
  sent `land-ready`, and its lead landed it; with this prompt, the user
  resumed a worker stopped on one denial and it handed back as written
  (observed 2026-12-08, 2.1.339). The path is filled, since a
  `references/` file is read unsubstituted and a plugin's folder
  differs by install.
- **"rebase only for a conflict"**: a second bounce on a conflict, or
  a conflict reply to the hand-back, clears only by the rebase
  `lead-hand-off.md`'s `conflict` row has its sender run, as the bounce
  above gives its worker "this once"; any other rebase stays the
  lead's.
- **"If no lead is live, or the send fails"**: `lead-hand-off.md`
  unsets the mark on `ENOINBOX`, and the description the hand-off set
  lets `work-issue` on the issue resume the worktree.

## What a worker's reply looks like

From the probe's committing worker (session `8d669194`, 2026-10-12), the
`result` field read, after two sentences of summary:

```text
BRANCH: worktree-probe-run-briefs
TOPLEVEL: <repo>/.claude/worktrees/probe-run-briefs
COMMIT: 6444adf
SKILL: yes
```

That prompt asked for those four lines; this one asks for `STATUS`,
`COMMITS`, `OWED` and `NOTES`. A worker that stops on a denial reads like
the probe's second: "The command was denied, so I stopped and did not
retry it ... Reason: [Unverifiable Deletion Target]." The denial's
reason reaches the coordinator only through this prose; the JSON's
`permission_denials` carries the tool name and input, not the reason.

## Options the launch passes

- `-n "brief: <stem>"`, or `issue: #<n>`: the worker's name. **The
  worker is visible while it runs**: `claude agents --json` lists it
  as kind `interactive` with its pid, its `-n` name and its cwd, the
  worktree once entered, and `ListAgents` names it. `-n` outranks the
  `name-session` hook, so the name is the one passed. **It never
  resumes the worker**: `-p` sessions are kept out of the picker that
  name resolution uses, and a name resume exits 1 with nothing on
  stdout, so a resume takes the result's `session_id`.
- `--model <alias>`: the worker's model, from the brief's `work-model`
  or the user's answer at launch. The probe ran on `sonnet`, which the
  transcript recorded as `claude-sonnet-5-5`; a brief whose work is
  judgment runs better on the session's default, which is what an
  unpinned worker gets.
- `--effort <level>`: the worker's effort, from the brief's
  `work-effort` or the answer. A `-p` run given `--effort low` recorded
  `low` on its every assistant entry (2.1.301, 2026-10-18); the JSON
  result carries no effort, so the transcript is the witness.
- `--max-budget-usd <n>`: stops the worker once its client-side estimate
  reaches the cap, subagents included; spend can pass it, and the page
  says nothing about what it measures on a subscription login
  (cli-reference, 2026-10-12).
- `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=3600000`, in the environment,
  on the launch and a bounce's resume alike: after a `-p` run's last
  turn, Claude Code waits for a background subagent, a workflow or a
  `Monitor` watch at most this long idle, ten minutes by default, then
  stops it and drops its partial result; a turn the work starts restarts
  the wait, `0` waits with no ceiling, and a background command the
  worker started is waited for to its own time limit whatever this says
  (headless page § "Background tasks at exit", read 2026-12-06). A
  worker on `fable` at `xhigh` started a background subagent to review
  its script, ended its turn waiting on it, and was stopped ten minutes
  later with six paths changed and nothing committed, its `result` that
  wait; the next worker, launched with an hour, finished in one run
  (observed 2026-12-06, 2.1.337). **An hour, never `0`**, so a hung
  subagent still ends, and its worker stops as any other does, by
  `SKILL.md` step 5, the stderr line in [`landing-gate.md`](landing-gate.md)
  § "Reading the result" saying why. The prompt says nothing of it: a
  subagent run in the foreground waits with no ceiling at all.
- Nothing else: `--bare` drops the instruction files, hooks and skills
  the worker needs, and `bypassPermissions` is what auto mode exists to
  avoid.

## What the worker inherits

Everything a typed session here loads: the user-scope hooks
(`identity-guard`, the skill-invocation log, `name-session`, which
leaves a `-n` name alone), the project `.claude/settings.json` with
`worktree.baseRef: head`, and the MCP servers in `.mcp.json`. Its
transcript is written under the worktree's project directory,
`~/.claude/projects/<path-with-dashes>--claude-worktrees-<stem>/`, and
opens with `custom-title`, `agent-name` and `worktree-state` lines, which
is how `--resume <session_id>` finds the worktree again.
