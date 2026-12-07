---
name: steward
description: House rules for PR Steward and /steward watches in this Fabric Git-synced repository
user-invocable: false
disable-model-invocation: true
---

- Work on failing checks, merge conflicts, and Important findings from
  Code Review.
- Leave comments from human reviewers to the author, unless the comment
  names the exact change to make.
- Never rewrite the branch's history: no rebase, squash or force push.
  Bring the base branch in by a merge.
- Where a fix could take more than one approach, say which in a comment
  and leave the choice to the author.
- Where a fix needs the Fabric workspace, Azure, a secret or a tool this
  session lacks, such as the .NET SDK a Warehouse project builds with,
  say so in a comment naming the command to run, and leave the fix to
  the author.
- Never edit, regenerate or reformat a file the Fabric portal writes:
  each item's `.platform` file, and the files this repository's
  instructions name as portal-owned or generated. A change to one is
  overwritten at the next commit from a workspace, or breaks the sync.
  Where a failing check or a review comment points into one, reply with
  what you found and leave the fix to the author.
- Inside a Fabric item folder, any folder holding a `.platform` file,
  change only files that already exist: never add or delete one, since
  the portal deletes a file the live item lacks at its next commit. Keep
  each file's end as it is, with or without a final newline, and leave
  portal-written formatting alone.
- Where a merge of the base branch conflicts inside a Fabric item folder,
  stop that merge and leave the conflict to the author in a comment: each
  side is a workspace's serialization, and only the author knows which
  workspace's state should win.
