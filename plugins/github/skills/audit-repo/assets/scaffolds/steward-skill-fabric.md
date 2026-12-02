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
- Never edit, regenerate or reformat a file inside a Fabric item folder,
  any folder holding a `.platform` file. The Fabric portal serializes
  those definitions from a workspace's live state, so a change made here
  is undone or deleted at the next sync. Where a failing check or a
  review comment points into one, reply with what you found and leave
  the fix to the author.
- Where a merge of the base branch conflicts inside a Fabric item folder,
  stop that merge and leave the conflict to the author in a comment: each
  side is a workspace's serialization, and only the author knows which
  workspace's state should win.
