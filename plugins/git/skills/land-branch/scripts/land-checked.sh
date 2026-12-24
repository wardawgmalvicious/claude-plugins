#!/usr/bin/env bash
# Exit 0 only when <sha>, the reviewed head, is what a landing may write to
# <default>. The caller's next command, behind `&&`, is the push.
#
# WHY A SCRIPT: each route that writes <default> from a local clone carried
# its own one-line form of these checks, so one that compared <branch> with
# <sha> and then merged or pushed <branch> by name was found a route at a
# time. Git resolves a name again when it writes, so a peer's commit made
# after the compare landed unreviewed. Here every route runs the same checks,
# and the merge names <sha>.
#
# WHY NOT THE PUSH: a hook that scans a `git push`, or a permission rule on
# one, reads the command the session sends, and a push inside a script is
# text neither sees. So the push stays in the command, one line on every
# route, naming <sha> and never a branch:
#
#   bash land-checked.sh <route> <branch> <sha> <default> \
#     && git push origin <sha>:refs/heads/<default>
#
# The pull request merge has no route here for the same reason, and needs
# none: `gh pr merge --match-head-commit <sha>` has GitHub refuse another head.
#
# Routes, by what this tree has checked out:
#   switch      <branch>: move HEAD to <default>, then fast-forward it
#   on-default  <default>, as a main checkout whose worktree holds <branch>:
#               fast-forward it
#   push-only   anything: check, and move nothing, as under a peer who shares
#               this tree or from a linked worktree
#
# Every check runs before anything moves, so a refusal leaves HEAD and every
# ref as they were:
#   - HEAD is where the route needs it. A mover no session list shows is
#     caught here.
#   - <branch> is at <sha>, read as refs/heads/<branch>, which a tag of the
#     same name cannot answer for.
#   - <sha> holds local <default>, where the route merges, and origin/<default>
#     as last fetched, so the write is a fast-forward. Without the second, a
#     moved origin refused the push after local <default> had moved.
#
# <sha> is the full hash, as `gh pr view --json headRefOid` prints it: an
# abbreviation or a name is refused, since a name is what this exists to keep
# out of the write.
#
# Usage, from inside the tree the route names, <skill-dir> the folder holding
# this skill's SKILL.md:
#   bash <skill-dir>/scripts/land-checked.sh switch|on-default|push-only <branch> <sha> <default>
#
# stdout: one line on exit 0. stderr: why not. Exit 0 push, 1 refused with
# nothing moved, 2 cannot tell (a usage error, no git tree, a ref that is not
# there), nothing moved either, 3 stopped partway, after the checks passed:
# git refused the switch or the merge, or a peer's switch between the two
# sent the merge to their branch, so read HEAD before anything else.
#
# No -e: each failure is caught where it happens, so it gets its own exit.
set -uo pipefail

if [[ $# -ne 4 || ! $1 =~ ^(switch|on-default|push-only)$ ]]; then
    echo "usage: land-checked.sh switch|on-default|push-only <branch> <sha> <default>" >&2
    exit 2
fi
ROUTE=$1
BRANCH=$2
SHA=$3
DEFAULT=$4

# cannot <text>, refused <text>: say why on stderr, and stop with nothing moved
cannot() {
    echo "error: $1" >&2
    exit 2
}
refused() {
    echo "refused: $1" >&2
    exit 1
}

# partway <text>: the same, once HEAD or <default> may have moved
partway() {
    local on
    on=$(git branch --show-current)
    echo "error: $1; HEAD is on ${on:-no branch}, and nothing was pushed" >&2
    exit 3
}

# holds <ref>: whether <sha> contains everything <ref> does
holds() {
    git merge-base --is-ancestor "$1" "$SHA"
    case $? in
        0) return 0 ;;
        1) return 1 ;;
        *) cannot "git cannot compare $1 with $SHA" ;;
    esac
}

[[ $SHA =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]] || cannot "'$SHA' is no full commit hash"
[[ $BRANCH != "$DEFAULT" ]] || cannot "the branch to land is the default branch, $DEFAULT"
git rev-parse --show-toplevel > /dev/null 2>&1 || cannot "no git working tree here"

TIP=$(git rev-parse --verify --quiet "refs/heads/$BRANCH") || cannot "no local branch $BRANCH"
[[ $TIP == "$SHA" ]] || refused "$BRANCH is at $TIP, not $SHA"

# A clone made before the default was renamed has no local <default>, and the
# switch below then makes it from origin's, so origin's is enough.
LOCAL=0
REMOTE=0
git show-ref --verify --quiet "refs/heads/$DEFAULT" && LOCAL=1
git show-ref --verify --quiet "refs/remotes/origin/$DEFAULT" && REMOTE=1
((LOCAL || REMOTE)) || cannot "no $DEFAULT here, local or origin's"
if ((REMOTE)) && ! holds "refs/remotes/origin/$DEFAULT"; then
    refused "origin/$DEFAULT has commits $SHA lacks, so the push would be no fast-forward"
fi
if [[ $ROUTE != push-only ]]; then
    if ((LOCAL)) && ! holds "refs/heads/$DEFAULT"; then
        refused "local $DEFAULT has commits $SHA lacks, so the merge would be no fast-forward"
    fi
    # Last, so as little as possible runs between this read and the move.
    NEEDS=$DEFAULT
    [[ $ROUTE == switch ]] && NEEDS=$BRANCH
    HEAD_ON=$(git branch --show-current) || cannot "git cannot read HEAD"
    [[ $HEAD_ON == "$NEEDS" ]] || refused "HEAD is on ${HEAD_ON:-no branch}, not $NEEDS"
    if [[ $ROUTE == switch ]]; then
        git switch "$DEFAULT" >&2 || partway "git refused the switch to $DEFAULT"
    fi
    git merge --ff-only "$SHA" >&2 || partway "git refused the fast-forward"
    # A peer's switch just before the merge sends it to their branch, which
    # it fast-forwards where <sha> holds that branch, with <default> unmoved.
    git merge-base --is-ancestor "$SHA" "refs/heads/$DEFAULT" ||
        partway "HEAD moved under the merge, so $DEFAULT did not take $SHA and another branch did"
fi

echo "checked: $BRANCH is at $SHA; push that hash, to refs/heads/$DEFAULT"
