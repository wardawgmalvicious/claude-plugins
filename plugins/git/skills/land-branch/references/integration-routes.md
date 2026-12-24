# Integration routes

Everything behind step 7's routing table, `main` naming step 1's
`<default>` as in `SKILL.md`: why the default is the
default, how to read what `main` requires and why a refusal cannot tell
you, the `gh api` settings read with its `null` caveat, the refspec
mechanics of the no-checkout route and its two silent traps, what it
costs to honour a request for a squash or a merge commit and the message
each passes, why the PR route is not the async merge API and a stack not
this skill's, what `main` gained since the branch forked, and how step 8
reads what landed and CI.

Read this **before the step 6 disclosure** whenever the run is taking
anything but the default `--ff-only` route. Step 6 has to state which
route step 7 will take, so the mechanics have to be in hand while that
disclosure is being written, not after. Steps 4, 7 and 8 link the
sections they need on any route.

## Why not each alternative

**A written convention outranks the default; the history's shape is
not one.** Read the repo's `CONTRIBUTING.md` and agent instructions
before step 6, as `commit-changes` step 4 may already have. Where they
name a mechanism, propose it; a fast-forward stays the default only where
they say nothing. `git log --merges` shows what has landed, not what
the repo wants: on 2026-09-24 a `0` there talked a landing into the
fast-forward beside a `CONTRIBUTING.md` asking for a merge commit, and
the user corrected it.

- **The merge button** — whatever it is configured to do, it is not
  this. Check what the repo actually offers before assuming the button
  was an option at all: where only squash is enabled, the button can
  *only* do the one thing this skill refuses, so there is no version of
  pressing it that preserves the split.
- **A merge commit** — adds a commit to a history that may never have
  had one, and collapses nothing: every SHA survives. `git log --merges
  --oneline origin/<default> | wc -l` from step 1 says what the history has
  done so far, not what the repo wants: a `0` may mean only that no
  multi-change branch has landed yet, so it never outweighs a written
  convention.
  Asked for, or written into the repo's documents, it costs a clause of
  disclosure and not a round — see [Merge commit](#merge-commit--one-clause-and-proceed).
- **Squash** — collapses the logical split `commit-changes` just built. The
  whole point of separate commits is that each is independently
  revertible and citable. Asked for anyway? It is overridable, but not
  silently — see [Squash](#squash--the-full-round).
- **Rebase merge** — rewrites SHAs, and may be disabled outright.

## Reading the repo's merge settings

Read the merge settings rather than assuming them — and read
`delete_branch_on_merge` in the same breath, which step 6's disclosure
needs and which is no more uniform across repos than the other three.
**Prefer a committed answer where the repo keeps one** — a repo that
version-controls its own settings in `.github/repo-settings.json` holds
all four and gives you the value someone intended, for free. Otherwise
ask GitHub:

```bash
gh api repos/<owner>/<repo> \
  --jq '{allow_squash_merge, allow_merge_commit, allow_rebase_merge, delete_branch_on_merge}'
```

Unauthenticated, those fields come back `null` — so a check without a
token proves nothing and a rejection surfaces at merge time. A repo's
answer is not durable either: a delete-and-recreate resets every one of
them to GitHub's defaults, so a committed file and the live repo can
disagree after one. When they do, the live repo is what the merge obeys
and the committed file is what needs reapplying.

**`delete_branch_on_merge` is for planning only.** Step 9 probes the
remote ref instead of acting on this value, and
[branch-deletion.md](branch-deletion.md) says why.

## Pinning the write to one SHA

"Checks passed" is a fact about a SHA, a merge is an action on a ref,
and the ref can move between them — a workflow that pushes to PR
branches, a peer committing onto your local branch, the author. That is
why step 7 reads the PR head once, immediately before integrating, and
every route refuses any other: unpinned, a moved head lands a commit CI
never validated and nothing reports it. On the two local routes a
workflow's push also stays off `main`, since what lands is the local
tip rather than the PR head, and the PR stays open because its head is
not reachable. A mismatch is the answer rather than an error to retry:
find which side moved — `git log <sha>..<branch>` for the local branch,
`git fetch origin pull/<n>/head` for the PR — before anything else. **A
commit authored by `noreply@anthropic.com` among them**, as PR Steward's
are, is read by [pr-steward.md](pr-steward.md#at-step-7-a-moved-head).

**Both halves of a local write name `<sha>`, never a branch**, which git
resolves again when it writes: a peer's commit made after the check, on
the branch or on `main`, would go to `main` with nobody having read it.
So every local route is one command, the bundled `land-checked.sh`, by
the path step 7 of `SKILL.md` names it by, and behind it the push of
`<sha>`:

| Route | For | Before the push, it |
| --- | --- | --- |
| `switch` | the default: `<branch>` is checked out here | moves HEAD to `main` and fast-forwards it |
| `on-default` | `main` is checked out here, `<branch>` in a linked worktree | fast-forwards `main` |
| `push-only` | a tree a peer shares, or a linked worktree | moves nothing |

Its header says what each checks, all of it before anything moves.
**Never fold the push into a script**: a hook that scans a `git push`
reads the command the session sends, and would not see one made there.
The pull request merge stays a command of its own for the same reason, an
ask rule on it matching the command as written
([`--admin`](#--admin-a-merge-past-an-unmet-rule)), and because a script's
`gh` can miss a wrapper ([gh-wrapper-reach.md](gh-wrapper-reach.md)).

**`gh`'s refusal is exercised.** On a private scratch repo, with gh
2.103.3 and a push after the pin, `--match-head-commit <old>` answered
`GraphQL: Head branch was modified. Review and try the merge again.
(mergePullRequest)`, exit 1, and the PR stayed open with `main` unmoved
(2026-11-02).

**A 5xx from the merge call is no failed merge**: a `gh pr merge` by
the pull request row answered HTTP 502, exit non-zero, and the pull
request had merged, its subject and body intact (observed 2026-11-18,
gh 2.104.0, once, in a client repo). Read its state before anything
else, and merge again only while it reads `OPEN`:

```bash
gh pr view <n> -R <owner>/<repo> --json state,mergeCommit,mergedAt
```

## Why the PR route is not the async merge API

**The route stays on `gh pr merge`, which GitHub no longer recommends and
has not deprecated.** gh 2.103.3 calls GraphQL `mergePullRequest` (its
source, read 2026-11-02). That mutation's page and the synchronous REST
merge's both say "We recommend using the asynchronous merge" API, `PUT /repos/{owner}/{repo}/pulls/{pull_number}/merge-async`,
and neither gives an end date (read 2026-11-02).

Moving would cost more than it buys here, by its docs; none of this has
been run:

- **It returns before merging**: a 202 and a UUID, with rules not run at
  that stage and a result kept 24 hours. Step 8's read right after the
  merge would become a poll.
- **No tool wraps it.** It would be `gh api -X PUT`.
- **What it adds goes unused**: stacks, below, and queueing, which
  `gh pr merge` already does where a branch requires a merge queue, by its
  help.

**Reopen this** on a gh release that calls `merge-async`, or a deprecation
notice for either route.

### A stack is not this skill's route

**On a stacked pull request, stop, and name `gh stack` or the PR's merge
box.** This skill lands one branch, and a stack does not fit it, by
GitHub's docs (read 2026-11-02):

- Both `gh pr merge`'s mutation and the sync endpoint say they do not
  support stacks, and `merge-async` merges "all open downstack pull
  requests" with the one asked for.
- A merge commit lands per pull request, which breaks the counts in
  § "Verifying what landed". The stack must also have a fully linear
  history, and only its bottom pull request can merge by bypass.

**Nothing here reads a stack directly**: `gh pr view --json stack` answers
`Unknown JSON field: "stack"`, and no listed field names one (gh 2.103.3,
2026-11-02). A `baseRefName` other than `<default>` hints at a pull request
above the bottom, and a bottom one reads like any other. What
`gh pr merge` prints on a stacked pull request is unmeasured.

## What `main` gained since the branch forked

**Steps 4 and 7 read the other direction, what `origin/<default>`
gained, because nothing else does.** A conflict is textual and per
file, a required check runs the branch's tree, and a review reads
`<base>...<branch>`, which starts at the fork point and holds nothing
the base gained after it. A loose
required check lets a branch merge that "**does not** have to be up to
date with the base branch", and a strict one forces an update that
still passes on prose (docs.github.com, "Available rules for rulesets",
read 2026-11-20). The PR merge then lands on the moved `main`
unrefused, where both fast-forward routes refuse.

**The case**, once, in a client repo whose default required a pull
request (observed 2026-11-20, 2.1.328): after step 1's only fetch,
another pull request merged a rewrite of a doc saying a CI job's last
step was its only one installing a dependency, while this branch, in
step 3's review and four fix commits, added a second install to that
job. The two shared no file: `git merge-tree --write-tree` exited 0,
GitHub read `MERGEABLE`, the required check passed and the managed
review found no issues. Another session's review caught it minutes
before the merge.

**The read starts at the branch's fork point, not step 1's `<base>`**:
a branch cut before `main`'s latest merges has them read by neither
step 3's review, whose range starts at that fork point, nor step 1,
which only records where `main` stood. Until 2026-11-21 step 4 read
from `<base>`: a branch cut at X, with `main` at Y when landing began,
found the tip equal to `<from>` and read nothing of X..Y. So `<from>` is
the fork point at step 4, read after the fetch, and `<seen>` at step 7,
since step 4 read up to it:

```bash
git fetch origin
git merge-base origin/<default> <branch>   # step 4's <from>, the fork point; step 7's is <seen>
git rev-parse origin/<default>         # the tip now: <seen> after each read; equal to <from>: nothing gained, stop here
git diff --name-only origin/<default>...<branch> | sed 's|.*/||' | sort -u > <scratchpad>/branch-names.txt   # the basenames the branch touches
git diff <from> origin/<default> | grep '^+[^+]' | grep -F -f <scratchpad>/branch-names.txt              # the cue: gained lines naming one
git diff --name-only <from> origin/<default>   # every file main gained
```

**Before Claude Code 2.1.345, keep each line a command of its own, with
no `$(...)`**: a linked worktree's guard refused a `names=$(git diff …)`
form and ran each of these alone (observed 2026-11-20, 2.1.330). On
2.1.347 that form ran in a worktree (observed 2026-12-15).

**The cue is a tell, not a proof.** It printed the one line that
mattered in the case above, the doc's table row naming the workflow
file, and has been tried on no other such case. A gained sentence about
the branch's subject that names none of its files prints nothing, and a
common basename matches lines that mean nothing here: over nine commits
of the repo this skill is authored in, against seven names one of which
was `README.md`, it printed 25 lines
(observed 2026-11-20, git 2.55). So the names list is read too, and a
doc among them is opened where the branch changes what it describes.

**A branch far behind `main` reads long**: from the fork point, every
commit it missed. From three fork points in that repo, 22, 153 and 603
commits back, the cue printed 10, 60 and 145 lines and the names list
51, 171 and 636 files, nearly every cue line from `SKILL.md`, a
basename many of its files share (observed 2026-11-21, git 2.55).
**Never bound the read by commits**: a bound drops the oldest gain,
which no review, conflict or check reads either. Where a basename the tree holds more than once floods
the cue, drop it from `branch-names.txt` and read its lines apart,
keeping those that also name its file's folder, which kept 0, 2 and 4:

```bash
git diff <from> origin/<default> | grep '^+[^+]' | grep -F <basename> | grep -F <folder>   # a shared basename's lines naming its folder too
```

A names list too long to read whole is read first for the files gained
in the folders the branch touches, `-- <folder>` on its command, 1, 4
and 8 files from those fork points, then for docs on the branch's
subject by name.

**A gained line the branch makes false is the branch's to correct**:
`git merge origin/<default>` into the branch, never a rebase, since step
3 pushed it and a rewrite needs the `--force` this skill bans; fix it
through `commit-changes`; push. The merge-in, and each merge it brings
from `main`, counts as the branch's own in step 8's `<base>..<sha>`, so
§ "Verifying what landed" still adds up. At step 4 the PR then opens on
the corrected head, which a managed review covers; at step 7 it is a new
head after step 6's yes, so step 6 runs again on it. On a fast-forward
route the merge-in then lands on `main` as a merge commit, which step
7's default otherwise never adds: step 6 names it, with step 1's
`--merges` count, as § "Merge commit" does.

Not checked: whether a managed review re-runs on a head pushed after
the pull request opened.

## Verifying what landed

Step 8 reads `origin/main` against two pins: step 1's `<base>`, where
`main` stood before the landing, and step 7's `<sha>`, the head that was
to land. Until 2026-09-29 it counted merges from HEAD, which the refspec
push and the PR merge both leave on the branch: the count could only
pass the first, and read `0` after the second, where its merge commit
makes `1`. Probes flagged that unprompted on 2026-09-23, 2026-09-25 and
2026-09-29. Reproduced 2026-09-29 against a bare origin on git 2.55,
with a second clone doing the server's merges:

| Route | From HEAD, step 1 → 8 | `<base>..origin/main` merges | `--is-ancestor <sha> origin/main` |
| --- | --- | --- | --- |
| Default fast-forward | 0 → 0 | 0 | 0 |
| Refspec push | 0 → 0 | 0 | 0 |
| Refspec push, then someone else's merge | 0 → 0 | 1 | 0 |
| PR merge, `--merge` | 0 → 0 | 1 | 0 |
| PR merge, after another PR merged | 0 → 0 | 2 | 0 |
| Squash | 0 → 0 | 0 | 1 |
| A branch carrying its own merge, fast-forward | 1 → 1 | 1 | 0 |
| Refspec push from a linked worktree | 0 → 0 | 0 | 0 |

**Expect the branch's own merges, plus one where a merge commit was the
route**; the branch's own is usually `0`:

```bash
git log --merges --oneline <base>..<sha> | wc -l   # the branch's own
git log --merges --format=%s <base>..origin/<default>   # each merge that landed, by subject
```

**Only the ancestor check sees a squash or a rebase merge**: each
rewrites the pinned head and adds no merge. **A count past that is
`main` moving under the PR merge**, which lands on a moved `main` where
both fast-forward routes refuse; the second command lists each, and the
subject step 7 composed marks yours. **Each pin needs its fetch**: a
`<base>` read from a stale `origin/main` counts whatever landed since
the last fetch, and step 8's own fetch is what brings a server-side
merge in.

**Local `main` is a separate check.** A plain fetch moves `origin/main`
alone, and with no fetch at all the PR merge passed
`git rev-parse main origin/main` on two stale lines (2026-09-23);
`git fetch origin <default>:<default>` moves both, and is refused where
`main` is checked out ([linked-worktree.md](linked-worktree.md)).
`--short` takes
exactly one revision and fails `fatal: Needed a single revision`, exit
128 — run twice in one landing before the error was read rather than
retried (2026-09-22; reproduced 2026-09-23, git 2.55).

**`gh` has no `merged` field**: `gh pr view <n> --json merged` answers
*"Unknown JSON field: merged"*. `state` (`MERGED`), `mergedAt` and
`mergedBy` are its fields (confirmed against `gh pr view --json`, 2026-09-16).

### Reading CI

**`gh pr checks` exits non-zero by design** — exit code 8 is *checks
pending*, a failure is likewise non-zero, and a repo with **no CI at
all** exits **1**, printing `no checks reported on the '<branch>'
branch` to **stderr** with stdout empty (gh 2.101.0, measured
2026-09-17). That is the answer, not a broken command; do not retry
it. "No CI configured" and "checks passed" are different states the
exit code does **not** separate — only that stderr line does, so a
run that discarded stderr must report neither.

**A `Claude Approvals` `fail` read after the merge may be no verdict.**
`gh pr checks` prints `action_required` as `fail`, as it does `failure`
(cli/cli's `pkg/cmd/pr/checks/aggregate.go`, read 2026-12-11), and an
Approvals run still going when its pull request merges ends
`action_required`, titled `Change merged or closed; nothing to evaluate`:
one started about six minutes before a merge whose base did not require
it, and ended 48 s after (observed 2026-12-11). Read its title, by
[code-review.md's table](code-review.md#where-main-requires-claude-approvals),
before reporting it.

**To wait for CI, give `gh pr checks <n> --watch` the Bash tool's
`timeout` parameter or `run_in_background` rather than coreutils
`timeout`.** Those keep `gh` bare, on the path step 2's probe vouched
for, while `timeout gh` reaches a wrapper only where a wrapper file
sits on `PATH` ahead of `gh.exe`. Where none did, in a client repo,
the keyring's active account answered
`Could not resolve to a Repository`, as a bad slug reads (2026-09-23).

**gh's agent hint is no CI wait: keep `--watch`.** `gh pr create`,
`gh pr view`, `gh run view`, `gh run watch` and `gh api` suggest
`gh event listen` to an agent "instead of polling", and its check-suite
event waits for less than `--watch` does: one event per suite as each
completes, no all-checks event, none for a commit status set through
the REST API, and a `403` for an account not let into the Event Streams
preview (docs.github.com `using-github-event-streams`, read
2026-12-02). A suite queued with no run under it sends nothing, as the
`claude` app's did on two heads, so a `--count` taken from the suites
listed waits out its `--timeout` and exits 8, its stdout holding only
the suites that did complete: no verdict. The hint goes to stderr
alone, so the URL `gh pr create` prints stays clean, and the one it
printed named review and state events, neither of which says CI has
finished (observed 2026-12-02, gh 2.106.0). **Where the session's
instructions forbid polling**, as the Claude desktop app's do, the wait
is [code-review.md § "The desktop wait"](code-review.md#the-desktop-wait)
instead: a listen, every check read again after each event.

## Reading what `main` requires

**Route on what `main` requires, never on whether a push is refused.**
A refusal is the branch's rules *minus their bypass list, evaluated for
the account that pushes* — so for an account that can bypass, the
rejection that would have sent the run to the PR merge never comes. Its
push to a protected `main` succeeds, skips every required check, and
reports success. Succeeding is the failure mode. In a small estate the
account doing the work is routinely an admin, which makes this the
common case rather than an edge.

That account is a fourth identity beside the three step 2 probes: git's
credential helper picks it, and no one setting names it. A username can
be pinned under more than one key, and gh's helper, with no token in its
environment, answers for gh's active account alone, giving nothing where
another is pinned
([what each helper does](new-repository.md#what-the-machines-own-helper-would-do)).
The pushing account decides whether a push is refused and says nothing
about what the repo requires — the other reason a push must not pick the
route.

The evidence is one client repo's ruleset, read 2026-09-22 and relayed
rather than re-read here: `pull_request` and a required status check on
`main`, with the admin role in the bypass list at mode `always`. The
argument needs only that *some* bypass actor exists.

Read both of GitHub's systems, each from the one endpoint that answers
for it alone. The branch's own `protected` flag stands in for neither:
it read `true` on a `main` with an active ruleset and no classic
protection, and `false` beside a disabled ruleset (2026-10-22), and
GitHub documents its `protected` filter as "branch protections or
rulesets":

```bash
gh api repos/<owner>/<repo>/rules/branches/<default> --jq '[.[].type]'
gh api repos/<owner>/<repo>/branches/<default>/protection --jq '.required_pull_request_reviews != null'
```

The first returns every **active** rule on `main` from rulesets at any
level, repository or organization, and omits rulesets set to *evaluate*
or *disabled*; a `pull_request` in it means `main` requires one. The
second is classic branch protection, which can require a pull request
too: `true` means it does. HTTP 404 with `Branch not protected` means
there is none (an admin token, 2026-10-22). Any other failure is a token
that cannot read the endpoint, untested, and should treat `main` as
requiring one — the PR merge is correct either way, at the cost of a
disclosed merge commit. On the repo this skill is authored in both
systems read empty (2026-09-23): consistent, and discriminating nothing.

A ruleset's `current_user_can_bypass` — `always`, `pull_requests_only`,
`never` or `exempt` — explains why a push got through, but it is
evaluated for gh's token, not for the credential git pushes with. It is
a diagnosis, never a route.

**`required_linear_history` beside a pull-request rule is a stop.**
GitHub documents that pull requests into such a branch "must use a
squash merge or a rebase merge", so `--merge` is unavailable and every
route that respects the gate writes new SHAs — a rebase merge keeps the
split under them, a squash collapses it. Name which, as for a requested
[squash](#squash--the-full-round), then wait. Documented, not exercised.

## `--admin`: a merge past an unmet rule

**Where a rule on `main` stays unmet and only the bypass merges, `gh pr
merge` needs `--admin`, and it goes in only on the user's yes for that
pull request.** The case is a solo stage: a code owner's review required,
self-approval blocked, and one maintainer, so the plain command is
refused. Once the required checks pass on the pinned head, read why:

```bash
gh pr view <n> -R <owner>/<repo> --json reviewDecision,mergeStateStatus
```

`REVIEW_REQUIRED` with `BLOCKED` is the review left unmet. **Step 6
names each rule left unmet**, the review and any check, as what the
merge skips, and asks for `--admin` by name; afterwards the report says
no one reviewed it. The flag skips only the unmet rules and keeps every
other pin:
`gh pr merge <n> -R <owner>/<repo> --admin --merge --match-head-commit <sha> --subject … --body …`
merged in an organization repo where the author was the sole code
owner, and step 7's checks then held: the pull request `MERGED` by the
confirmed account, `--is-ancestor` exit 0, one merge in
`<base>..origin/main` (gh 2.101.0, 2026-10-27). Nine of nine pull
requests in a second such repo went in that way, by its only
developer's knowing choice (2026-10-26).

**A red or waiting `Claude Approvals` check is a required check left
unmet**, so `--admin` skips it and, with it, the Code Review gate its
policy holds: step 6 names both, with the review's findings, and asks
for `--admin` by name
([code-review.md](code-review.md#where-main-requires-claude-approvals)).
Only an account that can bypass every rule requiring the check merges
past it (`approvals-github-rules` § "Who can change or loosen a
policy", read 2026-12-10).

**Auto mode denies the bypass merge unless an ask rule covers it.** The
classifier refused `gh pr merge … --admin`, retry included, as
`[Merge Without Review]`, though the user had said to merge; with an
ask rule on `gh pr merge` each of the next seven showed a prompt and
went through on the user's yes (2026-10-26, 2.1.311). Claude Code's
docs say a content-scoped ask rule "is evaluated before the classifier
and always force[s] a permission prompt, even in auto mode"
(code.claude.com/docs/en/auto-mode-config, § "Add a human checkpoint",
read 2026-10-27). The user-scope payload carries `Bash(gh pr merge *)`
and `PowerShell(gh pr merge *)` asks since 2026-10-28, the pattern
`audit-agent-setup`'s "ask before X" row describes. A cold `claude -p`
probe in auto mode, from outside any repo, had `gh pr merge --help`
denied through each tool and ran `gh pr view --help`, the control
(Haiku 5.5, 2026-10-28). A rule matches the
command as written, so the merge runs as a command of its own, never
after `&&`. **Each twin route asks too**, since 2026-11-03: the REST
merge path and the `mergePullRequest`, auto-merge and merge-queue
mutations, by any client in either shell, and `merge_pull_request` on
any MCP server. A cold probe in default mode had each of the 12 shell
and MCP forms denied, curl and `Invoke-RestMethod` included, while a
Bash read of the pull request and `get_me` ran; no PowerShell control
ran, the tool's parser failing in a `-p` child (Haiku 5.5, 2.1.317,
2026-11-03). A query read from a file, `-F query=@<file>`, matches no
rule. A denial is the user's to answer, never one to route
around.

Not checked: `--admin` on a repo with no bypass actor, refused or the
plain route silently.

## The no-checkout route

**`git switch` is not required to move `main`.** Two writes leave HEAD
where it is, and step 7's table picks between them on what `main`
requires. Where it requires no pull request and **another session holds
the tree** (step 1), the write is the pinned head pushed *to* `main` — the
default's fast-forward minus the checkout. Where it **requires a pull
request**, the write is the PR's own merge, server-side, whoever holds
the tree. Only the first command differs:

```bash
bash <land-checked.sh> push-only <branch> <sha> <default> \
  && git push origin <sha>:refs/heads/<default>   # the write — ff-enforced
# <default> requires a PR? the first command is instead:
#   gh pr merge <n> -R <owner>/<repo> --merge --match-head-commit <sha> --subject … --body …
git fetch origin --quiet
git fetch origin <default>:<default>   # moves the local <default> REF; HEAD untouched
git merge-base --is-ancestor <sha> <default>
```

The ancestor check names `<sha>`, as the push does, so a peer's commit
made on the branch after it does not read as a failed landing. From a
linked worktree,
[linked-worktree.md](linked-worktree.md#step-7-main-is-checked-out-elsewhere)
has what an older CLI's guard refused.

**Read the requirement first; never push to find out.** Until
2026-09-23 this said the reverse — push first, fall through to the PR
merge on a rejection — because the server-side `--merge` adds a merge
commit that a shared tree alone does not need. That cost is real and is
still disclosed, in [one clause](#merge-commit--one-clause-and-proceed).
But push-first sent an account that can bypass straight past the gate,
with no rejection to fall through on. **Pass `-R <owner>/<repo>` on the
PR merge**: it clears gh's `CanDeleteLocalBranch`, which gates every
local-git path, so the merge cannot switch the tree; step 9 owns the
delete. Read in gh v2.101.0.

Both refspec forms **refuse a non-fast-forward without a leading `+`**
— `! [rejected] <src> -> main (non-fast-forward)`, exit 1 — so neither
can rewrite `main`, only advance it. **Never add the `+`**; that is the
`--force` of this route. The fetch has one more (pair reproduced
2026-09-16, push 2026-09-17 on git 2.55):

- **It refuses to update a branch that is currently checked out** in a
  non-bare repo: `fatal: refusing to fetch into branch
  'refs/heads/main' checked out at ...`, exit 128. So it is legal
  *precisely* when someone else's branch is HEAD, and it fails loudly
  in the one case where it would be unsafe. Refused, it moves no ref,
  `origin/main` included, so step 8's two lines can still match, stale,
  and prove nothing. Leave `main` to whoever has it checked out, and say
  so (measured 2026-09-23, git 2.55).

This route is still gated by step 6: whichever line writes `main`, the
push or the PR merge, is the write, whoever performs it.

## Overriding the default — never silently

A squash and a merge commit are **defaults, not laws.** The history is
the user's to shape. But the two do not cost the same, so they do not
get the same gate: one calibrated for the expensive mechanism turns the
cheap one into ceremony, and guidance that is annoying to follow
correctly gets followed loosely.

### Squash — the full round

**A squash keeps the full round.** It collapses the logical split
`commit-changes` just built, and that is not recoverable.

1. **Say what it costs, specifically.** Name the commits that would be
   collapsed — not "squashing loses information" but "this collapses 3
   commits that separate the rule change from its fixtures".
2. **Then wait.** A request that named the mechanism up front has not
   heard the cost yet, so it is not yet a reaffirmation. One round.
3. **Record it in the PR body**, so the history explains its own shape.
4. **Carry the message over.** Pass the title and body `commit-changes`
   wrote, by `--subject` and `--body`, rather than the server's
   default, which a repo setting decides. Relayed from a 2026-09-22
   landing: the default replaced the body with a commit list.

Then do it. A reaffirmed instruction is the answer; pressing the point
twice is worse than the squash.

**A one-commit branch has nothing to collapse**, so its squash gets a
merge commit's treatment instead — one clause, then proceed. The clause
is the new SHA, which costs something only where step 1 found a branch
cut from your tip (below). A 2026-09-22 landing took this exemption
unasked, and the principle above — a gate calibrated for the expensive
mechanism turns the cheap one into ceremony — says it was right to.

**Squash has a second cost whenever someone branched from your tip**,
and that one is not about your history. Preserving the SHAs —
`--ff-only` or a merge commit, either — leaves their base reachable
from `main`, so `git log <default>..<their-branch>` comes back empty and
their branch sits on `main` with nothing to rebase. A squash writes a
new SHA, leaving your commits unreachable from `main`: their branch
carries them as duplicates and their next PR re-proposes your whole
diff as theirs. Step 1's `git branch -vv` is what shows this — a branch
tip equal to your own (observed 2026-09-15).

### Merge commit — one clause and proceed

**A merge commit gets one clause and proceeds.** It collapses nothing:
every SHA survives, and every commit stays independently revertible and
citable. Its whole cost is one extra commit and a non-linear graph — so
state that and step 1's `--merges` count in the same turn, record
it in the PR body, and do it. **No wait**, because the round cannot
tell the operator anything the clause did not, and holding one is the
"pressing the point twice" this section already warns against. Reasoned
2026-09-16, on a repo whose baseline was already `1`.

**Compose its message, as for a squash.** Left unset, GitHub builds it
from the repo's `merge_commit_title`, and `MERGE_MESSAGE`, which the
repo this skill is authored in holds, gives the classic title,
`Merge pull request #<n> from <owner>/<branch>`. GitHub's REST docs
abbreviate it as "from branch-name"; real titles carry the head repo's
owner, as microsoft/vscode's do (read 2026-09-29). On an organization's
repo that is the organization's account name, which may stand in its own
repo's `main` (2026-10-16), but the server writes it where no local check
reads it: an `identity-guard` hook, where installed, reads only the text
a session sends. Relayed from
a client repo, 2026-09-27: its two earlier merges through this route
named the org, and the two landed that day with `--subject` did not.
Pass it anyway, by the rule below, as
`--subject "Merge pull request #<n> from <branch>"` and
`--body "<PR title>"`.

A repo's `merge_commit_title` set to `PR_TITLE` does it per repo, but
that is a settings change, and the user's call. The rule is general:
wherever the server would compose a message — a merge title, a squash
body, a revert title — compose it.

One trap in carrying that out: **`git merge -F -` does not read
stdin.** It fails `error: could not read file '-'` (exit 129) where
`git commit -F -` succeeds, so a merge message has to go through a real
file. Reproduced 2026-09-16.
