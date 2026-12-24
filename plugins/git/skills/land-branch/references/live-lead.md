# A live lead: handing the branch over

Behind step 1's last paragraph: what a lead is, where its hand-off
protocol lives, and what this skill does in each case. Read it when a
`ListAgents` row's name begins `lead-sessions`, or when the user asks to
hand the branch to a lead, mark it ready for one, or let one land it.

**A lead is the one session that lands for the others**: a session
running `lead-sessions`, a skill of the `github-issues` plugin, in a
repository's main checkout, taking the branches other sessions hand it.
Its row is named `lead-sessions`, or `lead-sessions: <argument>`, then
its start time. A branch reaches it by a mark on the branch and one
message, never by this skill's push, pull request and merge.

## The protocol is another plugin's file

**The hand-off is `work-issue`'s `references/lead-hand-off.md`, in the
`github-issues` plugin's folder**, beside the `prep.md` it sends a
sender to. No listing leads there: `work-issue` and `lead-sessions` are
both typed by the user alone, so neither's description is in a session's
listing, and a Skill call the user did not type is refused. A session
asked to mark its branch ready and hand it to the lead found the file
only by searching the plugin cache for `lead-sessions` (observed
2026-12-22, 2.1.354, a client repo). Ask Claude Code where the plugin
is instead:

```bash
claude plugin list --json | jq -r '.[] | select(.id | startswith("github-issues@")) | "\(.id) \(.enabled) \(.readFromFolder // .installPath)"' | tr -d '\r'   # <plugin>@<marketplace> true|false <folder>; a string, as @tsv doubles a Windows path's backslashes
```

**The folder is the row's `readFromFolder` where it has one, else its
`installPath`**: `installPath` is the "directory the plugin loads from,
except for a plugin that sessions load in place from its marketplace's
folder", whose row carries `readFromFolder` on Claude Code 2.1.289 or
later (code.claude.com/docs/en/plugins/cli-reference § "JSON output",
read 2026-12-22). For a plugin loaded in place, `installPath` named a
cache folder that did not exist while `readFromFolder` named the folder
holding its files (observed 2026-12-22, 2.1.356). Of two rows, take the
one reading `true`, which this session's settings enable. The file is
`work-issue/references/lead-hand-off.md` under that folder, or under
its `skills/` where the folder holds one.

**No row and no error means the plugin is not installed here**, so there
is no protocol to follow: say so, naming the plugin, and ask whether to
land without a lead. An error from `claude` or `jq`, such as `command not
found`, is a read that failed, not an answer: report it, and say nothing
of the plugin. Never mark a branch or message a session from memory of
the protocol: a lead lands no branch without the mark that file spells.

## Which case this is

Read `lead-hand-off.md` from its top. Its first commands say whether a
lead is live: a row whose `cwd` is this repository's main checkout. A
`lead-sessions` row in another repository is none of this one's.

**This check comes before the repo's own landing, where step 1 finds
one**: a live lead's hand-off stands in for that landing as it does for
this skill's.

| A lead is live here | The user asked for the hand-off | Then |
| --- | --- | --- |
| yes | yes | hand the branch over, below |
| yes | no | ask which was meant, the hand-off first, naming the lead, then this skill's own landing: a yes to the first is the user's hand-off |
| no | yes | say none is live, and ask whether to land without one |
| no | no | go on with step 1, as with no such row |

**A landing in place of the hand-off is this skill's own, from step 2**,
by its routes that need no checkout, the lead one more session step 1
found live. **The repo's own no-push landing is on offer only once the
lead is gone**: it runs in the main checkout, where the lead sits, and
`prep.md` says the landing check there stops on a lead. Where step 1
would ask which landing was meant, it still asks, the repo's own now a
wait for that.

**Two reads come before the hand-off is offered or started**, since the
protocol takes both as given and this sender runs prep without its gate:

- **A worktree under the main checkout holds the branch**, by step 1's
  `git worktree list`, whose first line is the main checkout:
  `lead-hand-off.md`'s paragraph on a branch with no issue says the
  lead's queue stops on any other, so the lead cannot take a branch the
  main checkout has checked out, one no tree holds, or one in a
  worktree elsewhere.
- **Where the repo lands by pull request, `main` requires no approving
  review, or one the user's bypass covers**, read as `prep.md`'s gate
  reads it on that route, after step 2's identity check, which its `gh`
  calls need. Where an approval is required and not covered, the lead
  could only open the pull request this skill opens itself.

**Where a read withholds the hand-off, offer none and say why.** Where
the user had asked for the lead, ask which they want in its place: this
skill's own landing, as above, or to stop with the branch as it is.
Where they had not, go on as above, with no question about the lead.

## Handing the branch over

**The hand-off takes the place of steps 2 to 9, and of the repo's own
landing.** This session opens no pull request, merges nothing, deletes
no branch and pushes nothing, bar the fixes an `opened … fix first:`
reply hands back: `lead-hand-off.md`'s § "Fixes before the merge" has
this session push them on the user's word, after step 2's identity
check where none has run. It leaves a generated branch name as it is:
step 1's rename is for this skill's own push, and the protocol hands a
branch over under the name it has.

1. **Settle a leftover first.** The protocol wants
   `git status --porcelain` empty, so a line step 1's `git status
   --short` printed goes to the user before prep, as step 1 has it.
2. **Follow `lead-hand-off.md` from "On the user's hand-off"**: prep by
   the `prep.md` it links, whose review stands in for step 3's, then
   the mark, by the tool `lead-hand-off.md` names, and the one message.
   **The user's request, or the yes above, is the word the protocol
   leaves to a sender other than `work-issue`**: it covers prep and the
   fix prep makes of a critical finding, bar one prep asks about first.
   **A closing keyword prep's check leaves unchecked goes to the user
   before the mark**, as `prep.md` sends it to a sender's own gate.
3. **`lead-hand-off.md`'s paragraph on a branch with no issue is this
   branch's where the work has none**, and gives the message's shape
   and how each reply names the branch.
4. **Then stay where `lead-hand-off.md` says, edit nothing, and end the
   turn.** The lead's reply arrives as a new turn, and its table says
   what each reply asks of this session.
