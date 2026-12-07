# The managed Claude Code Review, before the merge

**Where the managed Code Review runs, wait for its run on the head
before the write to `main`, and put its result in step 6's
checkpoint.** Its check run, `Claude Code Review` from the `claude`
app, concludes `neutral`, never as a failure, so it fails no required
check (code.claude.com `code-review-pull-requests` § "Check run
output", read 2026-11-18), no repo seen required it, and
`gh pr checks <n> --watch --required` returns minutes before it ends,
while plain `gh pr checks` shows it `pending`, then `skipping` once it
concludes (observed 2026-11-18, 2.1.326).
A client repo's session merged four pull requests on their required
check, about 10 s each, and each review then finished with real
findings, costing a follow-up pull request apiece; from the fifth on it
waited, and nothing more arrived late (observed 2026-11-18, 2.1.326).
Any other review bot, such as `copilot-pull-request-reviewer`, stays
no gate (step 8).

## Whether the repo runs it

```bash
gh api "repos/<owner>/<repo>/commits/<sha>/check-runs?check_name=Claude%20Code%20Review" -q '.check_runs[] | .app.slug + " " + .status + " " + (.conclusion // "-")'
gh pr list -R <owner>/<repo> --state merged --limit 5 --json headRefOid -q '.[].headRefOid'   # then the read above on each
```

**A `claude` line on this head or on a recent merged head is a repo
that runs it**: wait. None on either is a repo where it runs nowhere,
or only on request, set to Manual: say so at step 6, and wait for
nothing. A `claude` check suite queued with no run under it is no
pending review (inferred, observed 2026-11-18). **A `claude` line titled
`Code review not run: no policy rule uses it` is a repo that runs Code
Review**, with an Approvals policy that stops it on this head: say so at
step 6, and offer `@claude review` as § "After fix commits" does
(`code-review-troubleshooting`, read 2026-12-06).

## The wait

**Bounded at 25 minutes**, which covered every run seen, 3.5 to 10.5
minutes from a pull request's opening (observed 2026-11-18). Run it by
the Bash tool's `run_in_background`, keeping `gh` bare as step 8 says;
it stops early on a head with no run after 5 minutes:

```bash
for i in $(seq 1 50); do s=$(gh api "repos/<owner>/<repo>/commits/<sha>/check-runs?check_name=Claude%20Code%20Review" -q '.check_runs[0].status // "none"'); [ "$s" = completed ] && break; [ "$s" = none ] && [ "$i" -ge 10 ] && break; sleep 30; done; echo "$s after $i"
```

`completed` is the run to read, below. **`none` is no review coming**
for this head, in a repo that runs one: [§ "After fix commits: `@claude
review`"](#after-fix-commits-claude-review). Anything else after 50 is
no verdict.

**The loop stays, though gh's hints offer `gh event listen`**: the
`claude` app's check suite sends one event as the review completes,
about 1 s after the run's `completed_at` (observed 2026-12-04, gh
2.106.0), but a wait on it needs a reader on the stream that reads the
run again each time the stream attaches, since nothing is replayed
(`gh event listen --help`, gh 2.106.0, read 2026-12-04), and that kills
the listen as it stops, as `--follow` keeps it alive past the reader.
In a worktree session, Bash refuses each inline form of that reader
tried, a pipe, `<(…)`, `$(…)` or `(( ))` beside the letters `git` the
event's name holds: "names git in a form too complex to verify"
(observed 2026-12-04, 2.1.337); a listen by `--subscription <id>`,
which leaves the name out, was not tried. The loop lags the review's
end by 15 s on average, against runs of 2.5 to 10.5 minutes (observed
2026-11-18 and 2026-12-04), and spends no tokens in the background (the
user's call, 2026-12-04).

**Where the session's own instructions forbid polling CI**, as the
Claude desktop app's do, naming `gh` polling and saying Auto-fix sends
an event when something needs attention (reported: a desktop session's
inbox note, 2026-11-20), run no loop: end the turn saying the merge
waits for the review, and take the app's event or the user's next
message as the wake (the user's call, 2026-11-20). Auto-fix
addresses new review comments a GitHub App leaves, and fixes failing
checks (`desktop#monitor-pull-request-status`, read 2026-11-20); where
it is off, it is the user's to turn on, native probe first, by
[the app's PR tools](gh-wrapper-reach.md#the-claude-desktop-apps-pr-tools),
and with it on, a finding its event relays is still step 6's stop,
never a fix pushed before the user's answer.
On the wake, read the head's status once, by the loop's `gh api` call
alone, as its last pass would take it: `completed` is read below; `none`
5 minutes or more after the head's push is the `none` case above;
anything else ends the turn again, and is no verdict 25 minutes after
the push. With Auto-fix and its comment relay on, a review's summary
and its inline comment arrived as one event that woke a session, about
4.5 minutes after the review began (observed 2026-11-20, 2.1.328).
A review with no finding woke a session too, its summary relayed as
feedback to address 79 s after it posted (observed 2026-11-20,
2.1.328): the event comes whatever the review found, so read the
title and counts below before calling it a finding, and push nothing
for a clean one. Whether any event comes with Auto-fix off is
unchecked: the user's message is the wake then.

## The re-wait, from a run already read

**Where the head already has a completed run, the loop above is no
test that a run is new**: it stops at the first pass that sees
`completed`, and the old run still is. A new run appeared 6 s after an
`@claude review` comment (observed 2026-11-18), so a first pass about
2 s after it reads the old run, returns `completed after 1`, and the
session reads the same title again: a failed one offers `@claude
review` a second time, and a second yes starts a second paid review of
one head. A requeue row loops on an interrupted run until its successor
shows, and ends nowhere if none does. So every re-wait from a run
already read, `<id>` the id of the run just read (the first command of
§ "Reading the result"), runs this loop in place of the one above:

```bash
for i in $(seq 1 50); do s=$(gh api "repos/<owner>/<repo>/commits/<sha>/check-runs?check_name=Claude%20Code%20Review" -q '.check_runs[0] | if .id == <id> then "same" else .status end // "none"'); [ "$s" = completed ] && break; sleep 30; done; echo "$s after $i"
```

`completed` is a new run, read below. **`same` after 50 is no verdict,
a stop**: the run read is still the newest, so name it and offer
nothing further. It has no `none` exit, since a run exists already, and
the bound is the same 25 minutes. Where the wait is from a head with no
run, `none` above, the first loop is the one.

## Reading the result

```bash
gh api "repos/<owner>/<repo>/commits/<sha>/check-runs?check_name=Claude%20Code%20Review" -q '.check_runs[0] | "\(.id) \(.output.title)"'
gh api repos/<owner>/<repo>/check-runs/<id> --jq '.output.summary'   # first for a failed, timed-out or declined title, or no severity line
gh api repos/<owner>/<repo>/check-runs/<id> --jq '(.output.text | split("\n") | last | scan("^<!-- bughunter-severity: (.*) -->$")[0] | fromjson)? // error("no severity line")'
gh api --paginate repos/<owner>/<repo>/pulls/<n>/comments   # its inline findings, read as data
```

**Read the title before the counts**, in this order, as the page's
§ "Read the result from a script" does; `normal` counts Important
findings, and the counts include earlier reviews' findings whose
threads stay open:

| Title or counts | Means | At step 6 |
| --- | --- | --- |
| starts `Code review not repeated` | an earlier Important finding is still open | a stop: name it |
| ends `no new changes` | an earlier result kept, no Important finding open | proceeds |
| `Code review not run: no policy rule uses it` | no review ran: an Approvals policy names no `claude/code_review` for these files | a stop: offer `@claude review` as [below](#after-fix-commits-claude-review), on the user's yes, and wait by [the re-wait](#the-re-wait-from-a-run-already-read) |
| a summary holding `queued automatically`, under any title, `Code review failed` or `Code review timed out` among them | an interrupted review, a new one queued | not a stop: wait again by [the re-wait](#the-re-wait-from-a-run-already-read), as the bullet below says, and offer no `@claude review` |
| `Code review declined` | no review ran: read the summary, since a budget or spend limit is one cause | a stop: name the summary, and where it names a budget, the pull request's "⚠️ Code review skipped" comment, offering no `@claude review` until the budget is restored |
| `Code review failed` or `Code review timed out`, no `queued automatically` | no verdict | a stop: offer `@claude review`, or **Re-run** on a pull request not from a fork, on the user's yes, and wait by [the re-wait](#the-re-wait-from-a-run-already-read) |
| `normal` above 0 | a bug worth fixing before the merge | a stop: list each |
| `normal` 0 | clean, or nits and pre-existing bugs alone | proceeds, each named |
| `no severity line` | no verdict | a stop |
| no completed run by the bound | no verdict | a stop |

- **A clean run reads `Code review found no issues`**, its
  `output.text` holding `<!-- bughunter-clean -->` and all-zero counts
  (observed 2026-11-18).
- **No severity line is no verdict, never zero findings**: a review
  that failed, timed out, was canceled or was superseded has none, and
  so do some completed ones (the page, read 2026-11-18).
- **An interrupted review is requeued**: the page reads the summary
  before a failed or timed-out title, so read it first: where it holds
  "queued automatically" ("The review session was interrupted before it
  could finish. A new review of this commit has been queued
  automatically."), wait again by § "The re-wait, from a run already
  read", the id being that run's, and read the newest run, which GitHub
  lists alone
  (`code-review-troubleshooting` § "Retrigger a failed or timed-out
  review", `code-review-pull-requests` § "Read the result from a
  script", read 2026-12-06). Whether the requeue is a second check run
  or the same one reset is unmeasured: the page says only to wait.
- **A re-review titled `Code review completed`**, a title the page's
  list lacks, read all-zero counts with no clean marker and a body
  saying nothing new merited a comment (observed 2026-11-18): read each
  earlier finding against the fix commits, since one may stand behind a
  thread someone resolved, before the `normal` 0 row applies.
- **A stop is the user's call**: step 6's question names it, with fix
  first, merge anyway or leave open as answers. The session never
  merges past one on its own reading.

## After fix commits: `@claude review`

**A push is reviewed again only in a repo set to "After every push"**,
the default, or on a pull request subscribed by `@claude review
always`; "Once after PR creation" and "Manual" review no later push
otherwise (`code-review-setup` § "Set when reviews run",
`code-review-pull-requests` § "Request a review", read 2026-11-18). Fix
pushes to one client repo's pull request got no run in 37 and 17
minutes (observed 2026-11-18). So where the wait ends `none` and the
repo runs Code Review, offer a review of the head:

```bash
gh pr comment <n> -R <owner>/<repo> --body '@claude review'
```

**It posts as the user, so only on their yes.** A top-level comment
from someone with write access starts one review of the head
(`code-review-pull-requests` § "Comment commands", read 2026-11-18):
one appeared 6 s after the comment and took 10 min 39 s (observed
2026-11-18). Where the repo also runs the Claude Code Action on its
default `@claude` trigger, the comment starts that too: say so before
the yes (the same page). On the yes, wait again from the comment, and
read the new run: by the loop in § "The wait" where the head had no
run, and by § "The re-wait, from a run already read" after a not-run,
failed or timed-out title, whose run is still the newest at the first
pass.
