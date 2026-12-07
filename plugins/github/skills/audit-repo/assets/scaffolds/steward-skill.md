---
name: steward
description: House rules for PR Steward and /steward watches in this repository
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
- Where a fix needs a secret, a sign-in or a tool this session lacks,
  say so in a comment naming the command to run, and leave the fix to
  the author.
