# A repository with no `origin` yet

What changes when the branch lives in a repository GitHub has never
seen: no `origin` at all, and the user asking to publish it. Step 1's
`git fetch origin` is the first command to fail; read this before step
2. An `origin` that is not GitHub, a `file://` path or another host, is
not this case: it stays step 5's stop.

The route ran once end to end, in a new organization repository under a
client root (Claude Code 2.1.301, gh 2.101.0, git 2.55.0.windows.3,
2026-10-16): repo created, base and branch pushed, PR opened, CI green,
the fast-forward checked with `git merge-base --is-ancestor`, the branch
deleted on both sides. Nothing here has been re-run since, bar
§ "No credential prompt on the push", re-checked under GCM 3.1.0 on
2026-12-09 and given its pin on 2026-12-22.

## Telling it apart

```bash
git remote -v      # prints nothing
git fetch origin   # fatal: 'origin' does not appear to be a git repository; exit 128
```

Step 1's other reads of `origin` fail too, `git ls-remote` among them,
and `git rev-parse origin/main` prints its argument to stdout before
exiting 128, so a captured `<base>` reads `origin/main` instead of
coming back empty (git 2.55.0.windows.3, 2026-10-17). Hold step 1's
`origin` reads until the base is pushed (§ "Push the base, then
resume"); until then `<default>` is the local branch that push sends,
`main` here.

With no ask to publish, there is nothing to land: say so, and name this
route.

## One ask: owner, visibility, and what follows

Creating a repository is the one outward action of land's that its steps
do not already gate, so it is asked for here, before anything exists.
**Owner and visibility are the user's to name.** Ask both in one
`AskUserQuestion` that discloses what the answer licenses: creating
`<owner>/<repo>`, adding it as `origin`, and pushing local `main` to it
as the base. Then do it; step 6 still gates the branch's write to
`main`.

- **The owner can be inferred, never assumed.** The 2026-10-16 run read
  sibling repos under the same identity root,
  `git -C <sibling> remote get-url origin`, and stated the inference in
  the ask.
- **`private` is the reversible default.** `internal` needs GitHub
  Enterprise, and is untested here.

**The base push is the one write to `main` before step 6.** It puts on
the remote only what local `main` already holds; the branch's own
commits reach `main` through step 7 alone, so opening the PR and writing
`main` stay two decisions.

## Identity, against the intended owner

Step 2 runs as written, `gh api user -q .login` included, except
`git remote -v`, which has no owner to show. The owner the user named
takes its place:

```bash
gh api user/memberships/orgs/<org> -q '.role + " " + .state'
gh api orgs/<org> -q '[.plan.name, (.members_can_create_private_repositories|tostring), (.members_can_create_internal_repositories|tostring)] | join(" ")'
```

- **The membership read answers 404** where the login is "not
  affiliated with the organization": the wrong identity, or the wrong
  owner. `state` is `active` or `pending`, and `pending` is an
  invitation not yet taken; `role` is `admin`, `member` or
  `billing_manager` (docs.github.com, read 2026-10-17).
- **The organization read gives "the full details" only to an owner**,
  and the same page says nothing of what anyone else gets, so a `null`
  there is no answer rather than a `false`. The two
  `members_can_create_*` fields are the settings a non-owner's create
  depends on.
- **An owner that is the login itself** is a personal repository: the
  login and the owner compare directly, and neither read applies.
  Untested.

## Confirm the repository is absent

```bash
gh repo view <owner>/<repo>
```

An absent repository answers `Could not resolve to a Repository`, which
reads as the wrong identity first. It means absent
only once the identity reads above have passed: run it after them, never
in place of them.

**A repository that answers is present**, and may be one an earlier
run's create made before it failed, as a connection dropped after
GitHub took the request would leave (reasoned, not seen): that run
removed `origin` and stopped, by § "Add the remote, then create bare",
so this run reads as this route again. Read what it holds:

```bash
gh repo view <owner>/<repo> --json nameWithOwner,isEmpty,isArchived,viewerPermission,visibility,createdAt -q '[.nameWithOwner, (.isEmpty|tostring), (.isArchived|tostring), (.viewerPermission // "NONE"), .visibility, .createdAt] | join(" ")'
gh api repos/<owner>/<repo>/hash-algorithm -q .hash_algorithm
```

Both reads are documented (docs.github.com's GraphQL `Repository`
object and REST "Get the hash algorithm for a repository", read
2026-12-16), and both ran against a repository with commits, reading
`false false ADMIN` and `sha1`
(observed 2026-12-16, gh 2.106.1).

- **A read that fails, or a repository it cannot use**: stop, naming
  what it read. That is an error from either call, such as the 403 or
  404 the hash-algorithm endpoint documents; a `nameWithOwner` other
  than `<owner>/<repo>`, compared without regard to case, which GitHub
  ignores in names, as `gh repo view` follows a renamed
  repository's redirect; `isArchived` `true`, which refuses a push; or
  a `viewerPermission` other than `ADMIN`, `MAINTAIN` or `WRITE`, as
  another account's repository may grant this login no push. A push
  refused after `origin` is added would leave it naming a real
  repository, which a later run's step 1 no longer reads as this route.
- **Empty, its hash algorithm the local one's** (§ "Match the local
  hash algorithm"): ask in one `AskUserQuestion` whether to use it,
  naming its visibility and creation time beside the visibility the
  user named, since § "One ask: owner, visibility, and what follows"
  licensed a create, not this. On a yes, run § "Check the pin before
  anything exists", then
  `git remote add origin https://github.com/<owner>/<repo>.git` and that
  section's check of its URL, with no create, and go on to § "Push the
  base, then resume". On a no, stop, naming it as left present on GitHub.
- **Empty, another hash algorithm**: stop, naming both. Git cannot
  push between the two.
- **Not empty**: stop, naming it present with its visibility and
  creation time. It holds commits this run did not push, so using it,
  deleting it or choosing another name is the user's, outside this
  route.

## No credential prompt on the push

A prompt blocks a tool call to its timeout, so settle this before
pushing. **Pin the token and the helper, rather than work out which
account the machine's own credential settings would pick.** These lines go
first in the Bash call that pushes, in § "Push the base, then resume", and
in each later call of this landing that reaches `origin`, since every tool
call starts a fresh shell. `<login>` is the one step 2 confirmed:

```bash
export GH_TOKEN="$(gh auth token --hostname github.com --user <login>)"
[ -n "$GH_TOKEN" ] || { echo "no token for <login>: not pinned"; exit 1; }
n=${GIT_CONFIG_COUNT:-0}   # keeps any entry the environment already holds
k=credential.https://github.com.helper
export GIT_TERMINAL_PROMPT=0 GIT_CONFIG_COUNT=$((n + 2)) \
  "GIT_CONFIG_KEY_$n=$k" "GIT_CONFIG_VALUE_$n=" \
  "GIT_CONFIG_KEY_$((n + 1))=$k" "GIT_CONFIG_VALUE_$((n + 1))=!gh auth git-credential"
```

- **gh's helper is then the only one git asks for github.com**: these
  entries, read since git 2.31, override git's config files (git-config
  docs and the 2.31.0 release notes, read 2026-12-22), the empty one
  clears every helper before it, and gh's serves a `GH_TOKEN` whatever
  username is pinned. Another host, such as a Git LFS store's, keeps the
  machine's helper. Over a config naming other helpers and usernames,
  `git ls-remote` of a private repository passed
  (observed 2026-12-22, git 2.56.1.windows.2, gh 2.108.0).
- **Leave `git push` as it is written**, never `git -c … push`: a
  `Bash(git push *)` rule does not match that form, so the user's ask or
  deny rule would not see it (Claude Code docs, permissions, read
  2026-12-22).
- **Keep the guard**: an empty `GH_TOKEN` counts as none, and the helper
  would answer for gh's active account. It stops a login gh has not
  stored: where step 2's probe answered from a token already in the
  environment, `export GH_TOKEN="${GH_TOKEN:-$GITHUB_TOKEN}"` takes the
  first line's place, and otherwise ask the user to sign `<login>` in.
  `gh auth switch`, `gh auth refresh` and `gh auth setup-git` change the
  whole machine's sign-in, so they are the user's to run.
- **Give the call no short timeout**: `gh auth token` can refresh an
  expiring token, and a kill mid-refresh "can lose the credential and
  require logging in again" (gh 2.108.0's `gh auth token --help`).
- **Never print a token**: `gh auth token` runs only inside that `$(...)`,
  and what `gh auth git-credential` or `git credential fill` answers holds
  one too.

### Check the pin before anything exists

**Run this before any `git remote add origin` here**, so a stop leaves no
`origin` and no repository: the pin's first two lines, then, in the same
call:

```bash
gh auth status --active --hostname github.com || echo "sign-in check failed"   # the pinned token's login and scopes
git log --oneline -1 --full-history <default> <branch> -- ':(top).github/workflows'   # a commit: the push holds workflow files
```

- **The first must name `<login>` on its `Logged in to` line**, with no
  `sign-in check failed` after it: else stop and ask the user.
- **Where the second prints nothing, no scope is needed**, whatever the
  first shows of them.
- **Where the second prints a commit, `Token scopes` must list
  `workflow`**, which grants "the ability to add and update GitHub Actions
  workflow files" (docs.github.com, "Scopes for OAuth apps", read
  2026-12-22). gh's sign-in asks for it only where gh is git's helper, or
  the user agrees to sign git in with gh too (gh's source at v2.108.0,
  read 2026-12-22), so a Git Credential Manager user may lack it.

**Where the second prints a commit and `Token scopes` lacks `workflow`, or
no such line shows, stop and tell the user**: `<login>`'s token may not
push workflow files, and `gh auth refresh` acts on gh's active account
alone (its `--help`, gh 2.108.0), never on a token taken from the
environment. That account may be another login; this check cannot say,
since it reads the pinned token. How to add the scope is theirs, so hand
over no commands. Run the check again once they have, or go on where they
say the token can write workflow files.

**Then, right after the add, compare the URL git will push to with the one
added**, never printing it, since a rewrite can hold a token:

```bash
[ "$(git remote get-url --push origin)" = "https://github.com/<owner>/<repo>.git" ] || echo "push URL rewritten"
```

On `push URL rewritten`, a `url.<base>.insteadOf` or `pushInsteadOf` takes
the push past the pin, over SSH or with a credential of its own: run
`git remote remove origin`, stop, and ask the user.

### What the machine's own helper would do

Either helper seen here can prompt, or push as an account step 2 never
confirmed, which is what the pin avoids. Nothing below needs running.

**Git Credential Manager (GCM)**: `git credential-manager github list`
listed both accounts on 2026-10-16, and the identity root's `includeIf`
file set `credential.https://github.com.username` to the work login, so
the HTTPS push took that account unprompted. The list still runs under
GCM 3.1.0, which Git for Windows v2.56.1(2) ships. With two accounts
listed and no username, GCM asks which to use, as 2.x did, and fails where
it cannot ask: `fatal: Cannot prompt because user interactivity has been
disabled` (`GCM_INTERACTIVE=never`, 2026-12-09). Pinned to the other
account, it serves that one: a private repository answered
`remote: Repository not found.` (observed 2026-12-22, GCM 3.1.0).

**gh's helper**, likelier on a machine since gh 2.108.0: a browser
sign-in gets an expiring token by default, which works for git over HTTPS
only with gh as the helper, and that sign-in asks to set it up
(docs.github.com, "Authenticating with GitHub CLI", read 2026-12-22). With
no `GH_TOKEN` or `GITHUB_TOKEN` in its environment, it answers for gh's
active account alone. With two accounts signed in
(observed 2026-12-22, gh 2.108.0):

| Username pinned | What the helper gives git |
| --- | --- |
| the active account | that account, unprompted |
| another signed-in account | nothing, so git asks for a password, or fails where it cannot ask: `fatal: could not read Password for 'https://<login>@github.com': terminal prompts disabled` |
| none | the active account, silently, whoever owns the repository |

## Match the local hash algorithm

Git cannot push between repositories of different hash algorithms, so
read the local repository's before creating, and gh's version:

```bash
git rev-parse --show-object-format   # sha1 or sha256
gh --version                         # gh version <x.y.z> (<date>)
```

`sha1` takes the `gh repo create` line below as it stands. `sha256`
adds `--hash-algorithm sha256` to it on gh 2.107.0 or later
(docs.github.com, "About repositories" § "About SHA-256 repositories",
in public preview, and gh's v2.107.0 release notes, read 2026-12-16).
An older gh has no such option, so there `sha256` replaces that line,
and only that one, with a REST create:

```bash
gh api -X POST orgs/<org>/repos -f name=<repo> -f hash_algorithm=sha256 -F private=true -f description="<one line>"
```

A personal owner takes `user/repos` in place of `orgs/<org>/repos`,
which creates for whichever account the call acts as. Keep `private`:
left out, it is `false`, a public repository; `-F` sends it as a boolean
(docs.github.com's REST reference for both endpoints and `gh api --help`
at 2.104.0, read 2026-12-05).

## Add the remote, then create bare

Run these once § "Check the pin before anything exists" has passed:

```bash
git remote add origin https://github.com/<owner>/<repo>.git
[ "$(git remote get-url --push origin)" = "https://github.com/<owner>/<repo>.git" ] || echo "push URL rewritten"   # printed: stop, by that section
gh repo create <owner>/<repo> --private --description "<one line>"
```

**Run the create as a call of its own, after the remote's**, and on any
failure of the create, `gh repo create` or the SHA-256 REST create
above alike, run `git remote remove origin`, report the create's error
and stop, bar the guard's refusal that § "The SHA-256 create under an
exempt root" hands to the user.

No `--source` and no `--push`: creating stays with `gh`, as the login
step 2 confirmed, from the shell that was probed, and pushing stays with
git, as that login by the pin above, where step 3 keeps its usual control.

**The remote goes first** because under an `exempt:` root of the
identity denylist, `identity-guard` takes the folder's own repo from
`origin`, and with none it refused the create as a write to another
repo, advising a `--repo` flag `gh repo create` does not take; with the
remote added, the same create passed (observed 2026-12-11, 2.1.345, a
work folder). The guard reads `origin` from git's config as a call
starts, so an add chained before the create in one call is unseen. A
create that fails leaves an `origin` naming nothing, which § "Telling
it apart", and so a later run's step 1, no longer reads as this route:
so it is removed in the same run, before anything else reads `origin`.

## The SHA-256 create under an exempt root

**Under an `exempt:` root the guard may refuse the REST create, and
that refusal hands it to the user.** Its endpoint, `orgs/<org>/repos`
or `user/repos`, names no repository, so `identity-guard` reads it as a
write elsewhere whatever `origin` holds, and refuses it where its text
holds a listed term, as the organization's name is under that
organization's root: "this write may reach another repo: a gh api
endpoint that names no repo" (reasoned from the hook's code,
2026-12-16, never run). Adding the remote first cannot help it, and the
refusal's advice, a `repos/<owner>/<repo>/...` path, fits no create.
The `--hash-algorithm` create of gh 2.107.0 or later names
`<owner>/<repo>`, so by the same reading it passes as the SHA-1 create
did: it is the route where gh has it, not a rewording, and upgrading gh
is the user's other way on. **Never otherwise reword the call to get
past the guard**: the user's run is the route.

On that refusal, remove `origin` as for any failure, then hand the user
the same `gh api` line to run in a terminal of their own from this
folder, where no hook reads it, and ask by `AskUserQuestion` whether it
ran. On a no, report and stop, `origin` already gone. On their yes,
run the two reads of § "Confirm the repository is absent" for a
present repository, and stop as its bullets do on a failed read, a
repository this login cannot use, another hash algorithm or one not
empty: their terminal's `gh` may act as another account than step 2
confirmed, so the repository may be absent, as `user/repos` creates
for whichever account acts, or grant this login no push, and a retyped
line can drop the hash field, which never changes after the create.
**Skip its ask**: the user's yes here licenses this repository. Stop
too on a `visibility` other than the one asked, compared without case,
as gh prints it in capitals. Each stop is named in the report.
Otherwise add the remote, then push the base, below:

```bash
git remote add origin https://github.com/<owner>/<repo>.git
[ "$(git remote get-url --push origin)" = "https://github.com/<owner>/<repo>.git" ] || echo "push URL rewritten"   # printed: stop, as before
```

## Push the base, then resume

**The pin of § "No credential prompt on the push" goes first in this
call**, and in each later one that reaches `origin`:

```bash
git push -u origin <default>
```

Then run step 1's `origin` reads, now that `origin/<default>` exists,
`git ls-remote`, `<base>` and the merge count among them, and land
resumes at step 3, which pushes the branch. The base goes first because
a PR needs its base on the remote: reasoned, not tested, since
base-first never met the failure.

## A new repository starts unprotected

The 2026-10-16 run read rulesets `[]`, `.protected` `false` and
`delete_branch_on_merge` `false`. So step 7 took its first row, the
default fast-forward, and step 9 deleted the remote branch itself; the
PR's run was the repo's first CI run. Read them as step 7 says
rather than carry these over: an organization's ruleset can target every
repository, a new one included.

## Not checked

- A PR opened before its base is pushed.
- A push with the credential pin, the pin with an expiring token, and the
  refusal of workflow files without the `workflow` scope: on 2026-12-22
  `git ls-remote` of a private repository was what ran, and both sign-ins
  held non-expiring tokens with that scope.
- The `internal` visibility, and a personal owner.
- The `sha256` create by either route, the REST create's hand-off
  under an `exempt:` root, and a push to the repository it makes:
  written from the docs and the hook's code, never run.
- A repository present on a rerun, empty or not: its reads ran only
  against one with commits, and a create that failed after GitHub made
  the repository was never seen.
