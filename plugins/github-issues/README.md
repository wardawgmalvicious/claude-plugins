# github-issues

Works a repository's backlog as issues on a GitHub Projects board, each
issue a brief for one session: file it, move its card, or work it from
the claim to the branch landed.

| Skill | Run it as | Does |
| --- | --- | --- |
| `file-issue` | `/github-issues:file-issue`, or ask to file an issue | drafts each item as a brief, searches open and closed issues for its subject, and files it with its card's fields, labels and links on one yes |
| `update-issue` | `/github-issues:update-issue <n> defer`, typed only | defers, reopens, drops or reprioritizes a card, or adds or removes its blocked-by links, without working it, commenting the why first |
| `work-issue` | `/github-issues:work-issue [<n>]`, typed only | claims the card, works the issue in a worktree, commits with `Closes #<n>`, reviews the range, then lands it as the repo's instructions say |
| `report-backlog` | `/github-issues:report-backlog [<category>]`, typed only | reads the board, worktrees and live sessions and lists what is pending, grouped by where each item can be done, with the command for each and at most three picks; runs nothing |
| `order-issues` | `/github-issues:order-issues <n> ...`, typed only | orders every open issue of a set, a parent's sub-issues included, for work: decisions ahead of the work they free, blocked and deferred ones at their place, by native links, dependencies a body states in prose, shared files and links one hop outside the set; names the lanes that can run at once and the `lead-sessions` line for what can run now; runs nothing |
| `lead-sessions` | `/github-issues:lead-sessions [#<n> ...]`, typed only | stays in the main checkout and lands every branch handed to it; given issues, runs them, their blockers or a parent's sub-issues as one chain, up to four headless `claude -p` workers at once, one launch table's yes first |
| `group-issues` | `/github-issues:group-issues [<n> ...]`, typed only | groups the board's standalone open issues, or splits a parent's sub-issues, by a shared Reopen-when, then where the work runs, then subject, proposing every move in one table for one yes |
| `audit-issues` | `/github-issues:audit-issues [<n> ...]`, typed only | sweeps the board for cards that need a move: a parent with every sub-issue closed, a Deferred card whose trigger is past, met, missing or unfireable, a claim no session here holds, a card with no Status or Priority, a `needs:*` label naming the wrong party; proposes every move in one table for one yes, then makes each with its comment first, re-reading the card right before its write |

To install it:

```bash
claude plugin install github-issues@<marketplace>
```

It brings the `toolchain` plugin with it, for `jq` and `uv`, and to
check that `gh` is installed and signed in.

**On Windows it needs Git for Windows.** Each of its hooks starts as
`sh`, and where Claude Code finds no Git Bash it runs a hook in
PowerShell instead, where `sh` is not found. Every hook then fails under
a `hook error` notice: the three `PreToolUse` hooks below let their
calls through unchecked, as their entries set `"onFailure": "continue"`,
and the session hooks do nothing. Install Git for Windows, or set
`CLAUDE_CODE_GIT_BASH_PATH` where it is installed but not found, then
start a new session (hooks docs, "Failed hooks on Windows without Git
Bash", read 2026-11-30).

## What the repository needs

- **A board carrying the contract the skills read**: its Status,
  Priority, Work model, Work effort and Reopen-when fields, and its
  `needs:*` labels. The `provision-board` skill, in the `github` plugin,
  makes one and links it to the repository. Every skill stops on a
  repository with no such board.
- **For `work-issue`, a written landing**: a line in the repository's
  instructions saying how a worktree's branch lands, by a fast-forward
  from the main checkout or by a pull request. With none, it says what
  is missing and stops before any worktree. `audit-repo`, in the
  `github` plugin, offers it with a handoff-queue scaffold, along with a
  `.pre-commit-config.yaml`, which `work-issue` runs over the range, and
  `"worktree": {"baseRef": "head"}` in `.claude/settings.json`, which a
  fast-forward needs so a worktree starts from local commits not yet
  pushed.
- **`git config user.name` set to your GitHub login, and `gh` signed in
  as that account with the `project` scope, active** (`gh auth switch
  --user <login>`): the scripts take that account's token by `gh auth
  token --user` whatever is active, but each skill's own `gh` calls act
  as the active account, and `file-issue` stops where it is not the one
  `user.name` names. `work-issue` and `update-issue` refuse a card
  someone else holds.

`work-issue` commits through `commit-changes` and reviews through
`review-code`, both in the `git` plugin, falling back to the built-in
`/code-review` where `review-code` is missing. It hands a branch to a
running lead session only where one is found; without one, it lands
the branch itself. It pushes only the branch, and only where the
repository's landing names a pull request; there the pull request's
merge closes the issue: a reviewer's, or `work-issue`'s own on your yes
where `main` requires no approving review, or requires one that your
account can bypass by the repository's ruleset, a merge it makes with
`gh pr merge --admin` once every required check has passed, its question
naming the flag and the review it skips. On a fast-forward landing it
never pushes: the push that carries `Closes #<n>` to the default branch
is yours, and closes the issue.

**Some parts run only where the repository has what they read.**
`lead-sessions test` and `audit`, and `report-backlog`'s stale-skill,
undeployed-payload and drift-source sections, read a skill-testing and
drift-audit setup few repositories carry: a stale-skill check, a
deploy line and a drift precheck in its root `CLAUDE.md`, an audit
ledger at `docs/audits/ledger.md`, and the `test-skill` and
`audit-source-drift` skills in its `.claude/skills/`. Where one is
missing, `lead-sessions` says so and launches nothing for that mode,
and `report-backlog` names the source it skipped in one line. A
`lead-sessions` report also ends with an export offer, the plugins
whose shipped files its landings changed, only where a repository
that exports its skills to a marketplace gives an export check in its
root `CLAUDE.md`; the lead offers the export and never runs it.

## The command-runner agent

A fast-forward landing is two runs of commands with the range's review
between them, and `work-issue` hands each run to the
`github-issues:command-runner` agent: it runs the commands it is given
on a cheaper model and reports their output verbatim, deciding nothing
and editing no tracked file.

A `PreToolUse` hook,
[hooks/command-runner-write-scope.sh](hooks/command-runner-write-scope.sh),
holds that agent's Write to the session's scratchpad. It is registered
on every Write and checks only the agent's, passing every other Write
first. It needs `bash` 4.4 or later, which Git for Windows provides, and
`jq`, from your `PATH` or the copy `toolchain` fetched; without either
it lets the agent's Write through with a `hook error` notice. It refuses
every Write of the agent's in a session with no scratchpad, such as
a `claude -p` started outside the Claude desktop app or VS Code, or
one on an API key or another provider, and on macOS and BSD, which lack
the GNU `realpath -m` it resolves paths with; the agent then reports
what it would have written,
for the caller to write.

## The session hooks

Two more hooks run in every session with the plugin on. Each needs
`bash` 4.4 or later, handing over to the one on your `PATH` where `sh`
is older or dash, and does nothing where none is found; neither ever
blocks. Where your Claude config folder, `~/.claude` unless
`CLAUDE_CONFIG_DIR` names another, already holds a copy of one under
`hooks/`, the plugin's copy does nothing and leaves the work to that
one, taking it as registered in your settings: a hook in both places
would run twice.

- [hooks/name-session.sh](hooks/name-session.sh), on `UserPromptSubmit`
  and on `SessionStart` after `/clear`, names a session once, from its
  first prompt, so the `/resume` picker and other sessions show what it
  is for: `/github-issues:work-issue 12` names it `work-issue: 12`,
  without the plugin, so a skill keeps one name however it is typed, a
  prompt naming an issue as
  `issue #7` names it `issue: #7`, and a session in a worktree takes
  the worktree's name. Each name ends in the first prompt's local date
  and time. A session already named, by `--name` or `/rename`, keeps
  its name.
- [hooks/offer-handoff.sh](hooks/offer-handoff.sh), on `SessionStart`
  after a compaction, tells Claude in every repository that a new
  request a skill covers is a new invocation of that skill, not a run
  of the copy re-attached after the summary. In a repository that has
  a `.claude/rules/handoff-briefs.md` or a `docs/handoffs/` folder, as
  `audit-repo`'s handoff-queue scaffold writes, it also says Claude may
  offer, once, to file a brief while the summary still holds the
  thread. Where `docs/handoffs/` holds brief files it lists them, so
  the offer can name the brief a thread belongs to. Where the folder
  holds none, or the repository has the rule and no such folder, it
  gives the command that lists the board's open issues instead, so the
  offer can name the issue. It never reads the board itself.

## The side-session guard

A `PreToolUse` hook,
[hooks/side-session-guard.sh](hooks/side-session-guard.sh), checks each
side session a Claude desktop session starts by the
`mcp__ccd_session__start_session` tool, which the desktop app alone
offers. It refuses a start that names neither a `source_branch` nor
`use_worktree` `false`, since the app then picks the worktree's base,
and a worktree start whose brief says nothing of how its branch lands:
no `landReady`, the mark `work-issue`'s hand-back block sets, and no
`no hand-back`, the words for a child that lands its own work or only
reads. Each refusal names
`work-issue`'s `references/hand-back.md` in the plugin's folder, for
Claude to Read and start again with its block in the prompt. A start
with `use_worktree` `false` passes in silence, and so does one whose
place the call cannot name: an offer's card, the start of a card the user
took, by its `proposal_id`, a fork and a cloud session. It needs only
`bash`, starting nothing else, and fails open: on empty input the start
goes ahead under a `hook error` notice. As with the session
hooks, a copy under your config folder's `hooks/` leaves the work to
that one.

## The lead's edit guard

A `PreToolUse` hook on `Edit` and `Write`,
[hooks/lead-edit-guard.sh](hooks/lead-edit-guard.sh), keeps other
sessions' edits out of a repository's main checkout while a
`lead-sessions` session lands branches from it. For a target in a main
checkout it reads `claude agents --json`: another live session there
named `lead-sessions`, or `lead-sessions: <argument>`, refuses the edit
and sends Claude to make it in a worktree and hand the branch over by
`work-issue`'s `references/lead-hand-off.md` in the plugin's folder.
Any other session there only adds a note naming it. A target in a
linked worktree, or in no repository, passes at once. An allowed check
holds for a minute, so a lead started within it is missed. It needs
`bash` and `jq`, from your `PATH` or the copy `toolchain` fetched, and
the `claude` command; without them it lets the edit through under a
`hook error` notice. As with the hooks above, a copy under your config
folder's `hooks/` leaves the work to that one.
