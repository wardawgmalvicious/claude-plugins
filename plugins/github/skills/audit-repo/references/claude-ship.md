# Reading the report's Claude Ship lines

`SKILL.md` step 4 sends here for the report's `=== Claude Ship`
section, and for a line under `=== Rulesets` naming the Claude GitHub
App: what the script judges there, under which policy, and what each
`fix:` and offer leads to. Read it whole before relaying one of them.

**Claude Ship warns**: under any policy, the Claude GitHub App on a
ruleset's or a classic rule's bypass list, graded as itself, since PR
Steward leaves its merges to those rules; and, under any policy bar
`releases`, where the default branch holds a Claude Approvals policy
file, `.yml` or `.yaml`, a required
`Claude Approvals` check or PR Steward's
`.claude/skills/steward/SKILL.md`, a policy file naming no
`claude/code_review`, a required check under `mode: observe`, a required
check with neither a root policy file nor an organization policy found,
approvals a push keeps, more than one required approval beside the
check, and a long-lived branch beside the default that no rule keeps
PR Steward's pushes off. A branch is long-lived where an environment's
deployment branch policy names it, an open pull request merges into it,
or its name is one such as `dev`, `prod` or `release/*`, since a pull
request's own branch is where its pushes belong.
**A required check no policy covers can block merges, or end neutral and
gate nothing**, and no GitHub read shows which, so relay both
(code.claude.com `approvals-setup` § "Switch from observe mode to
enforcement" and `approvals-policy` § "Change or turn off an
organization policy", read 2026-12-22). A subdirectory's policy file
alone still warns. Where an organization policy is found, the line is
`[INFO]`, not judged: read in that file whether one of its rules matches
the repo, and **relay that a match is not enough**. The rules apply only
in a repository with the Claude GitHub App installed, and only while the
Claude organization's **Organization policy** switch is on, which no
GitHub read shows: with it off, a required check normally ends neutral
in a repository with no policy file, which GitHub counts as passing
(`approvals-policy` § "Organization policy", step 1, and § "Change or
turn off an organization policy", read 2026-12-22). Where instead the
line names a file listing that failed or came back cut, or an
organization policy that did not read, relay that failure and that
coverage is unknown.
**Where that steward file holds a `steward:` block for bots**, three
more warn: a block PR Steward rejects or never reads, `allow_auto_merge:
true` where no approval a push dismisses is required, and a workflow
skipping a job by `github.actor !=` for a listed bot, which PR
Steward's pushes then run (code.claude.com `pr-steward-setup` and
`pr-steward-troubleshooting`, read 2026-12-15).
**An organization policy counts as well**, for the Claude Approvals
checks, approvals a push keeps among them: a policy that lets Claude
approve leaves its review counting after a push
(code.claude.com `approvals-github-rules` § "Required reviews and
CODEOWNERS", read 2026-12-18). The long-lived branches wait for the
repo's own policy file, required check or steward file, as an
organization policy says nothing of PR Steward. It is the root
`.claude/approvals.yml` of the owner's config repository, read by its
default name, `claude-config`, for a personal account too, since an
Owner of the Claude organization can pick another
(`approvals-github-rules` § "Who can change or loosen a policy", read
2026-12-22) and no GitHub read shows which. Found, it
is the parent of the repo's root policy file, so for each changed file
the nearest enforcing policy file with a rule that has a `verdict` and
applies decides, the organization's included, as among the repo's own
files; an organization rule marked `inherit` counts beside the repo's
rules, and one marked `bypass` replaces them. The audit warns where the
organization's file holds a `nested: bypass` rule, and where no rule
protects the config repository's default branch, since whoever pushes
there sets every repository's rules (code.claude.com
`approvals-policy`, read 2026-12-15).
A policy file's `fix:` names the built-in `/claude-approvals`, which
edits one. Under either organization policy a missing steward file is
`[INFO]`, which step 8 offers.
