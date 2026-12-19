#!/usr/bin/env bash
# Links existing issues to a parent as GitHub's own sub-issue link, for
# group-issues, after reading each child's current parent, and reads every
# link back. file-issues.sh links only the issues in its own manifest, so
# an issue already filed had no scripted route to a parent (2026-10-30).
#
# A READ BEFORE EVERY LINK, BECAUSE --parent REPLACES. gh issue edit
# --parent moves an issue off a parent it already has, with no warning:
# gh sets ReplaceExistingParent on every edit (cli/cli,
# pkg/cmd/issue/edit/edit.go, read 2026-10-30). So a child under another
# parent is reported, never moved, unless --move-from names that parent: a
# child has one parent, and which is the user's call. One already under the
# parent named is found, not linked again, so a rerun links nothing twice.
# Each child is read again right before its edit, since a batch's writes
# can follow its planning reads by minutes, and the read-back cannot tell a
# replaced parent from none.
#
# --move-from <n> MOVES A CHILD OFF ONE PARENT, THE ONE NAMED, for
# group-issues' split of a parent's open sub-issues, given once. A child
# whose parent is exactly this repo's <n>, by its URL, moves to the parent
# its pair names in that one edit, gh's own
# replace (edit.go sets ReplaceExistingParent: true, read 2026-11-04), and
# its read-back says "moved:"; a child under any other parent is still
# "parent differs:", nothing written. A split run by hand before the
# flag ran gh issue edit --remove-parent and then this script: eight
# children sat parentless between the two calls, and no read-back covered
# the removals (2026-11-03). A move that fails leaves the child where it
# was, and its read-back says so.
#
# EVERY ISSUE IS READ BEFORE ANY IS WRITTEN, and any refusal writes
# nothing: a closed parent or child, a child under another parent, a
# nested parent (a child with sub-issues, a child that is a parent in this
# run, or a parent that is itself a sub-issue; group-issues nests none), a
# child named twice or as its own parent, and a parent that would pass
# GitHub's 100 sub-issues (provision-board's board-contract.md). Drop the
# refused pairs, or settle them, and rerun.
#
# THE ACCOUNT IS PINNED HERE, SO A CALLER NEED NOT, as file-issues.sh pins
# its own. A caller's GH_TOKEN is kept. With none set, the token is minted
# for git config user.name in the working directory: a script's gh is
# whatever it inherits or PATH finds first, and the raw gh.exe answers as
# the keyring's active account, which may be another identity. A caller
# needing no pin line mattered in a worktree session, whose guard refused
# any export GH_TOKEN="$(...)" before Claude Code 2.1.345 (2.1.317,
# 2026-11-03). gh reads an empty GH_TOKEN as unset, so one set empty, a
# caller's pin that failed, stops the run, as does a mint that prints
# nothing. Then it refuses unless gh acts as the account user.name names,
# as every board skill checks: an issue linked as another account is
# linked under the wrong name, with no error.
#
# Usage, from a checkout of the repo, a worktree's or the main one:
#   link-parents.sh --repo <owner/name> [--dry-run] [--move-from <n>] <parent>:<child>[,<child>...] ...
#
# --dry-run reads and reports, and writes nothing. stdout: "would link:"
# and "would move:" per link and move planned (dry run), "linked:" and
# "moved:" per link and move made and read back, the count adding moves
# under --move-from, "found:" per child already under its parent,
# "parent differs:",
# "closed:", "refused:" and "full:" per refusal, "failed:" per link that
# did not read back, and a count. A count ending "nothing written" means
# what it says; "failed:" or a late "parent differs:" comes after writes
# began, so the other "linked:" lines stand and a rerun finds them. stderr:
# progress. Exit 0 every child linked or found, 1 a refusal or a failed
# link, 2 a usage error.
set -euo pipefail

# The range ends on the line closing the exit codes' sentence, so a rewrap
# of it moves the end marker too.
usage() {
    sed -n '/^# Usage/,/ 2 a usage error\.$/p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2
    exit 2
}

REPO="" DRY=0 MOVE_FROM="" PAIRS=()
while (($#)); do
    case $1 in
    --repo)
        (($# >= 2)) || usage
        REPO=$2
        shift 2
        ;;
    --move-from)
        # A number, as a pair's are; checked here, where an empty one shows.
        # One parent a run: a second would silently replace the first.
        (($# >= 2)) || usage
        [[ -z $MOVE_FROM ]] || {
            echo "error: --move-from is given twice; a run moves off one parent" >&2
            usage
        }
        [[ $2 =~ ^[1-9][0-9]*$ ]] || {
            echo "error: --move-from '$2' is not an issue number" >&2
            usage
        }
        MOVE_FROM=$2
        shift 2
        ;;
    --dry-run)
        DRY=1
        shift
        ;;
    -*) usage ;;
    *)
        PAIRS+=("$1")
        shift
        ;;
    esac
done
[[ $REPO =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || usage
((${#PAIRS[@]})) || usage
# Numbers only: nothing from an issue's text reaches a command. No leading
# zero, since each number is also compared as a string.
declare -A PARENTS=()
for pair in "${PAIRS[@]}"; do
    [[ $pair =~ ^[1-9][0-9]*:[1-9][0-9]*(,[1-9][0-9]*)*$ ]] || {
        echo "error: '$pair' is not <parent>:<child>[,<child>...]" >&2
        usage
    }
    PARENTS[${pair%%:*}]=1
done

for tool in gh jq git; do
    command -v "$tool" >/dev/null 2>&1 || {
        echo "error: $tool not found on PATH" >&2
        exit 1
    }
done

JQ_BIN=()
case "$OSTYPE" in msys* | cygwin*) JQ_BIN=(-b) ;; esac
jqb() { jq "${JQ_BIN[@]}" "$@"; }

# The account; see the header. Before any other gh call, so a refused
# token reads nothing.
WANT=$(git config user.name) || WANT=""
if [[ -n ${GH_TOKEN+set} ]]; then
    [[ -n $GH_TOKEN ]] || {
        echo "error: GH_TOKEN is set but empty, so the caller's pin failed; nothing is linked" >&2
        exit 1
    }
else
    [[ -n $WANT ]] || {
        echo "error: no GH_TOKEN, and git config user.name names no account to pin; nothing is linked" >&2
        exit 1
    }
    GH_TOKEN=$(command gh auth token --user "$WANT") || GH_TOKEN=""
    [[ -n $GH_TOKEN ]] || {
        echo "error: gh has no token for $WANT, the account git config user.name names; nothing is linked" >&2
        exit 1
    }
    export GH_TOKEN
fi

ME=$(gh api user -q .login)
[[ -n $WANT && $ME == "$WANT" ]] || {
    echo "error: gh acts as $ME, but git config user.name names ${WANT:-no one}; a GH_TOKEN the caller sets must be that account's" >&2
    exit 1
}
echo "acting as $ME" >&2

# Each read is an assignment, never inside a command's arguments, where a
# failure would be dropped and the script go on.
declare -A INFO=()
read_issue() {
    [[ -n ${INFO[$1]:-} ]] && return 0
    INFO[$1]=$(gh issue view "$1" --repo "$REPO" --json number,state,parent,subIssuesSummary)
}
field() { jqb -r "$2" <<<"${INFO[$1]}"; }

# A parent is this repo's only by its URL: gh's parent JSON carries a
# number and a url, no repository (gh 2.103.3, 2026-11-04), and a sub-issue
# may sit under another repo's issue of the same number.
URL=https://github.com/$REPO/issues
same_repo() { [[ ${1,,} == "${URL,,}/$2" ]]; }
# parent_key <url>: KEY is the parent's number here, "foreign" for another
# repo's issue, empty for none; LABEL is how a line names it. Another repo's
# parent matches no number here, so it always differs.
parent_key() {
    KEY=${1##*/} LABEL=${1:+#${1##*/}}
    if [[ -n $KEY ]] && ! same_repo "$1" "$KEY"; then
        KEY=foreign LABEL=$1
    fi
}

MAX_SUB_ISSUES=100
# MOVES: each child planned as a move, by the parent it leaves.
declare -A SEEN=() HELD=() MOVES=()
LINKS=() BAD=0 FOUND=0
for pair in "${PAIRS[@]}"; do
    parent=${pair%%:*}
    IFS=, read -r -a kids <<<"${pair#*:}"
    read_issue "$parent"
    if [[ $(field "$parent" .state) != OPEN ]]; then
        echo "closed: #$parent, the parent; none of its children linked"
        BAD=$((BAD + 1))
        continue
    fi
    above=$(field "$parent" '.parent.number // empty')
    if [[ -n $above ]]; then
        echo "refused: #$parent is under #$above; a child of it would be nested"
        BAD=$((BAD + 1))
        continue
    fi
    # Kept per parent, since two pairs can name one parent.
    [[ -n ${HELD[$parent]:-} ]] || HELD[$parent]=$(field "$parent" '.subIssuesSummary.total // 0')
    for child in "${kids[@]}"; do
        if [[ $child == "$parent" ]]; then
            echo "refused: #$child is named as its own parent"
            BAD=$((BAD + 1))
            continue
        fi
        if [[ -n ${SEEN[$child]:-} ]]; then
            echo "refused: #$child is named twice, under #${SEEN[$child]} and #$parent"
            BAD=$((BAD + 1))
            continue
        fi
        SEEN[$child]=$parent
        read_issue "$child"
        has=$(field "$child" '.parent.number // empty')
        # By URL first: another repo's issue of the parent's number would
        # otherwise read "found", and the child never be linked.
        hasurl=$(field "$child" '.parent.url // empty')
        if [[ -n $has ]] && ! same_repo "$hasurl" "$has"; then
            echo "parent differs: #$child is under $hasurl; asked #$parent"
            BAD=$((BAD + 1))
        elif [[ $has == "$parent" ]]; then
            echo "found: #$child is under #$parent"
            FOUND=$((FOUND + 1))
        elif [[ -n $has && $has != "$MOVE_FROM" ]]; then
            echo "parent differs: #$child is under #$has; asked #$parent"
            BAD=$((BAD + 1))
        elif [[ $(field "$child" .state) != OPEN ]]; then
            echo "closed: #$child"
            BAD=$((BAD + 1))
        elif (($(field "$child" '.subIssuesSummary.total // 0') > 0)); then
            echo "refused: #$child has sub-issues of its own; no parent is nested"
            BAD=$((BAD + 1))
        elif [[ -n ${PARENTS[$child]:-} ]]; then
            echo "refused: #$child is a parent in this run; no parent is nested"
            BAD=$((BAD + 1))
        elif ((${HELD[$parent]} >= MAX_SUB_ISSUES)); then
            echo "full: #$parent would pass $MAX_SUB_ISSUES sub-issues, GitHub's limit"
            BAD=$((BAD + 1))
        else
            HELD[$parent]=$((${HELD[$parent]} + 1))
            LINKS+=("$parent:$child")
            [[ -z $has ]] || MOVES[$child]=$has
        fi
    done
done

if ((BAD)); then
    echo "0 linked, $FOUND found, $BAD refused: nothing written"
    exit 1
fi
if ((DRY)); then
    for link in "${LINKS[@]}"; do
        child=${link#*:}
        if [[ -n ${MOVES[$child]:-} ]]; then
            echo "would move: #$child from #${MOVES[$child]} to #${link%%:*}"
        else
            echo "would link: #$child under #${link%%:*}"
        fi
    done
    echo "$((${#LINKS[@]} - ${#MOVES[@]})) to link${MOVE_FROM:+, ${#MOVES[@]} to move}, $FOUND found: dry run, nothing written"
    exit 0
fi

# WAS: each child edited off a parent, by that parent, for its read-back.
LINKED=0 MOVED=0 FAILED=0 EDITED=()
declare -A WAS=()
for link in "${LINKS[@]}"; do
    parent=${link%%:*} child=${link#*:}
    if ! nowurl=$(gh issue view "$child" --repo "$REPO" --json parent -q '.parent.url // empty'); then
        echo "failed: #$child could not be read before its edit; asked #$parent"
        FAILED=$((FAILED + 1))
        continue
    fi
    parent_key "$nowurl"
    now=$KEY label=$LABEL
    # A planned move may still leave its parent; anything else changed.
    if [[ -n $now && $now != "$parent" && $now != "${MOVES[$child]:-}" ]]; then
        echo "parent differs: #$child is now under $label; asked #$parent"
        FAILED=$((FAILED + 1))
        continue
    fi
    [[ -z $now || $now == "$parent" ]] || WAS[$child]=$now
    echo "linking #$child under #$parent" >&2
    gh issue edit "$child" --repo "$REPO" --parent "$URL/$parent" >/dev/null ||
        echo "warning: the edit of #$child failed; its read-back reports it" >&2
    EDITED+=("$link")
done

# The read-back is the check: an edit that failed reads here as what the
# issue now holds. A read that fails is reported, not fatal, so every link
# after it is still counted.
for link in "${EDITED[@]}"; do
    parent=${link%%:*} child=${link#*:}
    if ! goturl=$(gh issue view "$child" --repo "$REPO" --json parent -q '.parent.url // empty'); then
        echo "failed: #$child could not be read back; asked #$parent"
        FAILED=$((FAILED + 1))
        continue
    fi
    parent_key "$goturl"
    got=$KEY label=$LABEL
    if [[ $got == "$parent" && -n ${WAS[$child]:-} ]]; then
        echo "moved: #$child from #${WAS[$child]} to #$parent"
        MOVED=$((MOVED + 1))
    elif [[ $got == "$parent" ]]; then
        echo "linked: #$child under #$parent"
        LINKED=$((LINKED + 1))
    else
        echo "failed: #$child reads under ${label:-no parent}; asked #$parent"
        FAILED=$((FAILED + 1))
    fi
done
echo "$LINKED linked${MOVE_FROM:+, $MOVED moved}, $FOUND found, $FAILED failed"
((FAILED == 0)) || exit 1
