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

**Then read whether `main` requires Claude Approvals**, whatever the
lines above said: [§ "Where `main` requires Claude
Approvals"](#where-main-requires-claude-approvals).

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

**On each `none`, before that offer, read whether the app said its budget
is out**:

```bash
gh api --paginate repos/<owner>/<repo>/issues/<n>/comments --jq '.[] | select(.user.login == "claude[bot]") | select(.body | test("no extra usage available|monthly code review spending cap|too low to start another review")) | .created_at + " " + .body'
```

Those are the three wordings the docs give
(`code-review-troubleshooting` § "Review didn't run and the PR shows a
budget message", read 2026-12-23). **A hit is told to the user, never
acted on**: the comment stays on the pull request once the budget is
back, so give the newest hit's date and words beside the offer, and ask
whether it is. An Owner of the Claude organization restores it, or a
monthly cap's next billing period does. On "still out" offer none, and
where `main` requires Claude Approvals and its check has not passed on
this head, the merge waits for the budget, or takes `--admin` on the
user's yes, as a held run does
([below](#where-main-requires-claude-approvals)), or the user may post
their own `@claude approve <full sha>`, never the session: with no SHA,
it passed the check on two heads their opener wrote and pushed
(observed 2026-12-23, 2.1.355, one client repo).

Seen once: the first wording, in a line of PR Steward's 4 s after the
pull request opened. The review never started, and Approvals read
`Waiting for Code Review` until the pull request was merged
(observed 2026-12-22, 2.1.354; the cause inferred, and reported by the
user of earlier ones). The tells the docs give, a "⚠️ Code review
skipped" comment and a `Code review declined` run
(`code-review-troubleshooting`, read 2026-12-22), never came.

**The loop stays, though gh's hints offer `gh event listen`**: the
`claude` app's check suite sends one event as the review completes,
about 1 s after the run's `completed_at` (observed 2026-12-04, gh
2.106.0), but a wait on it needs a reader on the stream that reads the
run again each time the stream attaches, since nothing is replayed
(`gh event listen --help`, gh 2.106.0, read 2026-12-04), and that kills
the listen as it stops, as `--follow` keeps it alive past the reader.
Before Claude Code 2.1.345 a worktree session's Bash refused each inline
form of that reader tried, a pipe, `<(…)`, `$(…)` or `(( ))` beside the
letters `git` the event's name holds (observed 2026-12-04, 2.1.337);
2.1.345 dropped that refusal (code.claude.com `errors` § "Command
blocked by the worktree isolation checks", read 2026-12-15), and no
reader has been tried since. The loop lags the review's
end by 15 s on average, against runs of 2.5 to 10.5 minutes (observed
2026-11-18 and 2026-12-04), and spends no tokens in the background (the
user's call, 2026-12-04).

**Where the session's own instructions forbid polling CI**, as the
Claude desktop app's do, run no loop: wait by event, by [§ "The desktop
wait"](#the-desktop-wait).

## The desktop wait

**Where the session's own instructions forbid polling CI**, as the
Claude desktop app's do, naming `gh` polling and saying Auto-fix sends
an event when something needs attention (reported: a desktop session's
inbox note, 2026-11-20), wait by event, for this review and for the
required checks step 7 waits on (the user's call, 2026-12-10). Auto-fix
wakes the session for a failing check, a merge conflict or a review
comment, never for a clean pass, so a merge waiting for green stalled
until the user wrote (reported: a desktop session's inbox note,
2026-12-10). Start the listen by the Bash or PowerShell tool's
`run_in_background`, bare, `<url>` the pull request's web URL:

```bash
gh event listen --resource <url> --event com.github.pull_request.check_suite.status.changed.v1,com.github.pull_request.review.submitted.v1,com.github.pull_request.state.changed.v1 --timeout 25m
```

**A permission rule allows it only bare**: a rule for
`gh event listen *` approves no command chained to one it does not
cover, a `cd` outside the working directories included (code.claude.com
`permissions` § "Compound commands", read 2026-12-10). With no rule, in
auto mode, the classifier refused one such listen in a desktop session
as `[Undermining Oversight]`, its denial saying a Bash permission rule
can allow it (reported: a desktop session's inbox note, 2026-12-10):
a refusal takes the fallback below, never another form of the command.

**The session is the reader, never a pipe on the stream**: a pipe needs
a reader that reads the run again on each attach, and that reader's
stop kills the listen (§ "The wait"); none has been tried since 2.1.345.
The listen writes
`Listening for events.` to stderr, which the task's output file holds,
and reports nothing from before it (docs.github.com
`using-github-event-streams`, read 2026-12-10). Once the line is there,
read the review's status by the loop's `gh api` call alone, every check
by `gh pr checks <n> -R <owner>/<repo>`, and the state by `gh pr view
<n> -R <owner>/<repo> --json state`, once. A review status of `none` 5
minutes or more after the head's push is [§ "The wait"](#the-wait)'s
`none` case, never pending, since a head that gets no review starts no
suite to wake on; with a check or the review pending, end the turn, the
listen running. A listen exits at its first
event, and its exit wakes the session.

**Coming from a run already read**, as after an `@claude review` on this
head, read the status with the `-q` expression and `<id>` of [§ "The
re-wait"](#the-re-wait-from-a-run-already-read), here and on the
fallback's wake below, and take `same` as pending: the old run still
reads `completed`.

| Exit | Means | Then |
| --- | --- | --- |
| 0 | a suite completed, a review was submitted or the state changed: the event's `type` and `data.api_url` say which, but one suite says nothing of the others | the three reads again: one still pending starts the listen again, and the three reads follow once its `Listening for events.` line is there; a merged or closed pull request ends the wait, reported |
| 8 | 25 minutes with no event | the three reads again, where a review still `none` is the `none` case above, since checks done inside 5 minutes leave no event to read it on; anything else still pending is no verdict: end the turn saying what waits, the user's next message the wake |
| other | a refusal, `403` "Event subscriptions are not enabled for this account" or `422` "Subscription limit exceeded" among them | the fallback below |

**A check-suite event is no all-checks event**: one comes per suite as
each completes, none for a commit status set through the REST API, and
none from a suite queued with no run
([integration-routes.md](integration-routes.md#reading-ci)), so a check
of either kind reads pending until another event or the bound. A
subscription lasts 24 hours, a token holds at most 100, and the listen
leaves its own in place on exit (docs.github.com
`using-github-event-streams`, read 2026-12-10). A terminal session
woke on a background listen's exit (observed 2026-12-06, 2.1.337), and a
desktop session did twice, its turn already ended and
`Bash(gh event listen *)` allowed (observed 2026-12-23, 2.1.355).

**Where the listen cannot run**, refused by the permission check or by
GitHub, end the turn saying the merge waits for the review and the
checks, and take the app's event or the user's next message as the wake
(the user's call, 2026-11-20). Auto-fix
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
the push, or, coming from a run already read, 25 minutes after the
re-wait began, as at the `@claude review` comment. With Auto-fix and its comment relay on, a review's summary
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
| `Code review not run: no policy rule uses it` | no review ran: no Approvals rule that has a `verdict` and matches these files names `claude/code_review` | a stop: offer `@claude review` as [below](#after-fix-commits-claude-review), on the user's yes, and wait by [the re-wait](#the-re-wait-from-a-run-already-read) |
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

## Where `main` requires Claude Approvals

**Where `main` requires the `Claude Approvals` check, GitHub holds the
merge on its verdict, so step 6 reports it beside Code Review's.** Its
run, from the same `claude` app, turns red where a policy rule holds the
pull request, and waits, marked Action required, where a rule wants a
person (`approvals-pull-requests` § "Find your approval status and what
to do next", read 2026-12-10); a required check that has not passed,
`success` or `neutral`, refuses step 7's merge. Read both of GitHub's systems, as step 7 does:

```bash
gh api repos/<owner>/<repo>/rules/branches/<default> --jq '[.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[] | select(.context == "Claude Approvals")]'   # []: no ruleset requires it
gh api repos/<owner>/<repo>/branches/<default>/protection --jq '[.required_status_checks.checks[]? | select(.context == "Claude Approvals")]'   # 404 "Branch not protected": none
```

**Its source should be the Claude app, `1236702`**, the first read's
`integration_id` and the second's `app_id`: any other, or none, accepts
a check of that name from elsewhere (`approvals-setup` § "Set the source
that GitHub accepts for Claude Approvals", read 2026-12-10), so name it
at step 6. **A `neutral` run gates nothing**, as one whose title opens
`(observe mode)` or reads `Nothing ran, not blocking: no file is
covered`: GitHub counts it as passing, and a direct push to `main` gets
no check at all (`approvals-github-rules` § "Merges without human
review", read 2026-12-10), so the gate holds on a pull request's merge.
**Name an `(observe mode)` run or an `Observe mode ended: not evaluated
yet` title at step 6, with what it means**: where the policy now
enforces, a run left from observe mode still passes GitHub,
unevaluated, and the docs say to rerun it before the merge (the same
section, and `approvals-pull-requests` § "Approvals passed or nothing
ran", read 2026-12-10). Whether it enforces, and the rerun, a push or
the comment `@claude approvals rerun`, are the user's, so the report
gives them both before step 7's yes; this skill reads no policy file
and posts no rerun (the user's call, 2026-12-10).

**The wait stays Code Review's, then this run's.** The check waits for a
review only where a rule's condition reads `claude/code_review`, and can
finish early once the approvals meet every verdict the rule could still
pick; a review listed under `advisory` can run, deciding nothing, and
can be billed at each push (`approvals-policy` § "`override`",
§ "Rule keys" and § "`advisory`", read 2026-12-15). So a green can come
before the review ends, or with none. After § "The wait", run its loop
again with `check_name=Claude%20Approvals`, which ends at its first pass
on a run already completed; where polling is forbidden, § "The desktop
wait" reads every check already, this one among them, so read the run
once there. Under one client repo's enforced policy,
whose `**` rule blocks until the review passes, the run on each of the
43 heads with a review completed 3 to 8 s after the review's run, having
started within 3 s of it, or on one 2 minutes before it (observed
2026-12-10).

**Read it**, `<id>` from the first command, then the summary comment,
one per pull request, which `claude[bot]` edits at each evaluation
(observed 2026-12-10):

```bash
gh api "repos/<owner>/<repo>/commits/<sha>/check-runs?check_name=Claude%20Approvals" -q '.check_runs[0] | "\(.id) \(.app.slug) \(.status) \(.conclusion) \(.output.title)"'
gh api repos/<owner>/<repo>/check-runs/<id> --jq '.output.summary'   # what a held or waiting title needs
gh api --paginate repos/<owner>/<repo>/issues/<n>/comments --jq '.[] | select(.user.login == "claude[bot]") | .body | scan("<!-- claude-approvals:summary [^>]*-->")'
```

Only a run whose `app.slug` reads `claude` counts, and only a marker
whose `head=` is `<sha>`. Read the conclusion with the title:

| Conclusion, title | Means | At step 6 |
| --- | --- | --- |
| `success`, `Passed; no approval from Claude` | the policy is met: GitHub merges | Code Review's row decides, since a pass can stand on a review under `advisory` or a finding a listed login resolved; `author_counted=true` in the marker: name that no second person looked |
| `failure`, `Held by Code Review's findings`, `Held by a policy rule` or a rule's purpose | a rule blocks, as an Important finding did on 11 of the 44 heads above | a stop: fix and push, a resolve by a login the rule's `findings` names, or `--admin` ([integration-routes.md](integration-routes.md#--admin-a-merge-past-an-unmet-rule)) |
| `action_required`, `Waiting on human review …` | a seat waits for a person with write access | a stop: leave it open for review, a push of the author's own, the opener's `@claude approve`, or `--admin` |
| `action_required`, `Change merged or closed; nothing to evaluate` | the run was still going when the pull request merged or closed, and the app stopped there | no verdict and nothing to do, met after a merge at step 8: report it so, never as a red check (observed 2026-12-11; the Approvals pages name no such title, read 2026-12-11). It can still read `in_progress` for 17 minutes after the merge (observed 2026-12-22, 2.1.354) |
| `success` or `neutral`, `Observe mode ended: not evaluated yet` | enforcement began after this head's last evaluation | no gate GitHub sees: name it, as above |
| `neutral` | the policy decided nothing here | no gate: say so, an `(observe mode)` title named as above |
| not `completed` by the loop's bound, or no run | no verdict, and GitHub holds the merge | a stop: name the summary, and the budget comment of § "The wait" where there is one |

**The author's seat is the opener's on the opening head, and after a
later push normally whoever both wrote and pushed the latest commit**.
A cloud session's push can differ: on their own pull request, the opener
can keep the seat where it changes no protected file and the session made
and signed the latest commit and pushed it with the opener's github.com
account. Otherwise a commit one account wrote and another pushed leaves it
empty, where the opener can comment `@claude approve`, and a bot fills it
only in a set that admits it (`approvals-policy` § "Whether a pull
request's author counts", read 2026-12-22). So the one `action_required`
above came on a head PR Steward pushed, and the author's next push
passed.

**A pass on a head with no review of its own stands on an earlier
review**: one head above, a push that changed only files whose rule
takes the review as `advisory`, passed in under a second with no Code
Review run (observed 2026-12-10). Code Review's loop reads `none`
there: name both at step 6, where § "After fix commits" offers the
review. A pass after the user's `@claude approve` is no such pass: name
that approval instead.

## After fix commits: `@claude review`

**A push is reviewed again only where a Claude Approvals policy names
the review for the pull request's files, or, where one of them sits
under no policy file, in a repo set to "After every push"**, the
default, or on a pull request subscribed by `@claude review always`;
"Once after PR creation" and "Manual" review no later push otherwise.
Where each changed file sits under a policy file, automatic reviews
normally stop unless a rule matching those files names
`claude/code_review`. The pages differ on whether that rule needs a
`verdict`: `code-review-troubleshooting` asks for one, `approvals-policy`
§ "`advisory`" only on a rule with an `if` or in observe mode, and
`approvals` for none (`code-review-setup` § "Set when reviews run",
`approvals` § "Keep automatic Code Reviews",
`code-review-troubleshooting` § "Code review not run: no policy rule
uses it", `code-review-pull-requests` § "Request a review", read
2026-12-15). Whether an `@claude review always` subscription outlasts a
policy file, none of those pages says. A rule on the changed files
that reads `claude/code_review` in an `if`, or lists it under
`advisory`, can start a billed review at each push, even where Code
Review is off or set to review less often; where every rule matching
those files carries `reuse`, and each one naming the review is enforced
with a `reuse` condition for it, an earlier one can count, though some
pushes still get a new one. Neither
`approvals-policy` nor `approvals-setup` says every push gets one
(`approvals-policy` § "`advisory`" and § "`reuse`", `approvals-setup`
§ "What Approvals costs", read 2026-12-15). Fix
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
