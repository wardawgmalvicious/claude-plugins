# A closing keyword in a commit message

A commit message holding a closing keyword before an issue's number
closes that issue when the commit merges into the default branch, and
the pull request carrying it "will not be listed as a linked pull
request" (docs.github.com, *Linking a pull request to an issue*, read
2026-12-08). Whether `closingIssuesReferences` lists such an issue is
inferred, not read, so step 5's check may miss it, or list one the body
names only by `Refs`: that surplus comes from a commit, so leave the
body's line. A keyword naming
`<owner>/<repo>#<n>` closes that repository's issue: read it there, in
each command below.

Step 3 reads the branch's messages for one naming an issue the merge
must not close (step 5). For each, first ask whether `origin` holds the
commit, on any branch, a peer's cut from this one included:

```bash
git fetch --prune origin
git branch -r --contains <sha> --list 'origin/*'   # any line: origin holds it
```

## Not on origin: ask to reword it

Before the push, ask the user whether to reword that commit, naming it
and the issue. A reword rewrites its SHA and every one after it, so a
branch a peer cut from this tip (step 1) no longer shares them: name
that too. On a yes, run step 1's peer check again, since its answer
expires; then the tip is reworded alone, its staged changes left
staged, and only while HEAD is still that commit on `<branch>`, since
a peer's branch cut at the same tip passes a SHA check alone:

```bash
[ "$(git branch --show-current)" = "<branch>" ] && [ "$(git rev-parse HEAD)" = "<sha>" ] && git commit --amend --only -F <message-file>   # --only: nothing staged goes in
```

An earlier commit is the user's to reword in their own terminal, since
`git rebase -i` needs one, and so is any reword while that check finds
a peer in this tree, since a rewrite moves their HEAD too.
**Declined, go on as below.**

## On origin, or the reword declined: disclose and report

**Once `origin` holds the commit, nothing replaces it to drop the
keyword**, in a step given or a step recommended: no reword or amend,
no `git rebase` or fixup, no copy re-created by cherry-pick on a new
branch, no deleting and re-pushing the branch, and no force push,
`--force-with-lease` included. Step 9's delete after the merge pushes
none of the branch's commits, so it stands. A copy on a new branch is still a rewrite: it leaves the
pushed commit on `origin` and lands a different SHA than the one a
clone or a peer holds. Reopen nothing either: the issue is the user's
to reopen. The remedy is words, never a rewrite: the disclosure below,
a follow-up comment or commit saying what happened where the user
wants one, and step 8's reopen line. Step 6 reads each such issue's state, through the `gh` step 2
confirmed, and names the commit, the issue, and, for one reading
`OPEN`, that the merge will close it, with what the close may set off:
a board's automation moving its card, and a notice to its subscribers.
The pull request's body names it too, with no closing keyword before
its number (step 5), so whoever merges a pull request left open for
review sees it.

```bash
gh issue view <n> -R <owner>/<repo> --json state -q .state   # at step 6, then step 8
```

## After the merge

At step 8, read each again. **An issue that read `OPEN` at step 6 and
reads `CLOSED` now** closed at the merge, by the keyword unless someone
closed it meanwhile; one already `CLOSED` at step 6 is reported so,
never as the merge's. Its last `closed` event says which: a close by a
commit's keyword carries that commit's `commit_id`, a close by hand
`null` (observed 2026-12-08, gh 2.106.1):

```bash
gh api repos/<owner>/<repo>/issues/<n>/events --paginate --jq '.[] | select(.event=="closed") | "\(.actor.login) \(.commit_id)"' | tail -n 1
```

Only a close carrying a commit is the merge's. The report gives each
closed at the merge the line that reopens it, to run from this repo's
folder, where step 2's `gh` acts as the owner:
`gh issue reopen <n> -R <owner>/<repo>`, the user's to run or not. One
still reading `OPEN` may be read before GitHub's close: say so, with
the same line for once it reads `CLOSED`, never that the merge left it
open.
