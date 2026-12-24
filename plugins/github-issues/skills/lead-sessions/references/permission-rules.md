# A repo's ask and deny rules, matched before a launch

Read at `SKILL.md` step 2, before the launch table, to skip a brief a
headless worker cannot finish, and at step 5 to name what stopped a
worker whose edit was denied. `$S` is the scratchpad. Past this file,
the permissions page, read live: where it contradicts a line here it
wins, bar a dated measured line that names the page it overrules and
the call that measured it, which a page changed since its date sends
back to re-measure.

**A worker cannot edit a file the repo's own `ask` rule names.** Its
launch passes `--permission-prompts none`, under which "Anything that
would prompt is denied unless a `PermissionRequest` hook allows it"
(headless page § "Turn off permission prompts in unattended runs",
read 2026-12-06), and rules go "deny, then ask, then allow", the first
match deciding (permissions page § "Manage permissions", read
2026-12-06), so no allow rule, `--allowedTools` entry or mode approves
the edit first. One worker stopped so at its first Edit, having changed
nothing (observed 2026-12-06, 2.1.337). A `deny` rule's edit no session
makes.

## Reading the rules

**Once per run, from the main checkout**, every file rule in each
settings file a worker loads: the project's two, the user's, and the
managed file with its drop-ins, wherever this OS keeps them
(managed-settings page, read 2026-12-06). The lead passes no
`--settings`, so nothing else adds one.

```bash
for f in .claude/settings.json .claude/settings.local.json "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" {"/c/Program Files/ClaudeCode","/Library/Application Support/ClaudeCode",/etc/claude-code}/managed-settings{.json,.d/*.json}; do
  [ -f "$f" ] && jq -b -r --arg f "$f" '.permissions // {} | (.ask // [] | map("ask\t" + .)) + (.deny // [] | map("deny\t" + .)) | .[] | select(test("\t(Edit|Write|NotebookEdit|Read)([(]|$)")) | . + "\t" + $f' "$f"
done | tee "$S/rules.tsv"   # kind, rule, source file: one line per rule; nothing, none to match; a jq error on stderr is a failed read, never none
```

**The bracket stands for an escaped parenthesis**, which needs no
backslash. On Windows, 2.1.339 and earlier turned `\\` into `\` even in
single quotes, and jq then failed to compile,
`syntax error, unexpected '|'`, leaving the file empty
(observed 2026-12-06, 2.1.337). 2.1.340 changed that to match Git Bash
(Claude Code changelog, read 2026-12-09).

**Only file rules are matched.** A `Bash`, `PowerShell` or MCP rule
gates a command no brief's file list names, and a worker pushes
nothing, so the gate meets such a denial, not the table. A `Read` rule
counts, as an Edit of a file needs a Read of it first. The registry,
a macOS profile and server-managed settings are not read here: a rule
from one still stops a worker at the gate, and `/status` names those
sources.

## Matching a brief's files

**A brief's files are step 2's**, a folder covering the files beneath
it, each a path from the repo's root. After `EnterWorktree` a worker's
primary working directory is its worktree, so a project rule matches
there as at the root: "in a worktree session, a shared rule such as
`Edit(/src/**)` matches that worktree's own `src/` directory"
(permissions page § "How path patterns match", read 2026-12-06, which
holds the path rows; the tool-wide rows are § "Match all uses of a
tool"'s, the notebook row the tools reference's § "NotebookEdit tool
behavior", and the last row cites its own):

| Rule | Meets a brief's file `p` when |
| --- | --- |
| `Edit`, `Edit(*)`, `Write`, `Write(*)` | always: it gates every edit, or every call of that tool |
| `NotebookEdit`, `NotebookEdit(*)` | `p` is a notebook, `.ipynb` |
| `Edit(/x)`, project or local settings | `x` matches `p` from the root |
| `Edit(/x)`, user settings | never: it anchors at `~/.claude/x` |
| `Edit(/x)`, managed settings | as a project rule's, unconfirmed: the page names no anchor for it |
| `Edit(x)`, `Edit(./x)` | `x` matches `p` from the root, a bare filename at any depth, and in an ask or deny rule one directory before `/**` too |
| `Edit(//x)`, `Edit(~/x)` | `x` matches the worktree's absolute path, `/c/…` on Windows |
| `Write(x)`, `NotebookEdit(x)`, `x` not `*` | never: such a rule matches nothing, as `Edit` rules cover every editing tool (§ "`Write(path)`, `Glob(path)`, and `Grep(path)` rules don't match") |

`Read(…)` rules match as `Edit(…)` rules do. `*` stays within one
segment and `**` crosses them. **A `!` rule carves its paths out of the
`x` and `./x` rules before it** in the same list of the same file,
never out of a `/`, `~/` or `//` one, and never reopens a file inside a
directory a rule blocks whole: beside `Edit(secrets/**)`,
`Edit(!secrets/public/**)` still leaves `secrets/public/x` gated
(§ "Special characters and `!` negation"). **An `ask` rule on `Edit` also
caught a Write**: the worker's Write of a file an `Edit(…)` ask rule
named was denied (observed 2026-12-06, 2.1.337).

## What a match does

**A match skips the brief, with every brief it blocks**, its why in
the table naming the rule, its kind and the file, as `ask
Edit(/README.md) (project), README.md`:

- **An `ask` match names `work-issue` as its route**, in the table and
  the report: that session prompts the user at the edit. An attended
  worker, its session entered by the user to approve each edit, is how
  the stopped one was recovered, but it puts a prompt beside the lead's
  queue, which `work-issue` was made to carry.
- **A `deny` match names no route**: no session makes that edit, so the
  brief waits on the rule's owner, or a brief that changes its files.
- **Never pass a match** by a `PermissionRequest` hook, an allow rule or
  `--allowedTools`: the rule is the repo owner's gate, and an allow
  rule loses to it anyway.

A brief that names no files is not matched: it launches, and the gate
meets any denial.

## Naming a denial's cause

**A denial carries no reason**: its entry in `permission_denials` holds
`tool_name`, `tool_use_id` and `tool_input`, and an `ask` rule's reads
as a `deny` rule's, one of each in one run (observed 2026-12-06,
2.1.337). So at step 5, cut the worktree's path from each denied
`file_path`, its backslashes read as `/`, and match the rest against
`$S/rules.tsv` as above: a match is the cause, printed as `stopped on
ask Edit(/README.md) (project)`; none means a classifier's or a hook's
denial, or a rule from a source not read above, and any cause is in the
worker's own words
([landing-gate.md](landing-gate.md#reading-the-result)).
