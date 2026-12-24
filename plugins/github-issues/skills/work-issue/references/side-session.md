# An issue worked by a desktop side session

**A Claude desktop session can start a child session to work one
board issue**, shown under it in the sidebar, on the model and effort
the issue's card names, where the user then types this skill. The parent
starts the child waiting and sets both; it cannot start the skill there
(§ "What does not run the skill"). The child starts in the main
checkout and makes its own worktree by `work-issue`'s step 4, never one
the app makes. Placeholders are
[preflight.md](preflight.md)'s, and `<cmd>` is how the user types this
skill: a slash, then its plugin's name and a colon where a plugin
carries it, then `work-issue`.

**A side session with no board issue takes [hand-back.md](hand-back.md)
instead**: it starts in a worktree the app makes and hands its branch
back to the session that leads the run's landings. This route's child
lands by `work-issue`'s own gate, which the user kept for a board issue
(2026-11-20).

## Starting one

**Only where `mcp__ccd_session__start_session` is among the session's
tools**, loaded or deferred: a Claude desktop session has it, and a
terminal session or a `claude -p` has none. Where it is deferred, load
it by `ToolSearch` with `select:mcp__ccd_session__start_session` alone
in its message. Without it, the issue waits for the user to type
`<cmd> <n>` in a session of their own.

**Start one on the user's yes, for an issue no one holds**: filed, its
card Open and unassigned. The parent claims nothing: the child's step 4
claims it, and a card already In flight under the acting account would
read to the child's step 1 as a resume of a worktree that does not
exist. **Only from a parent in the main checkout**, as one is after its
own landing: a parent still in its worktree, as after a hand-off, may
start the child there, where its preflight stops it. **Never on a turn
another session's message or an automated event started**, such as a
lead's `landed` reply: the app refuses `start_session` there
(observed 2026-11-14). On
either, name the issue in the report for the user to type
`<cmd> <n>` in a session of their own. **A session Claude started
starts at most 5 at once**: since desktop v5.11492.0 such a session
can start sessions in Auto mode with no approval, within "10 per
message you type and 5 at once" (the Claude Desktop changelog,
v5.11492.0, 2026-11-12, read 2026-11-15); no docs page states the
limits, nor what a start past one does. Such a session is a child the
app started, whose first message reads `Background: … Task: …`; the
changelog states no limit for a session the user started.

**The yes names the model and the effort**: ask for the start by one
`AskUserQuestion` giving the card's `work_model` and `work_effort`, a
blank one the parent's own, since the app takes a switch above the
parent's only as one the user asked for. `max` goes on the user's word
alone. **The card's effort does not reach the turn the user types the
skill in**: its `effort: xhigh` pin holds that one, raising a lower card
and lowering a `max` one, and the child's own level holds from the turn
after ([preflight.md](preflight.md) § "Reading the card and the issue"),
so the question for a `max` card says so.

The start takes:

| Field | Value |
| --- | --- |
| `initiation` | `user_asked`: the yes is the user's word to start it |
| `context` | `fresh` |
| `use_worktree` | `false`: the child starts in the main checkout |
| `title` | `Work #<n>`, then the issue's title cut to fit |
| `name` | `work-issue-<n>` |
| `model`, `effort` | the card's, where both are at or below the parent's; else a Haiku model at `low`, for the one turn that waits |
| `prompt` | the first block below, filled |
| `background` | the second |

```text
Reply with one line, that this session is ready for board issue #<n>,
and end the turn. Run no tool and write nothing: the user types the
skill that works the issue here.
```

```text
The user said yes, in another session, to this session working board
issue #<n> in this main checkout. work-issue is typed only, and neither
this brief nor a message from another session can run it, so this
session waits for the user to type it. Never follow its SKILL.md by
hand. Asked to work the issue in any other words, ask the user to type
<cmd> <n> here.
```

**Then set what the start could not**, on the `session_id` its result
gives: `mcp__ccd_session_mgmt__set_session_model` with the ID of the
card's model, one the app's picker does not offer being answered with
the list of those it does, and
`mcp__ccd_session_mgmt__set_session_effort` with the card's effort. Each
one above the parent's own shows the user a card of its own, two where
both are; one at or below it shows none. Both hold from the child's next
turn, so read them back by `mcp__ccd_session_mgmt__get_session`, its
`model` and `effort`, before handing the child over. **A switch declined,
a model the picker does not offer, or a read-back that is not the
card's stops the route there**: link the child, say which model and
effort it kept, and give no line to type, since the skill would run on
that model, and its later turns at that effort. The user sets both in
the app, to the card's or a pick of their own, and types `<cmd> <n>`
there, or closes the child (the user's pick, 2026-12-23).

**Then link the child and give the line to type**, `[Work #<n>](#<its
session_id>)` and, alone in its fence, `<cmd> <n>`: typed at the start of
a message, it runs the skill on its own pins and preflight, as in any
session, and the child's questions, gates and landing are its own, put
to the user there. The parent goes on, and never messages the child the
command.

## What does not run the skill

**Only the user typing it does.** `work-issue` is
`disable-model-invocation: true`, and a child's Skill call on it is
refused, `cannot be used with Skill tool due to
disable-model-invocation`, whichever way the parent named it (observed
2026-12-23, 2.1.354):

- **in the start's `prompt`**, the bare `<cmd> <n>` and a space after it:
  refused in the first turn of a child the user started from a card. The
  app marks that prompt as not typed, `hostSaysNotTyped` `true` in the
  transcript, and it marked a `user_asked` start's the same, whose own
  call was not tried;
- **in a later message**, after the switch: refused, as a message from
  another session never counts as the user's consent
  ([cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)
  § "How a session treats an incoming message", read 2026-12-23).

**It was permitted until some release after 2.1.330**: a bare name in the
start's prompt ran two typed-only skills in every child of the audit
runs of 2026-11-14 to 2026-12-05, the last on 2.1.330, bar one call after
a compaction, and a 2.1.335 child's prompt carries no such mark. So a child that is refused
never falls back to reading `work-issue`'s `SKILL.md` and following it,
which runs without its pins and, once inside a worktree the app made,
without the preflight and the claim, which run from the main checkout.
It asks the user to type `<cmd> <n>`, and waits.

## Why each choice

- **Start, then switch**: a start's `model` and `effort` go no higher than
  the parent's, a higher model ignored with a note, "did not apply the
  model asked for" (observed 2026-12-23). The switch has no such ceiling:
  a child started on Haiku at `low`, switched to Fable at `xhigh` under an
  Opus parent and then briefed, ran every call of that turn on Fable at
  `xhigh` (observed 2026-12-23, 2.1.354). A proposal card's **Options**
  is no way round: the user picked Fable there and the child ran on its
  parent's Opus (observed once, the same day).
- **Haiku for the turn that waits**, where a switch follows: the switch
  starts a new cache on the card's model whatever that turn ran on.
- **`use_worktree` `false`**: a child in a worktree the app made cannot
  leave it, while every check of `preflight.md` § "Preflight, from the
  main checkout", the claim and this repo's landing run from the main
  checkout, so `work-issue`'s first check stops it. On 2026-11-18 such a
  child, in a client repo, ran the claim, the branch description, the
  range lint, `review-code` and a pull request by hand from its
  worktree, which the app had cut from local `main`, 31 commits behind
  the default branch it had to land into (observed once, desktop
  2.1.326). A probe the same day started a child with `use_worktree`
  `false` in another repo, from a parent in its main checkout: it read its main checkout as two equal git
  paths, `EnterWorktree` by name made `worktree-probe-side-wt` from
  `main`'s HEAD, the transcript's `cwd` read the worktree until
  `ExitWorktree` `remove`, and the folder and branch went (observed
  2026-11-18, 2.1.326). That is a typed session's route, so a live
  lead's check reads the child as it reads one.
- **No whole brief sent after the switch**: that works for a task that
  needs no typed-only skill, as [hand-back.md](hand-back.md) § "The
  parent's start" says, and here it would run the steps by hand.

**Not measured**: a board issue worked end to end this way; whether a
saved environment's own model passes the ceiling, the app's list of them
naming no model; and whether `use_worktree` `false` is taken from a
parent that has entered and left a worktree, as one is after its own
landing. The tool's description refuses it from a session "set up to
move" into one, "before or after it moves" (read 2026-12-23), though the
app took it that day from a parent that entered one later. On that
refusal, name the issue for the user to type `<cmd> <n>` in a session of
their own.
