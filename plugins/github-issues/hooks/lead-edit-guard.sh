#!/usr/bin/env bash
# lead-edit-guard.sh — PreToolUse hook (matcher "Edit|Write"): refuse an edit
# in a main checkout while a lead-sessions lead is landing from it, and say
# who else is live there otherwise.
#
# Why: a lead lands branches from the main checkout, moving its HEAD, index
# and tree, and a stray edit there can get in a landing's way or be swept up
# by it. On 2026-10-31 a session with no plan to edit began editing on main
# during a landing, and it had run for 10 hours before the lead started. Two
# CLAUDE.md files already said to look for peers first, so this is a hook and
# not more wording. The refusal names the whole fix, so a repo's instructions
# need carry only a pointer to the hand-off file, which reaches the session
# this hook never sees, one already in a worktree.
#
# What it decides, for a target inside a main checkout, by the rows of
# `claude agents --json` other than this session's own:
#   - a lead there, by a row named `lead-sessions` or `lead-sessions: <arg>`, each
#     maybe ending in a start time, or by the same shapes of `lead-issues`, the
#     skill's name until 2026-11-02, which a resumed lead keeps; as
#     name-session names one and work-issue's
#     references/lead-hand-off.md finds it, whose `cwd`
#     sits in that checkout and which carries a `pid`: exit 2, telling Claude
#     to call EnterWorktree and naming that hand-off file by its path in the
#     plugin's own folder, or, run with no CLAUDE_PLUGIN_ROOT, its path under
#     the config directory: a session refused while running no skill entered
#     a worktree and handed over by message alone, which the lead declined
#     for want of a mark (2026-11-13). `claude agents`
#     drops a killed process's row within seconds (probed 2026-10-31,
#     2.1.316), so a listed pid is a live one. An idle lead counts, by the
#     user's choice of 2026-10-31, as a lead stays one between landings:
#     closing its window is what lifts this.
#   - a background row with neither pid nor status, whose `state` is exactly
#     blocked or done, as `deploy-payload ...` was: not counted, a lead's name
#     included, since no process stands behind it. landing-clear.sh clears the
#     same shape and says why; it also reads the registry, which this does not.
#   - any other row there, a lead's with no pid included: allowed, with the rows
#     handed to Claude as context, once per change in the list. A row nothing
#     can confirm must not stop every edit in the checkout.
#
# A checkout is found from the target, not the session's cwd, after `cd -P`
# resolves `..` and a junction, since ~/.claude/skills/<name> is a junction
# into the main checkout: a `.git` directory is a main checkout, a `.git` file
# a linked worktree or submodule, which pass, as do a target in no repository,
# and one under `.git/`. Those are builtins, so an edit anywhere else starts
# nothing but bash. A row's `cwd` compares as one directory to bash, so an 8.3
# or junction spelling of it still places it, as in placed-elsewhere.sh.
#
# Cost: `claude agents --json` took 302 ms (5 runs, 2026-10-31), so an allowed
# check holds for 60 s, for a session's last checkout, in a stamp file under
# the user's temp folder (below, at "The stamp"), never cleaned: PreToolUse input carries `scratchpad_dir`
# only where the session has a scratchpad, an interactive one but not a plain
# `claude -p`, entrypoint `sdk-cli` (2.1.330, 2026-11-21). Not once per
# session: the session above would have checked hours before the lead
# existed. So a lead started within that minute is missed. A refusal is never
# held, so the next edit asks again.
#
# Unseen: a shell write (sed, a redirect, python), NotebookEdit, and a lead
# under another account's config directory. A session started any other way
# than the lead-sessions skill counts only once renamed to that shape. An
# ignored file
# refuses too. Not probed: a lead's own edit after /clear or a resume, whose
# `session_id` may differ from its row's; that would refuse the lead itself.
#
# Exit codes: 0 allows; 2 refuses, its stderr read by Claude; 1 when the check
# could not run (no jq, no claude, a listing that failed), shown as a `hook
# error` notice while the edit proceeds, and held 60 s like an allow so a
# broken listing costs one notice a minute. It fails open as the other guards
# do, and no `set -e`: each failure path says so. Its cases are a suite kept
# with its source, under its name.
#
# hooks.json sets "onFailure": "continue", though the default fails open
# wherever Git Bash is found. On Windows with no Git for Windows the command
# runs in PowerShell, where `sh` is not found, and a PreToolUse hook failing
# there with the field unset blocks the call: every Edit and Write would be
# refused. With it, that host gets every edit through unchecked, each under a
# `hook error` notice (hooks docs, "Failed hooks on Windows without Git
# Bash", read 2026-11-30; the field needs Claude Code 2.1.295 or later).
#
# A plugin's copy stands down beside a deployed one, as the plugin's other
# hooks do: a hook in both a settings file and a plugin's hooks.json runs
# twice per event (plugins docs, "Convert an existing .claude/ setup", read
# 2026-11-20). So a run with CLAUDE_PLUGIN_ROOT set exits 0 where
# `<config>/hooks/lead-edit-guard.sh` exists, taken as registered.

# Started as `sh`: bash in POSIX mode under Git for Windows, but dash on
# Debian and Ubuntu, which exits 2 at `set -o pipefail`, refusing every
# edit, and bash 3.2 on macOS, where what follows fails. So hand over, once,
# to the bash on PATH, in POSIX syntax, and stop where that is older than 4.4
# too, as a check that never ran.
case ${BASH_VERSION:-} in
    '' | [0-3].* | 4.[0-3].*)
        if [ -z "${LEAD_EDIT_GUARD_BASH:-}" ] && command -v bash >/dev/null 2>&1; then
            LEAD_EDIT_GUARD_BASH=1
            export LEAD_EDIT_GUARD_BASH
            exec bash "$0" "$@"
        fi
        echo "lead-edit-guard: no bash 4.4 or later on PATH, so this edit was not checked against a live lead" >&2
        exit 1
        ;;
esac

set -uo pipefail

IFS= read -r -d '' INPUT || true

# A plugin's copy, beside this setup's deployed one: that one checks.
[[ -n ${CLAUDE_PLUGIN_ROOT:-} && -f ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/lead-edit-guard.sh ]] && exit 0

# json_value <field>: the field's string value in REPLY, separators as "/".
# Only for fields holding a path or an id, which never hold a quote. A Write's
# content cannot match: a quote inside it reaches here escaped.
json_value() {
    local re="\"$1\"[[:space:]]*:[[:space:]]*\"([^\"]*)\""
    [[ $INPUT =~ $re ]] || return 1
    REPLY=${BASH_REMATCH[1]//\\\\//}
}

# checkout_of <path>: the top of the tree holding <path>, in REPLY, its kind
# in KIND: main for a `.git` directory, linked for a `.git` file.
checkout_of() {
    local d=${1%/}
    while [[ $d == */* ]]; do
        d=${d%/*}
        [[ -n $d ]] || return 1
        if [[ -d $d/.git ]]; then
            REPLY=$d KIND=main
            return 0
        elif [[ -e $d/.git ]]; then
            REPLY=$d KIND=linked
            return 0
        fi
    done
    return 1
}

json_value file_path || exit 0
TARGET=$REPLY
# A `~` does not reach here: a Write and an Edit to ~/x each arrived expanded
# (one cold probe each, 2026-10-31, 2.1.316).
[[ $TARGET == /* || $TARGET =~ ^[A-Za-z]: ]] || {
    json_value cwd || exit 0
    TARGET=$REPLY/$TARGET
}
# The nearest folder that exists, as the filesystem has it. A builtin, and the
# hook's own cwd moving there costs nothing: every later spawn takes no path
# from it. `cd` fails on the empty folder or bare drive a target at a root
# leaves (exit 1, bash 5.3.15, 2026-10-31), so such a target passes unjudged,
# even in a repository whose `.git` sits at that root.
DIR=${TARGET%/*}
while [[ ! -d $DIR && $DIR == */* ]]; do DIR=${DIR%/*}; done
cd -P -- "$DIR" 2>/dev/null || exit 0
case ${PWD,,}/ in */.git/*) exit 0 ;; esac
checkout_of "$PWD/." || exit 0
[[ $KIND == main ]] || exit 0
ROOT=$REPLY
ROOT_KEY=${ROOT,,}

json_value session_id || {
    echo "lead-edit-guard: the input names no session, so this edit was not checked against a live lead" >&2
    exit 1
}
SID=$REPLY

# The stamp: the check's time, the checkout, then the rows last reported.
# Windows sets TEMP, a folder of the user's own; Linux and macOS usually set
# neither it nor TMP, and /tmp is every user's. So there the stamps sit in a
# folder of this user's own, mode 700, and none is kept where that folder is
# a link or another user's: one made first by someone else could aim the
# stamp's write at any file, or plant a stamp that skips the check.
STAMP=
STAMP_DIR=${TEMP:-${TMP:-${TMPDIR:-/tmp}}}
STAMP_DIR=${STAMP_DIR//\\//}
case $OSTYPE in
    msys* | cygwin*) STAMP_DIR=$STAMP_DIR/claude/lead-edit-guard ;;
    *)
        STAMP_DIR=${STAMP_DIR%/}/claude-$UID
        [[ -e $STAMP_DIR || -L $STAMP_DIR ]] || mkdir -m 700 "$STAMP_DIR" 2>/dev/null
        if [[ -d $STAMP_DIR && ! -L $STAMP_DIR && -O $STAMP_DIR ]] && chmod 700 "$STAMP_DIR" 2>/dev/null; then
            STAMP_DIR=$STAMP_DIR/lead-edit-guard
        else
            STAMP_DIR=
        fi
        ;;
esac
if [[ -n $STAMP_DIR && $SID =~ ^[A-Za-z0-9_-]+$ ]]; then
    STAMP=$STAMP_DIR/$SID
fi
printf -v NOW '%(%s)T' -1
WHEN=0
LAST_ROOT=''
SEEN=''
if [[ -n $STAMP && -f $STAMP ]]; then
    {
        IFS= read -r WHEN
        IFS= read -r LAST_ROOT
        IFS= read -r SEEN
    } <"$STAMP" 2>/dev/null
    [[ $WHEN =~ ^[0-9]+$ ]] || WHEN=0
    if [[ $LAST_ROOT == "$ROOT_KEY" ]] && ((NOW - WHEN < 60)); then
        exit 0
    fi
    # What another checkout's rows said silences nothing here.
    [[ $LAST_ROOT == "$ROOT_KEY" ]] || SEEN=''
fi

# write_stamp <rows>: hold this check for a minute. A failure costs only the
# hold. printf, never `:`, as a failed redirect on `:` ends an sh script.
write_stamp() {
    [[ -n $STAMP ]] || return 0
    [[ -d $STAMP_DIR ]] || mkdir -p "$STAMP_DIR" 2>/dev/null
    printf '%s\n%s\n%s\n' "$NOW" "$ROOT_KEY" "$1" >"$STAMP" 2>/dev/null
}

# could_not_check <why>: the deliberate open, as a notice.
could_not_check() {
    write_stamp "$SEEN"
    echo "lead-edit-guard: $1, so this edit in $ROOT was not checked against a live lead" >&2
    exit 1
}

# jq from PATH, else in a plugin install the toolchain plugin's copy, whose
# PATH reaches the Bash tool but no other plugin's hook.
JQ=jq
if ! command -v jq >/dev/null 2>&1; then
    JQ=
    DATA=${CLAUDE_PLUGIN_DATA:-}
    DATA=${DATA//\\//}
    if [[ -n $DATA ]]; then
        for candidate in "${DATA%/}"/../toolchain-*/bin/jq.exe "${DATA%/}"/../toolchain-*/bin/jq; do
            [[ -x $candidate ]] && JQ=$candidate && break
        done
    fi
    [[ -n $JQ ]] || could_not_check "jq is not on PATH, nor in the toolchain plugin's data folder"
fi
JQ_B=()
case $OSTYPE in msys* | cygwin*) JQ_B=(-b) ;; esac

# Bounded, and retried bare when timeout cannot run (126, 127) or is
# Windows' TIMEOUT.EXE (1) (coding-bash.md § "Claude Code hooks"). 127 from
# the retry is claude itself missing; a listing that itself exits 1 runs
# twice, which a read costs nothing but time.
list_rows() {
    local rc=0
    timeout 15 claude agents --json 2>/dev/null || rc=$?
    [[ $rc -eq 1 || $rc -eq 126 || $rc -eq 127 ]] || return "$rc"
    claude agents --json 2>/dev/null
}
LISTING=$(list_rows)
RC=$?
((RC == 0)) || could_not_check "claude agents --json failed (exit $RC)"

# One line a row, other than this session's: name, pid, cwd. Backslashes go
# here because the cwd is compared as "/"-separated, and the separator is no
# whitespace, so read keeps an empty pid.
# shellcheck disable=SC2016 # $me is a jq variable
FILTER='.[] | select(.sessionId != $me)
    | select((.kind == "background" and .pid == null and .status == null
        and (.state == "blocked" or .state == "done")) | not)
    | [(.name // "(unnamed)"), (.pid // "" | tostring),
       ((.cwd // "") | gsub("\\\\"; "/"))] | join("\u001f")'
RC=0
ROWS=$(printf '%s' "$LISTING" | timeout 5 "$JQ" "${JQ_B[@]}" -r --arg me "$SID" "$FILTER" 2>/dev/null) || RC=$?
if [[ $RC -eq 1 || $RC -eq 126 || $RC -eq 127 ]]; then
    RC=0
    ROWS=$(printf '%s' "$LISTING" | "$JQ" "${JQ_B[@]}" -r --arg me "$SID" "$FILTER" 2>/dev/null) || RC=$?
fi
((RC == 0)) || could_not_check "claude agents --json did not read as a list of rows (jq exit $RC)"

LEADS=()
OTHERS=()
SEP=$'\x1f'
while IFS="$SEP" read -r name pid cwd; do
    [[ -n $cwd ]] || continue
    checkout_of "$cwd/." || continue
    [[ ${REPLY,,} == "$ROOT_KEY" || $REPLY -ef $ROOT ]] || continue
    if [[ ($name == lead-sessions || $name == 'lead-sessions '* || $name == 'lead-sessions:'* ||
        $name == lead-issues || $name == 'lead-issues '* || $name == 'lead-issues:'*) && $pid =~ ^[0-9]+$ ]]; then
        LEADS+=("$name")
    elif [[ $pid =~ ^[0-9]+$ ]]; then
        OTHERS+=("$name")
    else
        OTHERS+=("$name (no pid, so not confirmed live)")
    fi
done <<<"$ROWS"

if ((${#LEADS[@]})); then
    # The protocol by a path the refused session can Read from any repo,
    # separators as "/": the plugin's own folder, its skills/ or, for a skill
    # group loaded as a plugin in place, its root; else the account's config
    # directory, as the loggers find it.
    if [[ -n ${CLAUDE_PLUGIN_ROOT:-} ]]; then
        HANDOFF=${CLAUDE_PLUGIN_ROOT//\\//}
        HANDOFF=${HANDOFF%/}
        [[ -d $HANDOFF/skills/work-issue || ! -d $HANDOFF/work-issue ]] && HANDOFF=$HANDOFF/skills
    else
        HANDOFF=${CLAUDE_CONFIG_DIR:-}
        HANDOFF=${HANDOFF//\\//}
        HANDOFF=${HANDOFF%/}
        # shellcheck disable=SC2088 # a path for Claude to read, not for this shell
        [[ -n $HANDOFF ]] || HANDOFF='~/.claude'
        HANDOFF=$HANDOFF/skills
    fi
    HANDOFF=$HANDOFF/work-issue/references/lead-hand-off.md
    {
        printf 'lead-edit-guard: not written. A lead is landing from the main checkout at %s:' "$ROOT"
        printf ' %s;' "${LEADS[@]}"
        printf ' %s stays out of it while that session is open. Call EnterWorktree (ToolSearch loads it if it is deferred), make this edit in that worktree, and hand the branch to the lead when it is ready, by work-issue'"'"'s hand-off protocol: Read %s first, its paragraph on a branch with no issue where this work has none. The lead lands from the branch'"'"'s landReady mark, set by the PowerShell tool as that file says, never from a message alone. Do not route around this with a shell write. Ask the user instead if this session has uncommitted edits in that checkout, which a new worktree would not hold, if its working directory is in another repository, or if the lead looks finished: closing the lead'"'"'s window lifts this.\n' "$TARGET" "$HANDOFF"
    } >&2
    exit 2
fi

LIST=
if ((${#OTHERS[@]})); then
    # A here-string, never < <(...): sh starts this hook, and bash's POSIX
    # mode has no process substitution before 5.1, a parse error refusing
    # every edit.
    mapfile -t SORTED <<<"$(printf '%s\n' "${OTHERS[@]}" | sort)"
    printf -v LIST '%s; ' "${SORTED[@]}"
    LIST=${LIST%; }
fi
write_stamp "$LIST"
[[ -n $LIST && $LIST != "$SEEN" ]] || exit 0

# Plain stdout from this event never reaches Claude, so the JSON form. A jq
# that fails here costs the notice, not the edit.
CONTEXT="Other sessions are live in the main checkout at $ROOT: $LIST. An uncommitted change there can vanish under them: the repo's instructions or the commit-changes skill say how to work beside them."
# shellcheck disable=SC2016 # $c is a jq variable
"$JQ" "${JQ_B[@]}" -nc --arg c "$CONTEXT" \
    '{hookSpecificOutput: {hookEventName: "PreToolUse", additionalContext: $c}}' 2>/dev/null
exit 0
