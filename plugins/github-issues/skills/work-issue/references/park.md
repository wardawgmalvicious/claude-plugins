# The user's answers, and a park with no commit

Part of the per-issue procedure, `work-issue`'s alone: its step 5 reads
the first section once the user has answered, and its step 9 the rest.
Its placeholders are [preflight.md](preflight.md)'s.

## Recording the answers

**`needs:user` marks a decision the user owes, and the comment settles
it, so the label comes off with the comment**, never waiting for the
finishing commit. Two sessions parked between the two left issues that
needed nothing more of the user still labelled as theirs, which no
headless run takes (observed 2026-12-19).

Write the comment to `<S>/<n>.answers.md`: a first line saying the user
answered `needs:user`, with the date, then each question with the answer
taken and the options declined, and what the re-measure moved. **Write it
for a session that saw none of this one**: a headless worker reads the
issue's body and its comments, and nothing else. Then, from the
worktree:

```bash
uv run --no-project "<scripts>/set-card.py" . <n> --remove-label "needs:user" --comment "<S>/<n>.answers.md"
```

**The comment posts first, and the label goes only once it has.** A
refusal naming a denylisted term wrote nothing: reword the file by kind
and run it again. On any other failure, a `note: the comment posted`
line means the rerun drops `--comment`.

**With a question still open, the label stays**, and a deferral's
comment, by step 7, carries the answers given. **Where the user declines
the deferral, post those answers then**, or no comment holds them: the
same file, its first line saying which questions were answered and that
`needs:user` stays for the rest, by the command above with
`--add-label "needs:user"` in place of `--remove-label`. `set-card.py`
takes that where the label is already on, and refuses a `--comment` with
no other write (both by `--dry-run`, 2026-12-23).

## Releasing a park with no commit

**A claim with no work behind it only keeps other sessions off the
issue**: `lead-sessions` skips a card In flight, and an issue whose
worktree exists. So a park that made nothing offers the claim back,
**only where this session claimed the card and its own step 1 read it
Open**, and both of these pass in the worktree, `origin/<default>`
standing for `<default>` on the pull request route:

```bash
git status --porcelain                 # must print nothing
git rev-list --count <default>..HEAD   # must print 0
```

**Anything else keeps the claim, with no question**, as every other park
does: a card that was Deferred before the claim, a resumed session, or a
worktree holding work `main` lacks. Where all of it holds, ask by one
`AskUserQuestion`:

1. **Release the claim**, recommended where the card holds no `needs:*`
   label and no open blocker: the empty worktree and its branch go, and
   the card reads Open and unassigned, `ready` for a headless
   `lead-sessions` run.
2. **Keep the claim**, recommended otherwise: the card, the worktree and
   the branch stay, and `work-issue` on `<n>` resumes there, once this
   session leaves by the section below.

**On the release**, first Write any answer the user gave that no comment
on the issue holds, such as one to a question no label marked, to
`<S>/<n>.answers.md`, in the form above. Then `ExitWorktree` `keep`, and
from the main checkout, each line a command of its own:

```bash
git worktree remove .claude/worktrees/<slug>
git branch -d worktree-<slug>   # its #<n> description goes with it; -D on the pull request route, where -d refuses while local <default> lags
uv run --no-project "<scripts>/set-card.py" . <n> --status Open --unassign   # with --comment "<S>/<n>.answers.md" where this step wrote it
```

**The worktree goes before the card**, so a refused removal leaves the
claim over what it holds. Exit 128 is a lock or a file in the tree, and
exit 255 a folder a process holds, each read by
[fast-forward-landing.md](fast-forward-landing.md)'s bullets on the
worktree's removal: a 255 goes on, and a 128 it does not clear stops
here, the claim kept. A `set-card.py` exit other than 0 leaves a claim
with no worktree: print the card and the command, for the user to rerun.

**Then read the issue as the queue view does**, which prints its group,
`ready` where nothing else holds it, then `-`, no claim:

```bash
uv run --no-project "<scripts>/handoff-status.py" . --no-inbox --json | jq -b -r '.repos[0].briefs // [] | .[] | select(.path == "#<n>") | [.group, (.in_flight // "-")] | @tsv'
```

**The report says which was picked.** Released and `ready`, it asks the
user to close this session, since one a lead's line started keeps the
name `issue: #<n>`, which a lead reads as that issue's worker, then to
type this in the live lead's session, or with none live in a new one in
the main checkout:

```text
/github-issues:lead-sessions #<n>
```

In any other group, it names what the view shows, such as an open
blocker, in that line's place.

## Keeping the claim with no commit

**A session that ends inside a clean worktree can take it along**: Claude
Code removes the folder and its branch, unasked where the session is
unnamed and by a prompt where it is named (worktrees docs, § "Clean up
worktrees", read 2026-12-23), and the card still reads In flight. So
**every park with no commit that keeps its claim**, by the user's pick
above or with no question asked, leaves by `ExitWorktree` `keep`, and its
report asks the user to close this session.
