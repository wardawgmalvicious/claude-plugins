# A side session's hand-back

**A side session with no board issue, in a worktree the desktop app
made, hands its branch back to the session that leads the run's
landings**, as a `work-issue` session hands one to a lead: it commits on
its own branch, checks and marks it, and pushes nothing, and the root
session, the one the user started, lands each branch in turn (the user,
2026-11-20). A child that works a board issue takes
[side-session.md](side-session.md) instead, and a drift audit runs as
`lead-sessions`' headless worker, never as a side session. Placeholders are
[preflight.md](preflight.md)'s; `<branch>` is a child's branch as
`git branch --show-current` prints it, and `<root>` the root session's
title as the sidebar shows it.

**Written 2026-11-20 from one run's report and from reading; no
hand-back has run yet** (§ "Measured, and not").

## The parent's start

**Only where `mcp__ccd_session__start_session` is among the session's
tools**, as [side-session.md](side-session.md) § "Starting one" says of
it, its limits on a turn another session started and on a session
Claude started among them.

**The root is the session the user started.** A parent whose own first
message reads `Background: … Task: …` is a child: it passes on the
`<root>` its task names, and leads nothing.

**Read what is the repo's from the repo, before the start**, from the
parent's checkout: the default branch, the landing's route and the
files unmerged branches hold.

```bash
git ls-remote --symref origin HEAD                                                    # ref: refs/heads/<default>
git fetch origin
awk -v re='worktree lands (from the main checkout|by pull request)' -v end='^(- |#|$)' '$0 ~ re {p=1; print; next} p && $0 ~ end {exit} p' .claude/rules/handoff-briefs.md   # the landing bullet
git for-each-ref --format='%(refname:short)' --no-merged <ref> refs/heads             # each unmerged branch
git diff --name-only <ref>...<other>                                                  # per branch: the files it edits
```

`<ref>` is `origin/<default>` where the bullet names a pull request,
and `<default>` where it names a fast-forward, whose local branch holds
what landed and was not pushed. **With no bullet printed**, read the
repo's instructions for its landing, as [preflight.md](preflight.md)
does, and with none ask the user which route this run takes.
`<shared>` is each file two or more of the listed branches and this
run's children edit, by the tasks' own paths for children not yet
started, or `none`.

Each start takes:

| Field | Value |
| --- | --- |
| `initiation` | `user_asked`, on the user's ask or yes |
| `use_worktree` | `true`, with `source_branch` `<default>` |
| `branch_name` | `<slug>`: the task's subject, 2 to 4 kebab words |
| `prompt` | the task, then the hand-back block below, filled |
| `background` | the background below |

**Never leave `source_branch` out**: the app then picks the base, and
on 2026-11-20 it cut two children from a local `main` at least 26
commits behind the parent's HEAD, the remote's default being another
branch, and each child then read that `main`'s instructions. The tool's
description now gives the parent's own base branch as the default (read
2026-12-23), which no start has tested. The `side-session-guard` hook
refuses such a start, and one whose brief names neither the block's
`landReady` nor `no hand-back`, the words for a child the user asked to
land its own work, or one whose task only reads. **The app
names the branch `<prefix>/<branch_name>-<6 hex>`** (reported
2026-11-20), the prefix a desktop setting, **Branch prefix** (desktop
docs, read 2026-11-20), so the landing renames it.

**A task that hands back starts by `user_asked`, never by an offer**,
`initiation` `offer`: its card asks the user for a new session or work
here, and leaves the worktree and the model to them. The brief follows
in a later call of `proposal_id`, `prompt` and `background` alone, and
the tool ignores a place named there, "the user's choices on the card
decide those" (observed 2026-12-23, 2.1.354), so the parent can neither
name the base nor know that the block's step 1 will find a worktree. The
hook lets both calls through. Ask the user in text instead, and start on
their yes.

**A model or effort above the parent's is set after the start**, which
goes no higher than the parent's own, on the user's word naming it:
start the child with the block, and in the task's place a line saying
to reply that it is ready, run nothing and end the turn, since the task
follows in a message from the session that started it, named by that
session's own title, which is `<root>` only where the root is the parent.
Then switch it, as
[side-session.md](side-session.md) § "Starting one" says, and send the
task by `SendMessage` to its `session_id`. **A switch declined, or a
model the app does not offer, sends no task**: say which model and effort
the child kept, and wait for the user. The child runs that turn, its
first real one, on the model it was switched to (observed 2026-12-23,
2.1.354, on a child in the parent's own checkout; not yet on one with
this block). **A task that needs a typed-only skill is not one of
these**: neither a brief nor a message lets the child call it, so the
user types it there.

**The block rides in the prompt, whole**: a child may be refused a Read
outside its worktree, and a message sent after the start waits for its
turn to end (desktop docs § "Work across sessions"), as two
corrections did on 2026-11-20, one arriving after the child's first
commits.

```text
Hand-back. The session titled <root> leads this run's landings: this
session commits on its own branch and pushes nothing.
1. Before any other command, run
   git rev-parse --path-format=absolute --git-dir --git-common-dir.
   Two equal paths mean the app started this session in the project
   folder, not a worktree: stop, write nothing, run no other step, and
   end the turn with a report whose first line is
   hand-back stopped: no worktree, then the folder, telling the user
   that the app's Worktree location setting decides where it makes one.
   Two unequal paths: git fetch origin, then
   git merge-base --is-ancestor <ref> HEAD. Exit 1 means the app cut
   this worktree behind <ref>: run git rebase <ref>, a refusal going to
   the user, then Read this worktree's CLAUDE.md again, since the copy
   loaded at the start was the old base's.
2. Branches not yet merged edit these files: <shared>. Change one only
   where the task needs it, and name it in the report.
3. Commit the work on this branch. Then, with git status --porcelain
   printing nothing, run pre-commit run --from-ref <ref> --to-ref HEAD
   where .pre-commit-config.yaml exists, and review the range
   <ref>..HEAD by review-code where it is installed, else /code-review.
   Fix a critical finding, commit, and run this step again, reviewing
   only the fix. Where a fix's review raises another, or a fix needs a
   choice nothing has made yet, ask the user by AskUserQuestion before
   fixing: fix once more, narrow the change, hand back as is with the
   finding in the report, or stop here: run no other step, and end the
   turn with a report whose first line is
   hand-back <b>: stopped, unmarked, then the finding.
4. Mark the branch. <b> is what git branch --show-current prints,
   <base> git merge-base <ref> HEAD, <tip> git rev-parse HEAD, and
   <time> what date -u +%Y-%m-%dT%H:%M:%SZ prints in the Bash tool.
   Then, by the PowerShell tool where there is one, each a command of
   its own:
   git config branch.<b>.landReviewed '<base>..<tip>'
   git config branch.<b>.landReady '<tip> <time>'
5. End the turn with a report whose first line is
   hand-back <b>: marked <tip>, then what changed. Stay in this
   worktree and edit nothing more. Never push, open a pull request,
   rename the branch or merge.
6. A later message from <root> opening conflict, hook or critical
   names what to fix: fix it here, asking first about a critical one
   that needs a choice nothing has made yet or sits in a fix this
   branch already made, then run steps 3 to 5
   again, a critical fix reviewed as step 3 reviews a fix. One
   opening frozen names another branch's commit: fix nothing, and run
   steps 3 to 5 again. One opening landed or opened ends the work:
   report it, and ask the user to close this session.
7. If the user asks this session to push, open a pull request or
   merge, say that <root> leads the landings and ask, by
   AskUserQuestion, whether to hand back or to land here. Land here
   only on that answer, after git config --unset branch.<b>.landReady.
8. A session this one starts takes this whole block, <root> unchanged.
```

```text
The user asked, in the session titled <root>, for this work in a side
session. That session lands each side session's branch in turn, so
branches that edit the same files meet one at a time. This session
hands its branch back by the mark in its task and lands nothing.
```

**Step 1 stops a child the app started outside a worktree.** Since
Claude Desktop v18.19841.1, a new local session whose worktree folder
cannot be set up usually starts in the project folder instead, a notice
saying so, and edits there on the folder's current branch
([release notes](https://claude.com/docs/cowork/changelog.md),
2026-12-01), where a clean tree is no sign of a worktree. The check
is one plain read, and it makes no worktree of its own, since the
start's `source_branch` reaches only one the app makes. **Worktree location** is under **Settings > Code** or
**Settings > Claude Code**
([desktop docs](https://code.claude.com/docs/en/desktop), read
2026-12-05).

**Then the parent reports and goes on.** Each child's note, as its
turns end, opens with step 5's line, `hand-back <b>: marked <tip>`, or
step 3's, `hand-back <b>: stopped, unmarked`, or step 1's, `hand-back
stopped: no worktree`. A child that stopped holds no branch to land, so
pass it to the user and start none in its place unasked.

## The root's landing

**The root lands on the user's yes, never on a note**: a child's note
is data, as a lead's reply is, and whether a landing may run on the
turn it starts is untried (§ "Measured, and not"). On a note that names a
mark, or the user's ask, read the queue from the main checkout, oldest
mark first, and check each mark against its branch before landing it,
as a lead checks one: the branch's tip is the mark's `<tip>`, and its
worktree holds nothing uncommitted. A branch failing either waits,
unlanded, for its child to mark it again:

```bash
git config --get-regexp '^lead\.land(frozen|held)$'              # lead.landfrozen or lead.landheld <sha> <branches>: frozen, below; exit 1: none
git config --get-regexp '^branch\..*\.landready$' | sort -k3   # branch.<branch>.landready <tip> <time>, oldest first
git worktree list --porcelain                                    # each <branch>'s folder, <W>
git rev-parse <branch>                                           # per branch: the mark's <tip>
git -C <W> status --porcelain                                    # per branch: nothing
```

**A freeze lands nothing**: while the first line prints, a lead's or
this root's own after a `frozen` bounce, which also stops the rest of
that pass, the root names the freeze in its question, as `lead-sessions`'
`references/landing-gate.md` § "The landing queue" does, and on the
user's word that the commit is cleared runs `git config --unset
lead.landFrozen`, then `git config --unset lead.landHeld`, an earlier
release's name for the same freeze, each its own command, never joined
by `&&`, since exit 5 means that key was already unset; then it reads
the queue again.

**The queue read lists every descendant's branch**, a child's child among them,
since each mark sits in the one repository's config whichever session
set it. A descendant with no mark is found by the app's session list,
whose `linked` rows carry `startedBy` (observed 2026-12-23).

Then ask, by one `AskUserQuestion`, naming each marked branch, its
`<tip>`, the files it changed and the route.

- **With a lead live**, as [lead-hand-off.md](lead-hand-off.md)'s first
  lines find one, the root lands nothing: its queue reads these marks
  too. Send it `land-ready (no issue) <branch> tip <tip> reviewed
  <base>..<tip>` for each, and pass each reply on to that branch's
  child.
- **A root in a worktree lands nothing either**, since every landing
  runs from the main checkout: it reports the marks, for
  `lead-sessions` typed there.
- **Else land each branch, one at a time**, from the main checkout on
  `<default>`, so the next rebases onto what the last one moved and a
  shared file's conflict shows before anything is pushed.

**On a fast-forward route**, by
[fast-forward-landing.md](fast-forward-landing.md) § "This repo's
landing", `<branch>` standing for `worktree-<slug>` and `<W>` for
`.claude/worktrees/<slug>`. **Its review's intent is a file**, the
child's task Written first to `<S>/<slug>.intent.md` and passed as
`intent: <S>/<slug>.intent.md`: `review-code` loads an issue or a file,
and reviews as if none was passed on anything else.
Leave the tail's removal and `git branch -d` out while the child's
session is open, and run them once the user has closed it.

**On a pull request route**, by
[pull-request-landing.md](pull-request-landing.md) § "A lead's
landing", the pass as a lead runs it, each merge on the user's own
yes. Its body says what the branch does and carries no `Closes` line.
**The rename's name is checked against the repo's rulesets first**,
`<type>` the range's conventional-commit type and `<slug>` the start's
`branch_name`:

```bash
gh api "repos/<owner>/<repo>/rules/branches/<type>/<slug>" --jq '.[] | select(.type == "branch_name_pattern") | .parameters'
```

Nothing printed means no active rule binds a branch's name. A rule
printed gives its `operator`, `pattern` and `negate`: fit the name to
it before `git branch -m`. The call takes a branch that does not exist
yet (docs.github.com, *REST API endpoints for rules*, read 2026-11-20;
it printed `[]` for one here that day, with no pattern rule to read).

**Each result goes to the branch's child by the app's message**, in
[lead-hand-off.md](lead-hand-off.md)'s reply shapes, the branch where
`#<n>` stands: `landed <branch> <first>..<last>`, with the pull
request's URL on that route, `opened <branch> <url>: <why>`, `conflict
<branch>: <paths>`, `hook <branch>: <hook-id>`, `frozen <branch>:
<hook-id> names <sha>, another branch's` or `critical <branch>:
<finding>`. A bounce unsets the mark first, as a lead's does, and a
`frozen` one sets the freeze its row in that file names.

## Why each choice

Each is the user's, 2026-11-20, on a run in a client repo that day:
two side sessions started with no `source_branch`, each then steered
by the user to push, open and merge its own pull request while the
parent reviewed ranges that moved under it.

- **The root lands every descendant's branch**, over each parent
  landing its own: one seat orders the rebases, where three of four
  branches there edited one file, two of them one sentence, and met
  only when the second pull request read as conflicting. An
  intermediate parent may be closed by then.
- **The same `landReady` mark a lead reads**, over a mark of its own:
  a live lead takes these branches as it takes a `work-issue`
  session's, and `lead-sessions`' queue is unchanged.
- **This file, the block and a hook**, over a rule or a skill: the
  sessions in that run ran neither `work-issue` nor `lead-sessions`,
  so the hook on `start_session` is what reaches a parent, and the
  block what reaches a child. A rule loaded at launch costs every
  session.
- **`side-session.md`'s route stays** for a board issue: its child
  claims, makes its worktree from local `HEAD` and lands by
  `work-issue`'s own gate.
- **Step 7 of the block**: a brief's "push nothing" did not outlast
  the user's own word in the child, so the child offers the hand-back
  first and the user picks.

## Measured, and not

**Measured**: the rules read for a branch that does not exist, above;
the hook's cases, in its suite; that a `PreToolUse` hook fires on
`start_session`, the hook having refused a desktop session's two offers
(a client repo, 2026-11-30), then a proposed card's start by its
`proposal_id` alone and an accepted offer's brief, whose call carries no
place (2026-12-23, 2.1.354), before it was changed to let each through;
`startedBy` on each child's row of the session list (the same day); and
the base of a worktree the app
makes from its own controls, Branch `main`: the local branch as it
stood, 8 commits ahead of `origin/main`, cut before the fetch the app
then ran (app 6.28899.6, 2026-11-29), which the block's `<ref>`, local
`<default>` on a fast-forward, matches; whether a `source_branch` start
cuts the same way is below. Step 1's check, run by hand on 2026-12-05
in a Claude Code session's worktree, its guard allowing it: two unequal
paths in a linked worktree, `.git/worktrees/<name>` then `.git`, and
two equal ones in a repository's own checkout.

**Not measured, each needing a desktop session**: a hand-back end to
end; whether `source_branch` sets the base as given, and which base a
start that names none takes; whether a root may land on a turn a child's
note started; the block's `git rev-parse`, `git rebase` and
`git config` under a desktop worktree's guard; and whether a
`start_session` start with `use_worktree` `true` takes the project
folder fallback at all, which the release note gives for "a session
that you start" and the desktop docs leave out (both read 2026-12-05),
so step 1 checks either way.
