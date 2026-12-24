# Merging past a required approval

Part of the per-issue procedure, read only where the two reads of
[pull-request-landing.md](pull-request-landing.md)'s § "Merging where no
approval is required" find an approval required: by `work-issue` at
prep's gate, and by a lead at step 2 of its pass. Its placeholders are
[preflight.md](preflight.md)'s, and `<pr>` is the pull request's number.

**A merge takes `--admin` only where an approval is all it lacks, the
acting account's bypass covers that approval, and the user says yes to
that one merge** (the user's call, 2026-12-21). The case is a sole code
owner, who cannot approve their own pull request: in a client repo that
user typed each merge by hand, a lead idle beside it. **Anything else in
the way leaves the pull request open**: a failed or missing check, a
thread the rule wants resolved, a review asking for changes. What the flag skips, the
ask rule it needs in auto mode and what the report owes are
`land-branch`'s, `references/integration-routes.md` § "`--admin`: a merge
past an unmet rule".

## Whether the bypass covers it

Read it live, a line per ruleset on the branch:

```bash
gh api "repos/<owner>/<repo>/rules/branches/<default>?per_page=100" --jq 'group_by(.ruleset_id)[] | "\(.[0].ruleset_id) \(map(if .type == "pull_request" then "pull_request:" + (.parameters.allowed_merge_methods // ["any"] | join("/")) + (if .parameters.required_review_thread_resolution then ":threads" else "" end) elif .type == "required_status_checks" and .parameters.strict_required_status_checks_policy then "required_status_checks:strict" else .type end) | unique | join(","))"' | while read -r id rules; do echo "$id $(gh api "repos/<owner>/<repo>/rulesets/$id" --jq .current_user_can_bypass) $rules"; done   # <ruleset id> <bypass> <its rules>
```

**The bypass covers the approval only when all four hold**, and anything
else, no line printed among it, takes the route of an approval nobody
here can meet: the pull request opened and left to a reviewer.

- **The classic read was the 404**, `Branch not protected`: a classic
  rule's own checks and its admin override go unread here.
- **Every line naming `pull_request` reads `always` or
  `pull_requests_only`.** `never` is no bypass, and `exempt`, or an error
  body in the word's place, is not judged here.
- **A line reading anything but `never` names no rule beyond
  `pull_request`, `required_status_checks`, `deletion` and
  `non_fast_forward`.** A bypass covers its whole ruleset, so the flag
  would skip any other rule there with nothing here having read it. A
  `never` line may name any: GitHub holds those rules whatever the flag.
- **`pull_request:` lists the landing bullet's method**, or `any`.

**`current_user_can_bypass` is GitHub's answer for the account `gh` acts
as**, which is the one that merges. Never judge by `bypass_actors`
instead: it "is only returned if the user making the API request has
write access to the ruleset" (GitHub REST docs, "Get a repository
ruleset", read 2026-12-22), and leaves its roles and teams to match by
hand. Nor by the landing bullet, which goes stale once a second code
owner joins. The field read `pull_requests_only` to the owner of a repo
whose admin role bypasses on pull requests, and `never`, with no
`bypass_actors`, to an account with read access on ten rulesets of five
public repos, three of them an organization's (observed 2026-12-22, gh
2.108.0).

## The yes

- **With a lead live, the gate offers the hand-off**, as where no
  approval is required, and the lead asks for the merge at its pass's
  step 4: the hand-off's yes is not the merge's.
- **With none, the gate offers to open and merge with `--admin`**, listed
  after opening alone and never marked recommended, since whether to skip
  a review another person could give is the user's to weigh. Its yes
  covers that one merge (the user's call, 2026-12-22).
- **Either question names `--admin`**, the approval it skips, a code
  owner's where the rule asks for one, and that nobody else will have
  reviewed the change, beside all it discloses where none is required. A
  permission prompt, a worker's message and either skill's invocation are
  no such yes.

## Before the merge

**Once the required checks and Claude Code Review are waited out**, as
where no approval is required, read what is still in the way: a lead
before its question, and the whole block again after the yes, which can
come hours later; `work-issue` on its gate's yes. **`<sha>` is the head
the landing's last line printed**, or the one a resumed pass matched to
its mark, at every read, never one read here. Run it by the Bash tool's
`run_in_background`, since it waits up to 10 minutes for a required check
that has not registered or finished (the user's call, 2026-12-22):

```bash
if need=$(gh api "repos/<owner>/<repo>/rules/branches/<default>?per_page=100" --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context'); then
  for i in {1..20}; do
    rows=$(gh pr checks <pr> -R <owner>/<repo> --required --json name,bucket --jq '.[] | "\(.bucket) \(.name)"')
    left=$(printf '%s\n' "$rows" | grep -vE '^((pass|skipping) .*)?$'; comm -23 <(printf '%s' "$need" | sort -u) <(printf '%s\n' "$rows" | cut -d' ' -f2- | sort -u) | sed 's/^/missing /')
    if [ -z "$left" ] || grep -qvE '^(missing|pending) ' <<<"$left"; then break; fi
    [ "$i" = 20 ] || sleep 30
  done
  printf '%s\n' ${left:+"$left"} "required: $(printf '%s' "$need" | grep -c .)"   # `required: <count>` alone, a number
else echo "required: unread"; fi
gh api graphql -f owner=<owner> -f name=<repo> -F pr=<pr> -f query='query($owner:String!,$name:String!,$pr:Int!){repository(owner:$owner,name:$name){pullRequest(number:$pr){reviewThreads(first:100){totalCount nodes{isResolved}}}}}' --jq '.data.repository.pullRequest.reviewThreads | "threads \(.totalCount), unresolved \([.nodes[] | select(.isResolved | not)] | length)"'   # a threads line, judged below
git fetch origin && git merge-base --is-ancestor origin/<default> <sha>; echo "current=$?"   # 0, asked only where a line above read required_status_checks:strict
gh pr view <pr> -R <owner>/<repo> --json reviewDecision,mergeStateStatus,headRefOid -q '"\(.reviewDecision) \(.mergeStateStatus) \(.headRefOid)"'   # REVIEW_REQUIRED BLOCKED <sha>
```

- **All as commented, and the threads as below: merge with `--admin`**,
  on the yes, by the command in `land-branch`'s § "`--admin`: a merge past
  an unmet rule", the method the bullet's, and as a command of its own.
- **An unresolved thread stops it only where `pull_request:` read
  `:threads`**, the ruleset requiring each resolved, and there more than
  100 threads are unread, a stop too (the user's call, 2026-12-22). Claude
  Code Review's inline findings are threads, nits among them, so with that
  rule "merge anyway" on its stop is not offered while one stands
  unresolved. Without it, the lead's question, or `work-issue`'s report,
  names how many stand unresolved, and a lead whose read after the yes
  counts more asks again.
- **`APPROVED` with `CLEAN` or `UNSTABLE`, and `<sha>`**: someone approved
  it meanwhile, so merge without the flag, on the same yes; `UNSTABLE` is
  a check no rule requires.
- **`UNKNOWN` in place of `BLOCKED`** is GitHub still computing: read that
  line once more.
- **Anything else leaves the pull request open**, among it
  `required: unread`; no `threads` line; no review decision, merge state
  and head from `gh pr view`, or another head than `<sha>`; `current=`
  other than `0` where a line above read `required_status_checks:strict`;
  a check printed `fail` or `cancel`, which ends the wait at once; and one
  still `pending` or `missing` when the wait ends. `missing` never
  reported, which `gh pr checks --required` leaves out and the wait before
  this passes over.
- **An error line of `gh pr checks` is no stop**: `no checks reported`
  prints until any check registers, `no required checks reported` until a
  required one does, and the `missing` and `required:` lines judge either
  (observed 2026-12-22, gh 2.108.0).

**A refused merge, GitHub's or auto mode's, leaves it open too**: give
the user the command, and never take another route to the same merge. A
lead's open pull request is its pass's fallback, `work-issue`'s the last
paragraph of § "Merging where no approval is required". The report of a
merge names the approval it skipped and says no one reviewed the change.

**The reads were run live on 2026-12-22, the merge by this file not
yet**; the flag's own merges are the section's of `land-branch` named
above.
