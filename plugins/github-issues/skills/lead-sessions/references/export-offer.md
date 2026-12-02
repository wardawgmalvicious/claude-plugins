# The export offer: the shipped plugins this session's landings changed

The last part of a `lead-sessions` report, read at `SKILL.md` step 7
and only where the repo exports its skills to a plugin marketplace and
its root `CLAUDE.md` gives an export check; elsewhere the report ends
without it, and says nothing of one. `$S` is the scratchpad.

**The lead offers the export and never runs it.** The export, its dry
run and any source fix a refusal asks for stay a session of their own,
typed by the user once this one has closed: a lead's landings move
`main` under an export, and a guard on edits in the main checkout
while a lead is live refuses that fix (§ "Why an offer").

## The check

`<export-check>` is the export check the repo's root `CLAUDE.md`
gives: the command line ending `-Since <rev>` before its comment, as
written there less that `<rev>`. `<first>` is this session's first
`HEAD`, the SHA step 1 wrote to `$S/first-head`:

```bash
git rev-list --count <first>..HEAD   # 0: nothing landed since this session began
<export-check> <first>
```

- **A count of 0 ends here**: no offer, and nothing said.
- **With no `$S/first-head`**, as in a session begun before step 1
  wrote one, take `origin/<default>` for `<first>`, and say the offer
  covers only what this checkout holds unpushed.
- **The check reads only**, and must end `Done.`, exit 0. Any other
  ending is reported as it printed, in place of the offer.

It prints, for each plugin a marketplace takes from here whose shipped
files the range touched, a `Changed` line with the files under it and
a `Skills` line naming the plugin's skills; then a `Next` line per
marketplace, holding the command the user types. A file a later commit
of the range put back is still listed: only the export's own dry run
knows what its marketplace lacks.

## Whether each changed plugin's skills are current

**Where the root `CLAUDE.md` also gives a stale-skill check**, run it
afresh, since a test run's first read predates its own stamps.
`<stamp-script>` is the script on the line ending `--stale` there:

```bash
uv run --with pyyaml <stamp-script> --stale --json > "$S/stale-offer.json"
jq -b -r '.rows[] | [.skill, .verdict] | @tsv' "$S/stale-offer.json"
```

A row whose skill a `Skills` line names is a skill of that plugin not
current. With no stale-skill check, the offer says staleness went
unread.

## The offer

**After the report's totals, as its last lines**, one line per
`Changed` plugin, then each `Next` line's command as printed:

```text
Export offer, from <first, its first 8 characters> to HEAD:
- <plugin>: <n> shipped file(s) changed; its skills are current
- <plugin>: <n> shipped file(s) changed; stale: <skill> (<verdict>)
Once this session has closed: <the Next line's command>
```

- **A plugin with a stale skill is named as one to hold**, or to export
  after its retest: which is the user's call.
- **Nothing is asked and nothing is run**: no question, no dry run, no
  message to another session, and no edit. The user types the command,
  in a session of its own, once this one has closed.
- **A lead that stays on offers again at each later report**, from the
  same `<first>`, so its last report's offer covers the whole session.

## Why an offer

On 2026-12-01 an export of five plugins ran beside a test run's lead,
and three sessions relayed by hand. The export waited on retests only
the lead knew had landed, and ran in three rounds as each plugin's
skills turned current. `main` moved under a dry run, so one plugin was
exported twice. And the edit guard on the main checkout refused a
comment-only source fix the export needed until the lead's window
closed, as it is built to.

The user chose the offer, that day, over a lead mode that runs the
export: the marketplace clone's half, the commit, the pull request and
the merge, stays with the clone's own session either way, and an
export typed once the lead has closed meets none of the three.

## Measured, and not

The check's `Changed`, `Skills` and `Next` lines were read against one
real range of 43 changed paths, five plugins of nine changed (observed
2026-12-01, 2.1.333). **No lead has yet ended a report with the
offer**: the step that writes `$S/first-head` and this part's place in
the report are unmeasured.
