# The review as the pull request's artifact

**Once step 5 has opened the pull request, publish what step 3 found
to its Artifacts tab, and again after each push of new commits this
skill makes to its branch**: one Markdown artifact named
`land-branch-evidence`, pinned to the head it describes. **Only where
this skill runs its own steps 3 to 6**: where another procedure runs
some of its steps for a landing of its own, such as step 2 and step 5,
publish nothing, and say so in that procedure's report, since its
review is not step 3's and no step 6 runs to report a refusal. The
body says why the change exists; the artifact says what was checked,
finding by finding, for a reviewer or a later session to read beside
the diff. An artifact is a Markdown or HTML document attached to a
pull request, in public preview, which each account enables under
Feature preview (docs.github.com, *Pull request artifacts*, read
2026-12-16).

**A refused publish is reported, never a stop**: step 6 names its
status and message, and the landing goes on, since the review it
carries is already in step 6's report. An account without the preview,
a repo it cannot write to and a throttle each refuse alike. An
organization's repo is no exception: the account's preview and its
write access decide, as anywhere else.

## Through step 2's `gh`, by its REST route

**Publish with `gh api`, through the `gh` step 2 confirmed**, never
the `gh pr-artifact` extension: it acts as the keyring's active
account, whatever a folder-scoped wrapper resolves, so on a machine
whose active account is another it publishes as that account, silently,
which is step 2's failure (observed 2026-12-16, gh 2.106.1 with
`gh-pr-artifact` v0.5.1). `gh api` needs nothing installed, and the
write goes out under the login step 2 compared with the owner.

```bash
git rev-parse <branch>                                 # <head>: the tip this session pushed
git ls-remote --exit-code origin refs/heads/<branch>   # must print <head>
gh api -X PUT "repos/<owner>/<repo>/pulls/<n>/artifacts/land-branch-evidence" -F "body=@<scratchpad>/land-branch-evidence.md" -f commit_oid=<head> -q '[.number, .creator.login, .commit_oid] | @tsv'
```

**`<head>` is the tip this session pushed, read locally**, never the
pull request's `headRefOid`, which names whatever reached the branch
last, a head someone else pushed included. **Where `origin` holds
another SHA, publish nothing, and say at step 6 which side moved**:
`git merge-base --is-ancestor <origin's SHA> <head>` exits 0 where a
local commit waits for its push, whose publish follows that push;
anything else, `fatal: Not a valid commit name` and exit 128 for a SHA
this clone lacks included (observed 2026-12-16, git 2.56.1), means
someone pushed since, such as an auto-fix, and the artifact would
describe a head this session never read. **Where `ls-remote` exits
2, the branch is gone** (`git ls-remote -h`, read 2026-12-16): publish
nothing, and say so at step 6. **Any other non-zero exit is a failed
read**, 128 for an unreachable remote (observed 2026-12-16, git
2.56.1): publish nothing, and report it at step 6.

**The `PUT` creates the caller's artifact of that name or adds a
version to it**, Markdown where no `type` is given, and only the
caller's: another account's artifact of the same name is never touched
(docs.github.com, *REST API endpoints for pull request artifacts*, read
2026-12-16). Run as above, on a merged pull request, it printed the
number, the login and the head, the body's emoji arrived intact, and a
second `PUT` of the same body and commit added no version (observed
2026-12-16, gh 2.106.1). The line it prints must read the number, step
2's login and `<head>`: any other login is step 2's failure, so stop
and report it. A `429` asks for a retry after the delay it names: retry
once; any other non-2xx status is the refusal above.

**A cloud session, `CLAUDE_CODE_REMOTE=true`, runs no `gh`** (step 2),
and the GitHub MCP Server's artifact tools are off unless its
`pull_request_artifacts` feature is on (docs.github.com, *Pull request
artifacts*, read 2026-12-16): publish nothing there, and say so at
step 6.

## Republish after every push

**Each version this skill writes is pinned to `<head>`, and the default
list shows only the versions pinned to the pull request's current
head**, so a push drops the artifact from it, where the web page keeps
it marked `Outdated` (docs.github.com, *REST API endpoints for pull
request artifacts*, read 2026-12-16; observed 2026-12-16, gh 2.106.1).
So after each push this skill makes to the branch once the pull
request is open, step 7's correction or a fix the user asked for at
step 6, publish again under the same name, pinned to the new head,
with its unreviewed commits as § "What it holds" lists them. A push
someone else makes leaves the artifact outdated, which is true of it
until this skill's next push.

## What it holds

Only what this session ran or read, never CI's conclusions, which the
Checks tab already shows, and nothing a pull request body must not
hold: no secret, no path outside the repo. Write it to the scratchpad
with Write:

````markdown
## Head `<head>`

### Reviews

- <one line per review this session ran that read its target, each review-code's count line, or /code-review at high and its Important, Pre-existing, Nit and unmarked (critical) tally; with none, the one line "none">

### Commits

- `<short sha>` `<subject>`: reviewed<, except `<paths>`, read by <another reviewer, or none>>
- `<short sha>` `<subject>`: **unreviewed**

### Findings

- 🟡 `path:line`: <summary>. **Fixed** in `<sha>`.
- **Left**: <n> 🔴, <n> 🟡, <n> 🟢.
- **Filed**: <n> 🔴, <n> 🟡, <n> 🟢.

Unchecked: <n>.

<on a private repo alone, in place of the two counts and the Unchecked count:>

- 🟢 `path:line`: <summary>. **Left**: <its reason>.
- 🟡 `path:line`: <summary>. **Filed**: <issue URL>.

Unchecked: <each line, or "none">.

### Run here

- `<command>`: exit <code>, <its summary line>

### Not verified

- <each claim believed but unmeasured, as the pull request body names it>
````

**The commits are every one the branch adds over `<default>`**, after
`git fetch origin`, so none `main` gained is listed as the branch's,
and a commit merged in from elsewhere, such as PR Steward's, is:

```bash
git log --no-decorate --format='%h %s' origin/<default>..<head>
```

Each subject goes in a code span, so a peer's `@name` or `<tag>` is
shown, never rendered.

**Mark a commit reviewed only where a review this session ran read
its patch. Every other commit reads unreviewed, a commit in doubt
included**: one made after every review that could have read it, a
peer's and a merged-in one, whatever a review's target held, one a fix
review skipped, as `review-code`'s `references/choosing-fixes.md` § 4
skips a Markdown-only range's, and step 4's and step 7's corrections,
which `commit-changes` never reviews on a branch. **A commit with a
file the review's paths left out reads `reviewed, except <paths>`**,
such as a language the review does not name, or files another reviewer
took, naming who read them, if anyone did; **one none of whose files a
review read reads unreviewed**. A review that failed to read its
target, or whose findings never came back, read nothing: it gets no
line, and its commits read unreviewed. An unreviewed commit is never a
clean one (step 3).

**Each finding takes its fate from `review-code`'s
`references/choosing-fixes.md` § "The report"**: fixed by the commit's
SHA, filed by the issue's URL, or left with its reason. A critical
finding the user chose to land with is left, with their word as its
reason.

**On a repo that is not private, only a fixed finding keeps its
`path:line` and summary**, its fix being in the pull request's diff
already. **Every finding left or filed goes in as a count by severity,
whatever its kind**, in its reviewer's own marks, with no `path:line`,
summary, reason or issue URL: the artifact sits beside the diff, and
would point any reader at an unfixed hole, and `review-code` marks a
finding's severity, never whether it is one. The `Unchecked:` lines go
in as their count too, since one can name an unsettled finding's
`file:line`. Anything but `PRIVATE` from
`gh repo view <owner>/<repo> --json visibility -q .visibility` reads
as not private: `INTERNAL`, and an empty or failed read. A private
repo's artifact holds every finding and every `Unchecked:` line whole.
