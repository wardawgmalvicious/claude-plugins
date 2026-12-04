# The server's repo

Read when setting up or working in the server's own repo. What one
client's server repo carries for the sessions that work on it, none of
it the server's code (observed 2026-12-02).

- **A list of the changes that touch several files**, in its
  `CLAUDE.md`. A tool means its registration, the end-to-end test's
  exact tool list and the README's tools table. A setting means the
  config loader, the README's settings table, `.env.example` and the
  infrastructure template, which lists every app setting, so one set by
  hand is gone after the next deploy.
- **A rule scoped to the tests**, `paths: test/**`, saying what the
  upstream mock answers and how a test steers it, so it loads only when
  a test file is opened.
- **`.claude/settings.json`** denying reads of `.env` and the upstream
  app's credential file, which `.gitignore` also excludes, and enabling
  `mcp-server-dev` at project scope beside the upstream API's own
  skills.
- **`.claude/launch.json`** with a `server` entry that runs the built
  server with `--env-file=.env` and opens `/health`, and a
  `.worktreeinclude` naming `.env`, so a worktree's server starts too.
- **A design document**, read before any change to auth, settings or
  deployment, and a runbook driven by a deploy skill only the user
  starts (`disable-model-invocation: true`), which says what to check
  before each step and waits for a yes before each write.
- **The repo root as a plugin marketplace** listing the companion
  plugin of `SKILL.md` § 5, left unversioned so each commit is a
  version; the server never reads it. What a version means where is
  `ship-plugin`'s.
