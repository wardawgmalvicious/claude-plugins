# A drift audit as a desktop session: retired

**Retired on 2026-12-05**: `lead-sessions` given `audit` runs each due
drift source's audit as a bare `claude -p` worker in a worktree the
lead makes, from a desktop session as from a terminal, asks the
worker's questions itself and lands each one's ledger rows from its own
queue, by that skill's audit mode, which says why. No session starts a
desktop child per drift source now, and the `side-session-guard` hook
refuses a brief that names only this file.

The route as it stood, with its measured runs, is in this file's
history, where this skill sits in a git checkout of its repository,
read from the skill's folder; an installed plugin's copy carries no
history:

```bash
git log --follow -p -- references/audit-session.md
```
