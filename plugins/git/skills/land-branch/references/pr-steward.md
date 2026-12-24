# A pull request PR Steward watches

**Where PR Steward watches the pull request, it can move the head step 7
pins, resolve threads Code Review counts, empty the author's Claude
Approvals seat and merge the base into the branch, all unasked; with no
sign of it, nothing here applies and the landing runs as `SKILL.md`
says.** Most repos have no Claude Ship link, so the one read below is
all this file costs them. PR Steward is the Claude GitHub App's agent,
a public beta whose pages change with no changelog entry: reread
code.claude.com `pr-steward`, `pr-steward-pull-requests` and
`pr-steward-security` first, each by `curl -s` of its `.md`.

## Telling a watched pull request apart

**Read its labels at step 6, after any review's wait, and at step 7's
pin, whose command prints them too:**

```bash
gh pr view <n> -R <owner>/<repo> --json labels -q '[.labels[].name | select(startswith("claude-pr-steward-"))] | join(" ")'   # nothing: not watched
```

- **`claude-pr-steward-watching` marks a watch**, from its start to the
  merge or close, idle or not: it stayed on a pull request after Steward
  went idle with nothing to fix (observed 2026-12-06, 2.1.335). Steward
  takes it off on `@claude stop`, and anyone who removes it stops Steward
  (`pr-steward-pull-requests` § "Start or stop PR Steward on one pull
  request", read 2026-12-10).
- **`claude-pr-steward-is-working` marks it acting now**, about 18 s at
  a time in a trial's first hour (observed 2026-12-06, 2.1.335). Its
  absence is no promise: Steward "can wait before it pushes, for example
  while other checks are still running" (`pr-steward-pull-requests`
  § "Example of a fix for a failing check", read 2026-12-10), and pushed
  a fix about a minute after a review's Important finding (observed
  2026-12-07, a client repo, read by API 2026-12-10). So idle is that
  label off and no Steward commit or reply since the last check or
  review event, and step 7's pin stays the guard.
- **Nothing printed, or a failed read, is today's path**: a head Steward
  moves anyway is refused by step 7's pin, and § "At step 7: a moved
  head" reads its author then.

**Its commits are authored and committed by `Claude
<noreply@anthropic.com>`** (`pr-steward-pull-requests` § "What PR
Steward adds to a pull request", read 2026-12-10). **Read a commit's
author from git, never from `gh pr view --json commits`**, whose
`authors` adds each `Co-authored-by` trailer: a person's commit that
Claude Code co-signed listed `noreply@anthropic.com` beside them, where
the REST commit's `author.email` named the person alone (observed
2026-12-10, gh 2.106.1, a public pull request). **The address marks an
agent, not PR Steward**: another public pull request carried commits
authored and committed by it with no Steward label or comment (observed
2026-12-10). So the label says Steward watches, a commit by that address
says a Claude agent pushed what the user has not read, and § "At step 7:
a moved head" treats the two alike.

## At step 6, on a watched pull request

**Before the question, read the labels and the head again**:
`claude-pr-steward-is-working` on, or a head past the one the review
read, is Steward acting. Wait for the label to come off, by the Bash
tool's `run_in_background`, bounded at 10 minutes, ten times the one
push seen; then a new head, which has no run yet, takes
`code-review.md`'s § "The wait" and this step again:

```bash
for i in $(seq 1 20); do w=$(gh pr view <n> -R <owner>/<repo> --json labels -q 'any(.labels[]; .name == "claude-pr-steward-is-working")'); [ "$w" = true ] || break; sleep 30; done; echo "working=$w after $i"
```

`working=false` is idle; `working=true after 20` is no verdict, a
stop; an empty value is a failed read, which step 7's pin still guards.

**Where the session's instructions forbid polling**, as the Claude
desktop app's do, `code-review.md`'s § "The desktop wait" serves, since
a push starts new check suites on its head, with § "Telling a watched
pull request apart"'s read beside its three reads,
`claude-pr-steward-is-working` counting as pending. **No event fires as
that label comes off**, so where it alone is pending, read it once
more, and where it is still on, end the turn saying so, the listen left
running: its exit, at the next event or its 25-minute bound, wakes the
session, as the user's next message does, whichever comes first. **The
desktop wait's fallback has no Auto-fix
wake here**: on a pull request Steward watches, an
Auto-fix request fails, `PR Steward is already watching this PR.`
(`pr-steward-troubleshooting` § "Auto-fix is unavailable", read
2026-12-10), so where the listen cannot run, the user's next message is
the wake.

Then step 6 names, beside what it names on any pull request:

- **An Important finding Steward pushed a fix for, still counted.** Its
  thread stays open until a later review "judges the issue fixed"
  (`code-review-pull-requests` § "Respond to findings", read
  2026-12-10): the review of Steward's head read no new issues with one
  earlier finding still open (observed 2026-12-07, a client repo). So
  `code-review.md`'s `normal` above 0 row still stops, and the stop
  names the finding, Steward's fix by `git show <sha>`, and the answers:
  merge with the fix read, an `@claude review` as `code-review.md`'s
  § "After fix commits" offers it, or leave the pull request open.
  Whether that review clears the count is unmeasured; in the trial, the
  review of the author's next commit did.
- **Each thread Steward resolved, as a bot's decision not to act**, never
  as one the user handled. By default Steward "Replies and resolves the
  thread" on Code Review's optional findings and pushes nothing for them
  (`pr-steward-pull-requests` § "Default instructions for PR Steward",
  read 2026-12-10), and the counts take in only threads still open
  (`code-review-pull-requests` § "Read the result from a script"), so
  those drop out of `code-review.md`'s table unannounced. `resolvedBy`
  cannot tell Steward from Code Review, both acting as the `claude` app,
  so a thread's last reply does: every optional thread on two watched
  pull requests came back resolved within about 20 s of the review, each
  after a reply signed `– Claude PR steward` (observed 2026-12-06,
  2.1.335). List them, a last line signed so being Steward's:

  ```bash
  gh api graphql -f owner=<owner> -f repo=<repo> -F n=<n> -f query='query($owner:String!,$repo:String!,$n:Int!){repository(owner:$owner,name:$repo){pullRequest(number:$n){reviewThreads(first:100){nodes{isResolved resolvedBy{login} path line comments(last:1){nodes{body}}}}}}}' -q '.data.repository.pullRequest.reviewThreads.nodes[] | select(.isResolved) | "\(.path):\(.line // "-") resolved by \(.resolvedBy.login // "-"): \(.comments.nodes[0].body | split("\n") | last)"'
  ```

  Where `main` requires conversation resolution, Steward's resolve
  meets that rule; a Claude Approvals policy counts a resolve only from
  those its `findings` list names (`approvals-policy` § "`findings`",
  read 2026-12-10).
- **A Claude Approvals check waiting on a person after Steward's push.**
  The author's seat goes, after a later push, to "the person who both
  wrote and pushed the latest commit", and a bot fills it only on a pull
  request it opened (`approvals-policy` § "Whether a pull request's
  author counts", read 2026-12-10). After Steward pushed a fix and a
  merge of the base, the check read `Waiting on human review from any
  person (0/1)`, concluding `action_required`, and Steward commented
  that the author could not give that approval on their own pull
  request (observed 2026-12-07, a client repo). **The page says
  otherwise, and wins**: where the check's summary says the author does
  not count, they comment `@claude approve`, the commit's full SHA
  naming what they read (`approvals-pull-requests` § "Comment commands
  for Approvals", read 2026-12-10). Offer it once the user has read
  Steward's commits; the user posts it, never the session. Sent
  with no SHA, it passed the check on two heads the author had pushed
  (`code-review.md`'s § "The wait"); on one Steward pushed it is
  unmeasured. A commit of the
  author's own refilled the seat
  in the trial, but one made only for that is the user's call.
- **Steward's merge of the base, as the branch's own merge.** It merges
  the base in on a conflict, and when the branch is only behind where
  the author's option says so (`pr-steward-pull-requests` § "Choose what
  PR Steward works on", read 2026-12-10). Step 8 counts it among
  `<base>..<sha>`'s own; on step 7's fast-forward routes it lands on
  `main` as a merge commit, which step 6 names with step 1's `--merges`
  count, as `integration-routes.md`'s § "Merge commit" does. **Never
  rebase it away**: a rebase drops the merge, rewrites Steward's
  commits, and needs the `--force` this skill bans.

**Steward never stands in for step 6's yes.** It is "designed not to
approve or merge", and its service refuses it an approval, a check run
and a branch deletion, but leaves a merge, auto-merge and a force push
to GitHub's branch rules alone (`pr-steward-security` § "Limits on
approvals and merges", read 2026-12-10).

## At step 7: a moved head

**The pin refuses a Steward push as it refuses any mover**: the pull
request merge answers `GraphQL: Head branch was modified. Review and
try the merge again. (mergePullRequest)`, and a local route's compare
fails. Read what moved it, by author:

```bash
git fetch origin <branch>
git log --first-parent --format='%h %ae %s' <sha>..origin/<branch>   # noreply@anthropic.com: a Claude agent's; Steward's where the label is on
```

**`--first-parent` keeps the base's own commits out**: a merge of the
base brings in every commit of `main` since the fork, each by its own
author, which a plain range lists as the branch's and misnames the
mover by. The merge reads as one line; `git show --remerge-diff
<merge>` shows only how it resolved a conflict, the part Steward
wrote, where `--stat` lists every file the base brought in.

**The stop names Steward as the mover**, or a Claude agent where no
label is on, lists its commits for the user to read, a merge of the
base among them, and pins nothing. On the user's yes the new head takes
step 6 again, its checks and its review by `code-review.md`'s § "The
wait", then step 7's pin, read with `claude-pr-steward-is-working` off, since
a pin taken mid-session is refused again. **On a local route the branch
first takes Steward's commits.** Run `ListAgents` now, with step 1's
scripts on its rows, since step 1's and step 7's answers have expired,
and read `git branch --show-current` to pick the bullet below; the move
then reads HEAD again in its own command, as `SKILL.md` step 1 says, so
a HEAD moved since reads false and moves nothing:

- **On `<branch>`, with no peer in this tree**, run
  `[[ "$(git branch --show-current)" == "<branch>" ]] && git merge --ff-only origin/<branch>`.
  No output and exit 1 is the HEAD test failing: HEAD moved under a
  mover `ListAgents` did not show, so stop and report it, as step 7
  does. A refusal ending
  `fatal: Not possible to fast-forward, aborting.`, exit 128, is a
  local commit `origin` lacks: take § "Pushing behind Steward's
  commits", which shows it to the user before any merge. One naming
  files, exit 1, is step 1's leftover in the tree, not a commit: stop
  and report it. It reads
  `Your local changes to the following files would be overwritten by merge`,
  or `The following untracked working tree files would be overwritten by merge`.
- **Anywhere else, a peer in this tree or HEAD on another branch**, as
  in the main checkout a linked worktree's route lands from, run
  `git fetch origin <branch>:<branch>`, which moves the ref alone, never
  a tree or a HEAD, so no peer is touched. Where `<branch>` is checked
  out in any tree, this one too, it refuses, exit 128,
  `fatal: refusing to fetch into branch 'refs/heads/<branch>' checked out at '<path>'`,
  before it checks for a fast-forward: merge nothing, and read
  `git merge-base --is-ancestor <branch> origin/<branch>`, refs alone.
  Exit 0: hand the user `git merge --ff-only origin/<branch>` to run at
  `<path>` once any peer there is done. Exit 1: the branch diverged,
  § "Pushing behind Steward's commits". Where no tree holds it, a
  diverged branch's fetch reads
  `! [rejected] <branch> -> <branch> (non-fast-forward)`, exit 1: that
  section too.

Then step 7's pin again. Each refusal quoted here is git's own in a
scratch repo (observed 2026-12-10, git 2.55.0).

## Pushing behind Steward's commits

**Step 4's correction and step 7's new head each push to a branch
Steward may have pushed to since**, and git refuses: `! [rejected]
<branch> -> <branch> (fetch first)`, exit 1 (observed 2026-12-10, git
2.55.0, a scratch remote). **Never force past it**: a force push drops
Steward's fixes, and a non-fast-forward rule, the only thing that would
refuse one, commonly guards only the long-lived branches, as one client
repo's guards its `dev`, `test` and `prod` alone (observed 2026-12-06).
Fetch, read its commits by § "At step 7: a moved head", and **list the
local side the push would carry**,
`git log --first-parent --format='%h %an %s' origin/<branch>..<branch>`,
`--first-parent` keeping out the commits a merge of the default branch
brings, and keep the tip it ends at, `<tip>`, from
`git rev-parse <branch>`. **Stop there, merging nothing, and show the
user both lists**: no author or SHA tells this session's commits from a
peer's on the same machine, so the user's yes, not a check here, sends
the local side up with Steward's. On that yes, run `ListAgents` now,
with step 1's scripts on its rows, and read `git branch --show-current`.
**On `<branch>`, with no peer in this tree**, merge them in, never a
rebase, and push, HEAD and the listed tip read again in the same
command, as step 7 pins `<sha>`:
`[[ "$(git branch --show-current)" == "<branch>" && "$(git rev-parse <branch>)" == "<tip>" ]] && git merge origin/<branch> && git push origin <branch>`;
the merged head is a new one, so step 6 runs again. No output and exit
1 is that test failing: read `git branch --show-current` again. Off
`<branch>` is HEAD moved under a mover `ListAgents` did not show: stop
and report it, as step 7 does. On `<branch>` is the branch moved since
the list, by a commit, an amend or a reset: list again and ask again.
A refusal quoting either local-changes message § "At step 7: a moved
head" quotes is step 1's leftover: stop and report it. A merge that stops
on a conflict leaves the tree mid-merge and pushes nothing: stop,
naming the files `git diff --name-only --diff-filter=U` prints, for the
user. **Anywhere else, merge nothing**: stop, and hand the user
`git merge origin/<branch>` to run in the tree `git worktree list`
shows on `<branch>`, once any peer there is done, or, where none shows
it, in a tree of its own, `git worktree add <path> <branch>`, so no
peer's tree moves; then the push from there, its
`git worktree remove <path>`, and step 6 again. Never `--ff-only`
there, which a diverged branch always refuses, nor a fetch into the
ref, which takes only a fast-forward.

## Holding Steward off

**Stop it where the landing must not race it**: `@claude stop` as the
whole comment, or removing the `claude-pr-steward-watching` label. It
stays stopped through later pushes, and `@claude steward` or the label
starts it again (`pr-steward-pull-requests` § "Start or stop PR Steward
on one pull request", read 2026-12-10). The comment posts as the user,
so only on their yes. **To keep it off from the start**, step 5's body
carries `<!-- claude-pr-steward-disable -->`, on the user's word (the
same page, § "Keep PR Steward off a pull request from the start").
