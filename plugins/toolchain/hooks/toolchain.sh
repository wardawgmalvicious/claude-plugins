#!/usr/bin/env bash
# toolchain.sh — SessionStart hook, shipped in the toolchain plugin's
# hooks/hooks.json: makes jq and uv available to the skills and hooks of the
# plugins that list this one as a dependency, checks gh, and names a clone
# whose pre-commit hooks are not installed.
#
# PER TOOL. jq and uv: a copy already on PATH is the user's and wins, and
# nothing is fetched. Else a copy in this plugin's data folder,
# ${CLAUDE_PLUGIN_DATA}/bin, at the version tools.lock pins, is used. Else
# that version is downloaded for this platform, its SHA-256 checked against
# tools.lock, run once with --version, and saved there. gh is checked, never
# fetched: on PATH, and signed in by `gh auth token --no-refresh`, which
# prints the stored token. Without the flag gh first refreshes an expiring
# credential near its expiry, which rotates it (gh_signed_in says more).
# pwsh is not checked: a skill that needs it says so itself, and on Windows
# scripts/setup-windows.ps1 lists it. Nor is az: plugins that never call it
# depend on this one too, git among them, so the fabric plugin, whose skills
# do, checks it in its own SessionStart hook, fabric-az-check.sh.
#
# HOW THE TOOLS ARE FOUND. When it used the data folder, it appends the
# folder to PATH through CLAUDE_ENV_FILE, which reaches the Bash tool's
# commands for the rest of the session (hooks docs, "Persist environment
# variables", read 2026-11-18). Never the PowerShell tool's, on any OS:
# the unescaped $PATH the line needs makes Claude Code pass PowerShell none
# of the file's variables, other hooks' included, and on Windows it passes
# none whose value holds / or \ either (same section, read 2026-12-01). So
# the line is written only when the data folder was used, and a machine
# with both tools writes nothing. Another plugin's hook does not see that
# PATH, nor does a hook in settings: a probe session with jq off PATH found
# this jq from the Bash tool and none from a second plugin's PreToolUse
# hook (2.1.327, 2026-11-18). So such a hook looks in <its data
# folder>/../toolchain-*/bin itself, as the fabric plugin's edit gate does;
# the folder is toolchain-<marketplace>, or toolchain-inline under
# --plugin-dir. Nor does an MCP server see it: Claude Code starts a stdio
# server's command, and runs an http server's headersHelper, with the
# environment it started with. In probes, a --mcp-config server's helper
# ran twice before a hook wrote such a line and twice after, and a stdio
# server's command once before and once after, each finding none of the
# folder where the Bash tool found it (2.1.333, 2026-12-01; the stdio
# probe on Windows).
#
# QUIET WHEN ALL IS WELL. With every tool present it prints nothing. Else
# one JSON object: systemMessage, for the user, says what it fetched and
# where, or what is missing and its install line; additionalContext says
# the same to Claude, so a skill needing the tool can say why it fails. A
# compaction repeats the context and not the message.
#
# SEVERAL OWED ON WINDOWS. Where two or more lines name an install or a
# sign-in, a closing line names scripts/setup-windows.ps1 by its full path,
# with -Install, to run from a terminal outside Claude: it installs the
# tools these plugins share, Git, gh and pwsh included, in order and for
# the user alone; az stays fabric-az-check.sh's. The lines stay, since
# each says what was fetched and why. One line owed stays one line, as an
# install line is shorter than the script's.
#
# WHEN A COPY IN bin/ SPEAKS. A fetch says that the Bash tool alone finds
# the tool, on every OS, with the install line that puts it everywhere. A
# later session reusing that copy stays quiet, unless nothing on Claude
# Code's own PATH answers for the tool and the project's .mcp.json runs one
# of its binaries: that server fails every session, so the hook says so
# every session, naming the file (the user's call, 2026-12-01). The
# hook runs with the environment those servers get, so its own type -P
# answers what they find. The file is read once, and only where a tool is
# off PATH, so a machine with both tools pays nothing. Servers at user
# scope or from a plugin are not read.
#
# A CLONE WITHOUT ITS PRE-COMMIT HOOKS. Where the project root holds
# .pre-commit-config.yaml and the clone's hooks folder lacks any of the
# hooks `pre-commit install` installs for it, one line names
# `pre-commit install --install-hooks`, worded by what is missing and
# with a `-t <type>` for each missing type but a lone pre-commit, since
# pre-commit before 2.18.0 ignores default_install_hook_types, with
# `uv tool install pre-commit` and `uv tool update-shell` before it where
# pre-commit is not on PATH: once a repo carries the config, every clone
# owes the install, and without it a stage runs only where CI names it (the
# user's call, 2026-12-03). It is silent only where every one of those
# hooks is in place: a clone made before the config added pre-push holds
# the pre-commit hook alone, and pushes it never checks (a third
# review, 2026-12-04). They are the types the config's top-level
# default_install_hook_types lists, read by builtins, else pre-commit,
# and none for an explicit [], which installs nothing: a config naming
# only pre-push or commit-msg never gets a pre-commit hook, so looking
# for that one alone named an install that never cleared the line (the
# catalog's review, 2026-12-04). A type other than
# pre-commit counts only where pre-commit wrote it, by its template's
# "# File generated by pre-commit" line, since `git lfs install` writes a
# pre-push hook of its own (a second review, 2026-12-04); under
# core.hooksPath, where nothing can write that line (the catalog's review
# of its pull request, 2026-12-04), any listed type counts, pre-commit
# included, where its hook calls pre-commit (runs_precommit says why).
# The hooks folder is core.hooksPath where set, since git runs no hook
# from .git/hooks then, so a hook left there from before the setting
# proves nothing (the catalog's review); git is spawned once, in a
# project with the config only, to read it. Where it is unset, the
# folder is found by file tests:
# .git/hooks, or, where .git is a file, as in a linked worktree or a
# submodule, the hooks folder of the directory its gitdir: line names, or
# of the one that directory's commondir file names, where a worktree's
# hooks sit. While core.hooksPath is set, pre-commit install refuses to
# run ("Cowardly refusing to install hooks with core.hooksPath set",
# 2026-11-03), so every listed hook in that folder that names pre-commit
# keeps the check silent, and one missing names the setting instead,
# with a -t for every listed type, as .git/hooks takes over once it is
# unset. The line counts
# toward the Windows closing line only where pre-commit itself is missing,
# which setup-windows.ps1 installs. A hook pre-commit installed runs by the
# Python it was installed from, so it checks each commit even with
# pre-commit off PATH (its hook script, pre-commit 4.7.0, read
# 2026-12-03), and uv warns where its tool folder is off PATH, which
# `uv tool update-shell` mends (uv's docs, concepts/tools, read
# 2026-12-03).
#
# NEVER BLOCKS. SessionStart cannot block, and every path exits 0, a failed
# download included, which leaves the tool missing and names its install
# line. A download lands in a folder of its own under the data folder and is
# renamed into bin/ only once checked, so two sessions starting together
# each end with a whole binary; a run the hook's timeout killed leaves a
# folder the next fetch removes once it is ten minutes old.
#
# OPT OUT: the plugin's `fetch` option, set false in /config, fetches
# nothing and names the install line instead.
#
# PORTABLE BASH. macOS's /bin/bash is 3.2, so no associative arrays, no
# mapfile, and no "${arr[@]}" under set -u on an array that can be empty:
# the messages are strings, and PC_TYPES holds a type wherever it is
# expanded, its count read first. As
# fabric-edit-gate.sh does, the first lines re-run it under bash where `sh`
# is dash. On Windows with no Git for Windows, Claude Code runs the command
# in PowerShell, where `sh` is not found: a `hook error` notice each
# session, and nothing fetched.
#
# Test seams: TOOLCHAIN_LOCK names another lock file; OSTYPE, which bash
# takes from the environment where set, stands in for another platform;
# LOCALAPPDATA, for winget's folder; and SYSTEMROOT, for Windows' tar.exe.

if [ -z "${BASH_VERSION:-}" ]; then
    command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"
    exit 0
fi
set -uo pipefail

INPUT=$(cat)
HOOK_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCK=${TOOLCHAIN_LOCK:-$HOOK_DIR/tools.lock}

SOURCE=startup
[[ $INPUT =~ \"source\"[[:space:]]*:[[:space:]]*\"([a-z]+)\" ]] && SOURCE=${BASH_REMATCH[1]}

case "${OSTYPE:-}" in
    linux*) OS=linux ;;
    darwin*) OS=macos ;;
    msys* | cygwin* | win32*) OS=windows ;;
    *) OS=other ;;
esac
case "${HOSTTYPE:-}" in
    x86_64 | amd64) ARCH=x86_64 ;;
    aarch64 | arm64) ARCH=aarch64 ;;
    *) ARCH=other ;;
esac
EXE=
[[ $OS == windows ]] && EXE=.exe

# C:\Work\x or C:/Work/x -> /c/Work/x, for Git Bash's PATH; a POSIX path
# passes unchanged. Windows only reaches the ${,,} expansion, which bash 3.2
# would refuse. posix_path sets POSIX_PATH, with no subshell, which forks
# on Windows: the pre-commit check runs it every session.
posix_path() {
    local p=${1//\\//} d
    if [[ $OS == windows && $p =~ ^([A-Za-z]):(/.*)?$ ]]; then
        d=${BASH_REMATCH[1]}
        p="/${d,,}${BASH_REMATCH[2]}"
    fi
    POSIX_PATH=$p
}
to_posix() {
    posix_path "$1"
    printf '%s' "$POSIX_PATH"
}

# /c/Work/x -> C:\Work\x, for a path the user pastes into PowerShell. Called
# on Windows only, as bash 3.2 would refuse the ${^^} expansion.
to_windows() {
    local p=$1
    if [[ $p =~ ^/([A-Za-z])(/.*)?$ ]]; then
        p="${BASH_REMATCH[1]^^}:${BASH_REMATCH[2]}"
    fi
    printf '%s' "${p//\//\\}"
}

DATA=${CLAUDE_PLUGIN_DATA:-}
[[ -n $DATA ]] || exit 0
DATA=$(to_posix "$DATA")
DATA=${DATA%/}
BIN=$DATA/bin

# gh's Windows line asks for winget's per-user install, its portable zip,
# which needs no admin: by default winget picks the machine-wide MSI, which
# does, and fails without it (winget show, both 2.106.0, 2026-11-30).
install_line() {
    case "$1-$OS" in
        jq-windows) echo 'winget install jqlang.jq' ;;
        uv-windows) echo 'winget install astral-sh.uv' ;;
        gh-windows) echo 'winget install --id GitHub.cli --exact --scope user' ;;
        *-macos) echo "brew install $1" ;;
        jq-linux) echo 'sudo apt install jq, or your package manager'"'"'s jq' ;;
        uv-linux) echo 'curl -LsSf https://astral.sh/uv/install.sh | sh' ;;
        gh-linux) echo 'https://github.com/cli/cli#installation' ;;
        *) echo "install $1 and put it on PATH" ;;
    esac
}

# lock_row <tool>: sets VERSION, URL and SHA for this platform.
lock_row() {
    local tool ver plat url sha
    [[ -r $LOCK ]] || return 1
    while read -r tool ver plat url sha; do
        [[ $tool == "$1" && $plat == "$OS-$ARCH" ]] || continue
        VERSION=$ver URL=$url SHA=${sha%$'\r'}
        return 0
    done <"$LOCK"
    return 1
}

# The binaries a tool's release holds, each saved to bin/.
binaries_of() {
    case "$1" in
        uv) echo 'uv uvx' ;;
        *) echo "$1" ;;
    esac
}

pinned_present() { # <tool>: bin/ holds every binary at the pinned version
    local name stamp=
    for name in $(binaries_of "$1"); do
        [[ -f $BIN/$name$EXE ]] || return 1
    done
    [[ -r $BIN/.$1.version ]] && stamp=$(<"$BIN/.$1.version")
    [[ ${stamp%$'\r'} == "$VERSION" ]]
}

# ONE DEADLINE FOR EVERY DOWNLOAD. hooks.json allows 120 s, and a hook the
# timeout kills prints nothing, so no install line. curl restarts
# --max-time on each retry and counts a timeout as transient (its manual,
# 8.21.0), so --retry-max-time keeps retries to a quick failure, a 5xx, and
# each download gets what is left of 100 s, less 12 for unpacking and
# checking. Exit 28 is curl's own timeout code.
DEADLINE=$((SECONDS + 100))
download() { # <url> <dest>
    local left=$((DEADLINE - SECONDS - 12))
    ((left >= 10)) || return 28
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL --proto '=https' --proto-redir '=https' --retry 2 --retry-max-time 10 \
            --connect-timeout 10 --max-time "$left" -o "$2" "$1"
    elif command -v wget >/dev/null 2>&1; then
        # wget's --timeout bounds each stalled read, not the download, so
        # timeout holds it to the deadline; 126 or 127, timeout would not
        # run, retries it bare.
        local rc=0
        timeout "$left" wget -q --https-only --tries=1 --timeout=20 -O "$2" "$1" || rc=$?
        [[ $rc -eq 124 ]] && return 28
        [[ $rc -eq 126 || $rc -eq 127 ]] || return "$rc"
        wget -q --https-only --tries=1 --timeout=20 -O "$2" "$1"
    else
        return 127
    fi
}

sha256_of() {
    local out
    if command -v sha256sum >/dev/null 2>&1; then
        out=$(sha256sum "$1") || return 1
    elif command -v shasum >/dev/null 2>&1; then
        out=$(shasum -a 256 "$1") || return 1
    else
        return 127
    fi
    printf '%s' "${out%% *}"
}

# unpack_zip <dir> <zip>: unpacks <zip>, a file in <dir>, there. Windows' own
# tar.exe, a BSD tar, reads a zip; Git Bash's tar, a GNU one, does not, so
# it is called by its full path. unzip is the fallback alone: Git for
# Windows v2.56.1(2) dropped it, and its maintainer says not to rely on it
# (git-for-windows/git issue 6585, read 2026-12-22). It runs in <dir> on the
# bare name, so no argument is a path Git Bash has to convert, which a
# user's MSYS2_ARG_CONV_EXCL would stop.
unpack_zip() {
    posix_path "${SYSTEMROOT:-C:/Windows}"
    (cd "$1" && "$POSIX_PATH/System32/tar.exe" -xf "$2") 2>/dev/null ||
        unzip -q -o "$1/$2" -d "$1" 2>/dev/null
}

# unpacked <dir> <file>: the path of <file> at the top of <dir> or one
# folder down, where a tarball unpacks (uv-<target>/uv).
unpacked() {
    local d
    for d in "$1" "$1"/*; do
        [[ -f $d/$2 ]] && printf '%s' "$d/$2" && return 0
    done
    return 1
}

# fetch <tool>: sets WHY on failure, and KEPT when the download could not
# replace a copy already in bin/, which then stands.
fetch() {
    local tool=$1 tmp file got name src rc
    WHY=
    KEPT=0
    if ! lock_row "$tool"; then
        WHY="no pinned build for $OS-$ARCH"
        return 1
    fi
    if pinned_present "$tool"; then
        return 0
    fi
    [[ -d $DATA/tmp ]] && find "$DATA/tmp" -mindepth 1 -maxdepth 1 -mmin +10 -exec rm -rf {} + 2>/dev/null
    tmp=$DATA/tmp/$$-$tool
    rm -rf "$tmp"
    if ! mkdir -p "$tmp" "$BIN" 2>/dev/null; then
        WHY="cannot create $tmp"
        return 1
    fi
    file=$tmp/${URL##*/}
    download "$URL" "$file"
    rc=$?
    if [[ $rc -eq 127 ]]; then
        WHY="neither curl nor wget is on PATH"
    elif [[ $rc -ne 0 ]]; then
        WHY="the download failed (exit $rc): $URL"
    elif ! got=$(sha256_of "$file"); then
        WHY="no sha256sum or shasum to check it with"
    elif [[ $got != "$SHA" ]]; then
        WHY="its SHA-256 did not match tools.lock, so it was discarded"
    fi
    if [[ -n $WHY ]]; then
        rm -rf "$tmp"
        return 1
    fi
    case "$file" in
        *.tar.gz) tar -xzf "$file" -C "$tmp" 2>/dev/null || WHY="tar could not unpack ${file##*/}" ;;
        *.zip) unpack_zip "$tmp" "${file##*/}" || WHY="neither Windows' tar.exe nor unzip could unpack ${file##*/}" ;;
        *) mv -f "$file" "$tmp/$tool$EXE" ;;
    esac
    # Every binary runs before any moves: uvx finds uv beside itself, so a
    # uvx checked after uv left the folder exits non-zero (2026-11-18).
    for name in $(binaries_of "$tool"); do
        [[ -n $WHY ]] && break
        if ! src=$(unpacked "$tmp" "$name$EXE"); then
            WHY="${file##*/} holds no $name$EXE"
        elif ! chmod +x "$src" 2>/dev/null || ! "$src" --version >/dev/null 2>&1; then
            WHY="the downloaded $name$EXE would not run, perhaps blocked by antivirus"
        fi
    done
    for name in $(binaries_of "$tool"); do
        [[ -n $WHY ]] && break
        src=$(unpacked "$tmp" "$name$EXE")
        # A rename within the data folder: the binary appears whole or not
        # at all. A move that fails, on a permission or an antivirus lock,
        # keeps the copy already there, which may be an older version, so
        # no version stamp is written and the next session fetches again.
        if ! mv -f "$src" "$BIN/$name$EXE" 2>/dev/null; then
            if [[ -f $BIN/$name$EXE ]]; then
                KEPT=1
            else
                WHY="cannot write $BIN/$name$EXE"
            fi
        fi
    done
    rm -rf "$tmp"
    [[ -z $WHY ]] || return 1
    ((KEPT)) || printf '%s\n' "$VERSION" >"$BIN/.$tool.version" 2>/dev/null
    return 0
}

# gh_signed_in: whether gh holds a login, which needs no refresh. From 2.108.0
# a browser sign-in gets an expiring credential by default, and `gh auth
# token` refreshes a near-expiry one before printing it; a refresh rotates
# the stored credential, so a kill in the middle of one can lose the login
# (gh auth token --help, 2.108.0, read 2026-12-22). So gh is asked with
# --no-refresh, bounded, then again unbounded where timeout cannot run (126,
# 127) or is Windows' TIMEOUT.EXE (1), the flag still on, since the hook's own
# timeout can cut a refresh off too. gh is asked bare only where it calls the
# flag unknown: a gh older than 2.103.0, which holds no refresh to cut off
# (its token.go, 2.102.0, read 2026-12-23), so that call keeps the bound
# wherever timeout runs, as a locked keyring can hold gh for a minute.
# WHAT A YES MEANS: a login is stored, not that GitHub still takes it. An
# expired one whose refresh GitHub refuses prints its old token under
# --no-refresh, exit 0 (token.go, 2.108.0), and only a refresh would tell.
gh_signed_in() {
    local rc=0 err bound=(timeout 10)
    err=$("${bound[@]}" gh auth token --no-refresh 2>&1 >/dev/null) || rc=$?
    if [[ $err != *'unknown flag'* && ($rc -eq 1 || $rc -eq 126 || $rc -eq 127) ]]; then
        bound=(command)
        rc=0
        err=$(gh auth token --no-refresh 2>&1 >/dev/null) || rc=$?
    fi
    [[ $rc -ne 0 && $err == *'unknown flag'* ]] || return "$rc"
    "${bound[@]}" gh auth token >/dev/null 2>&1
}

# gh_unlinked: winget's per-user gh is installed, but off this PATH.
# That install keeps gh.exe in its package folder and puts it on PATH by a
# link in WinGet\Links, which an upgrade can delete while reporting success
# (observed 2026-11-02). `winget install` then answers already
# installed and changes nothing, and `install --force` makes no link; an
# uninstall, then the install, puts it back, and gh's sign-ins survive in
# its own store (observed 2026-11-30). A gh.exe still on PATH is no
# lost link, but a gh that will not run. The link still there means this
# process's PATH predates the one winget wrote, as after a first portable
# install: a restart mends that, a reinstall never would. So does the
# package folder on the user's PATH with no link: winget puts it there
# when it cannot make the link (winget-cli's PortableInstaller.cpp, read
# 2026-12-03). A hash lookup and file tests, all builtins, so the healthy
# path, which never calls it, pays nothing; only a missing link spawns
# reg, to read the user's PATH, and a failed read keeps the uninstall.
# Both restart lines fall back to the uninstall, then the install, from a
# terminal outside Claude, then a restart: the desktop app's shells run in
# its MSIX package, whose HKCU writes stay private to it (observed
# 2026-11-12), so a PATH written from one may reach no new session, and
# an install alone answers already installed where winget's record is real.
gh_unlinked() {
    local wg user_path reinstall outside
    [[ $OS == windows && -n ${LOCALAPPDATA:-} ]] || return 1
    type -P gh.exe >/dev/null 2>&1 && return 1
    wg=${LOCALAPPDATA//\\//}/Microsoft/WinGet
    [[ -f $wg/Packages/GitHub.cli_Microsoft.Winget.Source_8wekyb3d8bbwe/bin/gh.exe ]] || return 1
    # Backticks keep a copied command clear of the comma after it, and the
    # install runs even where the uninstall finds no record: one the
    # package kept private reads as none from outside it.
    reinstall="\`winget uninstall --id GitHub.cli --exact\`, then \`$(install_line gh)\` even if the uninstall finds nothing"
    outside="if gh is still missing after that, run $reinstall, from a terminal outside Claude, then restart Claude Code and the terminal or app it was started from again"
    if [[ -L $wg/Links/gh.exe || -e $wg/Links/gh.exe ]]; then
        GH_FIX="gh is installed and winget's link to it is in place, but this session's PATH predates winget adding its Links folder: restart Claude Code, and the terminal or app it was started from; $outside"
        return 0
    fi
    # MSYS2_ARG_CONV_EXCL keeps Git Bash from turning /v into a path.
    user_path=$(MSYS2_ARG_CONV_EXCL='*' reg query 'HKCU\Environment' /v Path 2>/dev/null) || user_path=
    if [[ ${user_path,,} == *'github.cli_microsoft.winget.source_8wekyb3d8bbwe\bin'* ]]; then
        GH_FIX="gh is installed and winget put its folder on your PATH, as it does when it cannot make its link, but this session's PATH predates that: restart Claude Code, and the terminal or app it was started from; $outside"
    else
        GH_FIX="gh is installed, but winget's link that puts it on PATH is gone, and an install alone answers already installed: put it back with $reinstall"
    fi
}

opted_out() {
    case "${CLAUDE_PLUGIN_OPTION_FETCH:-true}" in
        false | False | FALSE | 0 | no) return 0 ;;
        *) return 1 ;;
    esac
}

# mcp_runs <tool>: the project's .mcp.json names one of the tool's binaries
# as a word of a JSON string, at its start or after a space, |, ;, & or (,
# and before a space or its end: a stdio server's "command": "uvx", an
# argument "uvx" after "cmd", "/c", or a helper's "gh auth token | jq -R".
# A binary after / or \ is a full path, the user's own copy, so not one.
# CLAUDE_PROJECT_DIR is the session's project root, set for every hook.
MCP_READ=0
MCP_JSON=
mcp_runs() {
    local name re file
    if ((! MCP_READ)); then
        MCP_READ=1
        if [[ -n ${CLAUDE_PROJECT_DIR:-} ]]; then
            file=$(to_posix "$CLAUDE_PROJECT_DIR")
            file=${file%/}/.mcp.json
            # read -d '' reads to the end and returns 1 there.
            [[ -r $file ]] && IFS= read -r -d '' MCP_JSON <"$file"
        fi
    fi
    [[ -n $MCP_JSON ]] || return 1
    for name in $(binaries_of "$1"); do
        re="\"([^\"]*[[:space:]|;&(])?$name(\\.exe)?([[:space:]][^\"]*)?\""
        [[ $MCP_JSON =~ $re ]] && return 0
    done
    return 1
}

# precommit_hook_types <config>: sets PC_TYPES to the hook types
# `pre-commit install` installs for the config, its top-level
# default_install_hook_types as a flow list ([a, b]), on the key's line
# or starting on a later one and spanning lines, or a block list (- a),
# quotes and comments dropped; pre-commit where it names none, and no
# type at all for an explicit [], for which the install writes nothing.
# Modes: 0 before the key, 1 its value not yet begun, 2 inside a flow
# list, 3 inside a block list.
precommit_hook_types() {
    local line item flow='' mode=0
    PC_TYPES=()
    while IFS= read -r line || [[ -n $line ]]; do
        line=${line%$'\r'}
        if ((mode == 0)); then
            [[ $line == default_install_hook_types:* ]] || continue
            line=${line#default_install_hook_types:}
            mode=1
        fi
        line=${line%%#*}
        if ((mode == 2)); then
            flow+=" $line"
            [[ $line == *']'* ]] && break
            continue
        fi
        if ((mode == 1)); then
            [[ $line =~ ^[[:space:]]*$ ]] && continue
            if [[ $line =~ ^[[:space:]]*\[ ]]; then
                mode=2
                flow=$line
                [[ $line == *']'* ]] && break
                continue
            fi
            [[ $line =~ ^[[:space:]]*- ]] || break
            mode=3
        fi
        if [[ $line =~ ^[[:space:]]*-[[:space:]]*[\"\']?([A-Za-z-]+) ]]; then
            PC_TYPES+=("${BASH_REMATCH[1]}")
            continue
        fi
        [[ $line =~ ^[[:space:]]*$ ]] && continue
        break
    done <"$1"
    if ((mode == 2)) && [[ $flow =~ \[([^]]*)\] ]]; then
        item=${BASH_REMATCH[1]}
        item=${item//[[:space:]\"\']/}
        IFS=, read -r -a PC_TYPES <<<"$item"
        return 0
    fi
    ((${#PC_TYPES[@]})) || PC_TYPES=(pre-commit)
}

# pc_installed <file>: a hook pre-commit wrote, by the line its template
# carries near the top, after any shebang a user prepended: git lfs
# install's pre-push hook, or Gerrit's commit-msg, is no sign of it.
pc_installed() {
    local l n=0
    [[ -f $1 ]] || return 1
    while ((n++ < 5)) && IFS= read -r l; do
        [[ $l == '# File generated by pre-commit'* ]] && return 0
    done <"$1"
    return 1
}

# runs_precommit <file>: a hook that names pre-commit, by the word on a
# line that is no comment (.pre-commit-config.yaml and pre-commit.local
# are not it): a test of naming, not of calling, so an echo of the word
# passes and python -m pre_commit does not. Under core.hooksPath, where
# pre-commit install refuses, this is the test: a hook git lfs install
# writes there, of any of its releases, a husky or Gerrit stub, or a
# hand-written hook that never names pre-commit is named, and each
# tighter match of git lfs's templates missed one (the user's call,
# 2026-12-04).
runs_precommit() {
    local l re='(^|[^A-Za-z0-9_.-])pre-commit(\.exe)?([^A-Za-z0-9_.-]|$)'
    [[ -f $1 ]] || return 1
    while IFS= read -r l || [[ -n $l ]]; do
        [[ $l =~ ^[[:space:]]*# ]] && continue
        [[ $l =~ $re ]] && return 0
    done <"$1"
    return 1
}

# precommit_unwired: the project root holds .pre-commit-config.yaml and the
# clone's hooks folder lacks any of the hooks it installs; sets PC_LINE, and
# PC_OWED where pre-commit is off PATH too. The header's "A CLONE WITHOUT
# ITS PRE-COMMIT HOOKS" says how the folder is found.
precommit_unwired() {
    local root gitdir common line raw hooks names hook_type found lead reason cmd
    PC_LINE=
    PC_OWED=0
    [[ -n ${CLAUDE_PROJECT_DIR:-} ]] || return 1
    posix_path "$CLAUDE_PROJECT_DIR"
    root=${POSIX_PATH%/}
    [[ -f $root/.pre-commit-config.yaml ]] || return 1
    if [[ -d $root/.git ]]; then
        common=$root/.git
    elif [[ -f $root/.git ]]; then
        # read returns 1 on a last line with no newline, its text still read.
        line=
        IFS= read -r line <"$root/.git"
        line=${line%$'\r'}
        [[ $line == 'gitdir: '* ]] || return 1
        posix_path "${line#gitdir: }"
        gitdir=${POSIX_PATH%/}
        [[ $gitdir == /* ]] || gitdir=$root/$gitdir
        common=$gitdir
        if [[ -f $gitdir/commondir ]]; then
            line=
            IFS= read -r line <"$gitdir/commondir"
            posix_path "${line%$'\r'}"
            line=${POSIX_PATH%/}
            if [[ $line == /* ]]; then
                common=$line
            elif [[ -n $line ]]; then
                common=$gitdir/$line
            fi
        fi
    else
        return 1
    fi
    precommit_hook_types "$root/.pre-commit-config.yaml"
    # An explicit [] installs nothing, so nothing is owed, and git is
    # never spawned.
    ((${#PC_TYPES[@]})) || return 1
    raw=
    if type -P git >/dev/null 2>&1; then
        raw=$(git -C "$root" config --type=path --get core.hooksPath 2>/dev/null) || raw=
        raw=${raw%$'\r'}
    fi
    if [[ -n $raw ]]; then
        posix_path "$raw"
        hooks=${POSIX_PATH%/}
        [[ $hooks == /* ]] || hooks=$root/$hooks
    else
        hooks=$common/hooks
    fi
    names=
    found=0
    lead='checks no commit in this clone'
    for hook_type in "${PC_TYPES[@]}"; do
        # Under core.hooksPath pre-commit install refuses, so no hook
        # there can carry its line: one that calls pre-commit counts.
        if [[ -n $raw ]]; then
            runs_precommit "$hooks/$hook_type" && found=1 && continue
        elif [[ $hook_type == pre-commit ]]; then
            [[ -e $hooks/$hook_type ]] && found=1 && continue
        else
            pc_installed "$hooks/$hook_type" && found=1 && continue
        fi
        names+=${names:+ or }$hook_type
    done
    [[ -n $names ]] || return 1
    # Worded by what is missing: "checks no commit" only where the
    # pre-commit hook is missing and no listed hook is in place, as a
    # commit-msg hook runs at each commit too.
    reason='as its git hooks are not installed'
    ((found)) && reason='as only some of its git hooks are installed'
    if ((found)) || [[ " $names " != *' pre-commit '* ]]; then
        lead="runs no $names hook in this clone"
    fi
    # Each missing type by -t, as pre-commit before 2.18.0 ignores
    # default_install_hook_types and installs pre-commit alone (its
    # CHANGELOG, read 2026-12-04). With core.hooksPath set, every listed
    # type: once it is unset, git reads .git/hooks, which may lack more.
    cmd='pre-commit install --install-hooks'
    if [[ -n $raw ]]; then
        if [[ ${#PC_TYPES[@]} -gt 1 || ${PC_TYPES[0]} != pre-commit ]]; then
            for hook_type in "${PC_TYPES[@]}"; do cmd+=" -t $hook_type"; done
        fi
    elif [[ $names != pre-commit ]]; then
        cmd+=" -t ${names// or / -t }"
    fi
    if [[ -n $raw ]]; then
        PC_LINE="this project's .pre-commit-config.yaml $lead: core.hooksPath is set, to $raw, which holds no $names hook that calls pre-commit, and pre-commit install refuses to run while it is set; whether to unset it is the repo's call, and \`$cmd\` in the project's root follows"
        return 0
    fi
    if type -P pre-commit >/dev/null 2>&1; then
        PC_LINE="this project's .pre-commit-config.yaml $lead, $reason: run \`$cmd\` in the project's root"
    else
        PC_OWED=1
        PC_LINE="this project's .pre-commit-config.yaml $lead, $reason, and pre-commit is not on PATH: install it with \`uv tool install pre-commit\`, and \`uv tool update-shell\` where uv warns that its tool folder is not on PATH, then run \`$cmd\` in the project's root, by its full path in \`uv tool dir --bin\` until a new session finds it"
    fi
    return 0
}

LINES=
USED_BIN=0
FETCHED=0
OWED=0
add() { LINES="$LINES- $1"$'\n'; }
owe() { # a line naming an install or a sign-in, counted for the closing line
    add "$1"
    OWED=$((OWED + 1))
}

for TOOL in jq uv; do
    FOUND=$(type -P "$TOOL" 2>/dev/null) && [[ $(to_posix "$FOUND") != "$BIN/"* ]] && continue
    VERSION=
    # FOUND set here is bin/'s own copy on Claude Code's PATH, as in a
    # session started from another's Bash tool, so everything reaches it.
    if lock_row "$TOOL" && pinned_present "$TOOL"; then
        USED_BIN=1
        [[ -z $FOUND ]] && mcp_runs "$TOOL" &&
            owe "$TOOL is not on your PATH, only in $BIN, which the Bash tool finds and MCP servers do not: this project's .mcp.json runs $TOOL for one, which will not connect until you install it with $(install_line "$TOOL")"
        continue
    fi
    if opted_out; then
        owe "$TOOL is not on PATH, and the toolchain plugin's fetch option is off: install it with $(install_line "$TOOL")"
        continue
    fi
    if fetch "$TOOL"; then
        USED_BIN=1
        FETCHED=1
        if ((KEPT)); then
            add "downloaded $TOOL $VERSION, its SHA-256 checked, but could not replace the copy already in $BIN, perhaps held by another session or an antivirus scan, or not writable; that copy, perhaps an older version, stays for now, and the next session tries again"
            continue
        fi
        NOTE="fetched $TOOL $VERSION into $BIN, its SHA-256 checked; the Bash tool finds it there"
        if [[ -z $FOUND ]]; then
            NOTE="$NOTE, but MCP servers, other hooks and the PowerShell tool do not, so to have it everywhere: $(install_line "$TOOL")"
            mcp_runs "$TOOL" && NOTE="$NOTE. This project's .mcp.json runs $TOOL for an MCP server, which will not connect until you do"
            owe "$NOTE"
        else
            add "$NOTE"
        fi
    else
        owe "$TOOL is not on PATH and was not fetched: $WHY. Install it with $(install_line "$TOOL")"
    fi
done

if ! type -P gh >/dev/null 2>&1; then
    if gh_unlinked; then
        owe "$GH_FIX"
    else
        owe "gh is not on PATH: install it with $(install_line gh), then run gh auth login"
    fi
else
    gh_signed_in
    case $? in
        0) ;;
        124) add "gh did not answer gh auth token within 10 seconds, so whether it is signed in was not checked" ;;
        # 127 is also a gh wrapper script, ahead of gh.exe on PATH, that
        # finds no gh.exe.
        126 | 127)
            if gh_unlinked; then
                owe "$GH_FIX"
            else
                owe "gh is on PATH but would not run: reinstall it with $(install_line gh)"
            fi
            ;;
        *) owe "gh is not signed in: run gh auth login" ;;
    esac
fi

if precommit_unwired; then
    if ((PC_OWED)); then
        owe "$PC_LINE"
    else
        add "$PC_LINE"
    fi
fi

# The script ships beside hooks/, in the plugin's own scripts folder; a
# copy of the plugin without it names nothing. Git Bash's own pwd -W gives
# its Windows path: a folder under one of its mounts, as %TEMP% is at /tmp,
# reads as a POSIX path that to_windows would turn into \tmp\..., which
# PowerShell resolves against the drive's root. to_windows is the fallback
# where pwd has no -W, as in Cygwin.
SETUP=${HOOK_DIR%/*}/scripts/setup-windows.ps1
if [[ $OS == windows && $OWED -ge 2 && -f $SETUP ]]; then
    WIN_SETUP=$(cd "${SETUP%/*}" 2>/dev/null && pwd -W 2>/dev/null) || WIN_SETUP=
    if [[ $WIN_SETUP == [A-Za-z]:/* ]]; then
        WIN_SETUP=$WIN_SETUP/setup-windows.ps1
        WIN_SETUP=${WIN_SETUP//\//\\}
    else
        WIN_SETUP=$(to_windows "$SETUP")
    fi
    add "on Windows one script installs these and the other tools the plugins share, Git, gh and pwsh included, in order and for you alone: from a terminal outside Claude, run \`powershell -NoProfile -ExecutionPolicy Bypass -File \"$WIN_SETUP\" -Install\`, then restart Claude Code and the terminal or app it was started from; without -Install it only lists what is owed"
fi

if [[ $USED_BIN -eq 1 && -n ${CLAUDE_ENV_FILE:-} ]]; then
    # shellcheck disable=SC2016 # $PATH is for the Bash tool to expand
    printf 'export PATH="$PATH":%q\n' "$BIN" >>"$CLAUDE_ENV_FILE" 2>/dev/null
fi

[[ -n $LINES ]] || exit 0

json_str() {
    local s=$1
    s=${s//\\/\\\\}
    s=${s//\"/\\\"}
    s=${s//$'\r'/}
    s=${s//$'\n'/\\n}
    s=${s//$'\t'/\\t}
    printf '"%s"' "$s"
}

LINES=${LINES%$'\n'}
CONTEXT="toolchain plugin, at session start:"$'\n'"$LINES"$'\n'"Skills of the plugins that depend on it run these tools; where one is missing, name its install line rather than retry the skill's script."
printf '{'
if [[ $SOURCE != compact || $FETCHED -eq 1 ]]; then
    printf '"systemMessage":%s,' "$(json_str "toolchain:"$'\n'"$LINES")"
fi
printf '"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":%s}}\n' "$(json_str "$CONTEXT")"
exit 0
