# A headless audit worker's three prompts

A headless audit worker runs in three turns: the audit, then the table,
then the filing. Each turn takes one prompt from below, and each
prompt opens with its skill's slash command, so the typed-only skill
expands on its own pins (`model: opus`, `effort: xhigh`) in every turn.
[audit-mode.md](audit-mode.md) § "A headless worker" says when to send
each one. Write each filled prompt with Write and pass it **on stdin**.

Placeholders: `<ids>` is the `--sources` value, `<id>` for one source
or `<partner>,<id>` for a pair; `<dir>` is the worker's own scratchpad,
the folder made before its launch, by its full path in long form;
`<default>` is what `main` names in `SKILL.md`; `<audit-command>` and
`<file-command>` are the slash commands of `audit-source-drift` and
`file-audit-findings`, each a `/` and the skill's name, as the repo or
its plugin gives it. `<through>`, `<next-floor>` and `<run>` are a
source's `docs/audits/ledger.md` row, each `—` where it has no row,
and for a pair, `<partner>` and `<id>` each taking its own row, the
ledger sentence is written once per id, naming it, as `Its
fabric-iq-ontology row reads Through …`. `<issues>` are
the deferred issues the launch table named as waiting on the source, or
`none`.

## The audit, `$S/audit-<id>.prompt`

`<gate>` is the user's launch-table answer for each open issue in the
source's ledger row, such as `proceed past #<n> and #<m>`, or `no issue in
its row is open` where the table asked nothing:

```text
<audit-command> --sources <ids>

A lead session in this repo's main checkout started you in this
worktree, the directory you are in, cut from <default>, to audit the
drift source <ids> for the user. Nobody can answer a permission prompt
or a question, and the run ends when you stop; the lead resumes you for
each later step.

The user answered the skill's gate in the lead's launch table: <gate>.
Its ledger row reads Through <through>, Next floor <next-floor>, Run
<run>. Deferred issues waiting on this audit, each owed a verdict:
<issues>.

Your scratchpad is <dir>, an empty folder made for you, since your
environment names none: clone and fetch under it. Run each shell command
as a plain one of its own, not chained to another by && or ;, and give a
command that needs a folder its full path in place of cd or a variable
set on an earlier line. Where the skill says to run from the main
checkout, run here.

Where the skill would ask the user something, end your turn there, with
the question on the DECIDE line: the lead asks the user and resumes you
with the answer. Never answer for the user.

This turn audits and writes nothing, as the skill says. Do not call
EnterWorktree or ExitWorktree, mark the branch or message any session,
and do not rebase, merge or push.

If an action you need is denied, stop at once without working around it.

End your reply, after the report, and any later one, with four labelled
lines, each in full, never pointing back to an earlier reply:
STATUS: audited, or stopped and why.
COMMITS: none.
DECIDE: a question for the user, or none.
NOTES: anything the user should know, or none, including every command
that was denied.
```

An audit that stopped on a question is resumed with this same prompt,
the answer added as one more paragraph after the gate's: the skill's
questions all come in its § 2, before any fetch, so it runs again from
the top on its pins. So is an audit that ended `audited` with a
question whose answer asks for the audit again, or for another window,
its answer paragraph adding, where the first run's report reads
`Fetch path: clone`, that <dir> already holds that clone, to fetch into
rather than clone again.

## The table, `$S/audit-<id>.file`

`<answer>` is the user's answer to the audit's `DECIDE:` question, in
their words, where it ended `audited` with one and the answer did not
send the audit back; with no such question, leave that paragraph out:

```text
<file-command>

The lead resumed you to put your audit's findings on the board. Nobody
can answer a question here either, so write the table to the file the
skill names under your scratchpad, <dir>, file nothing, and end your
turn on its DECIDE line, as the skill says where no one can answer.

The user's answer to your audit's question: <answer>

End your reply with the four labelled lines your first prompt asked for,
STATUS reading table written, or stopped and why.
```

## The filing, `$S/audit-<id>.answer`

`<table>` is the table's path from the worker's `DECIDE:` line, and
`<answer>` is the user's answer, in their words, such as `file as shown`
or `file as shown, but decline row 3: covered by #<n>`:

```text
<file-command>

The user's answer to the table in <table>: <answer>

Go on from that answer, as the skill says for an answer to a table this
conversation wrote. Before its § 5 Edit, compare each audited id's row
in git show <default>:docs/audits/ledger.md with this worktree's copy.
A difference means another run of that source has landed since this
worktree was cut: stop, write no row, and say so. Otherwise write only
those rows, and commit them by commit-changes on this worktree's
branch, as its § 7 says. Where file-issue or the skill would ask again,
end your turn on the DECIDE line, as before.

End your reply with the four labelled lines your first prompt asked for,
STATUS reading filed, or stopped and why, and COMMITS naming the ledger
commit.
```

A question in this turn, such as a duplicate that `file-issue`'s own
search finds, is resumed with this same prompt and the new answer:
`file-audit-findings` § 4 makes such an answer that table's yes, and
`file-issue`'s rerun files nothing twice.

## Why each sentence is there

- **A slash at the start of every turn**: a typed-only skill typed at
  the start of a prompt runs on its pins, while a bare name later in a
  prompt runs on the session's model (`skill-authoring.md`, observed
  2026-11-14, 2.1.321). The pins last one turn, and the user's default
  model became Fable on 2026-11-21, so a turn with no slash would run on
  it and write the whole conversation's cache afresh. A resumed turn's
  slash expands as a first turn's does, on its `effort` pin, its prompt
  on stdin or as an argument (observed 2026-11-21, 2.1.330, in this
  skill's arms and `file-audit-findings`'); its `model` pin went
  unseparated in both, each arm already on `opus`.
- **"answered the skill's gate in the lead's launch table"**:
  `audit-source-drift` § 2 audits no source with an open issue in its
  row until the user answers for it, and a headless worker cannot ask,
  which is why audits were first kept off `claude -p` (2026-11-14). The
  lead asks that gate in the launch table instead.
- **"Your scratchpad is <dir>"**: the audit clones or curls each source
  into a scratchpad (its § 3), and a headless `claude -p` had none until
  2.1.327; since 2.1.330 one a desktop-app or VS Code session starts
  has its own, under a path only its session id gives, and one a
  terminal starts still has none (observed 2026-11-21, `test-skill`'s
  guide to reading a failure), so the folder named here stays,
  the lead having made it and knowing its path.
  `work-issue`'s `references/tester-prompt.md` records the two stops
  this cost a tester before a folder was named.
- **"a plain one of its own"**: the same file records a chained read
  that auto mode denied.
- **"Where the skill says to run from the main checkout, run here"**:
  both skills say to, for the ledger and the board. The worktree was
  cut from `<default>`, and the filing prompt checks each row against
  `<default>` before writing.
- **"end your turn there"**, not the tester's "go on": an audit's
  questions gate what follows, such as an unread board, and a table is
  the yes for every write after it.
- **"The user's answer to your audit's question"**: a finished audit
  can still end on a question, as `build-mcp-server`'s did, `STATUS:
  audited` beside a re-run from an earlier date (observed 2026-11-21,
  2.1.330). The lead asks it
  before the table, so the table turn needs the answer it would
  otherwise raise again under its table.
- **The filing prompt's ledger check**: two runs of one source write one
  row from one base, so the second to land would overwrite the first's.
  The launch skips a source an `audit-` branch already covers, and this
  check catches what that skip misses.
- **The four labelled lines**: the lead reads `STATUS:` for the next
  turn, `COMMITS:` beside `git log`, asks `DECIDE:` and reports
  `NOTES:`, as for a tester. **"and any later one … in full"** is the
  worker prompt's clause, for its reason
  ([worker-prompt.md](worker-prompt.md) § "Why each sentence is there").
