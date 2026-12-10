# claude.ai's page, for a runner

Where each control was, by its label, and what misread. Everything here
was observed on 2026-11-17 on claude.ai web, in Chrome, in one
Team-plan org, unless it names a help page or a later date. Find a control by `find`
with its label, never by coordinates kept from an earlier run: the page
changes without notice, and a label that moved is the page's news.

## Two layouts

The Help Center's 17740565 (read 2026-11-17) says **Customize** becomes
**Plugins**, one page replacing the Skills, Connectors and Plugins tabs:
Team plans from 2026-10-29, generally available 2026-11-09, Enterprise
on 2026-11-30. The Team org above still showed the old layout on
2026-11-17. The paths below are that old layout's, seen; on the new one,
look under **Plugins** › **Your plugins** for an added plugin and in the
browse list for one the org offers, the help page's words, unseen.

## Controls

| What | Where, old layout | Read by |
| --- | --- | --- |
| The org | the account button, bottom of the sidebar; its menu lists every org on the login | `find`: the label held name and org in full |
| Settings | a dialog over `/new`: `/settings/<x>` became `/new#settings/<x>` | `read_page` on the dialog's ref |
| Memory switches | Settings › Your Claude: "Search and reference chats", "Generate memory from chats" | screenshot |
| A skill or plugin added | Settings › Customize › Skills or Plugins, **Yours**: plugins at `/customize/plugins/yours`, each one's page under `/customize/plugins/yours/id/<id>` (observed 2026-11-17) | `find`, then screenshot |
| One the org offers | Skills › **Discover** › "From your organization", a "View <plugin>" button | `find` |
| Its version | the plugin's page: "From <owner>/<repo> · <version> · <n> skill · updated <when>" | `find` on the header |
| Add | the plugin's page, beside its name; then "<plugin> is installed and ready to use." | screenshot |
| Remove | Plugins › Yours › the plugin's menu › Remove, confirming "Remove plugin?" | screenshot |
| Incognito | "Use incognito" on `/new`, or `/new?incognito` in a new tab: a tab keeps its sent incognito chat (observed 2026-12-09) | the page, not the URL: "You're incognito", and "How can I help you today?" where a used chat's placeholder reads "Reply" |
| Upload | the composer's "Upload files", an `input type="file"` | `find`, then `file_upload` on its ref |
| The skill pick | type `/` and part of the name; the menu offers it, labelled `<Plugin> plugin`, hovering shows its description (observed 2026-12-01); Tab picks it | `javascript_tool` on `[role="tooltip"]`'s `textContent`: `find`, `read_page` and the screenshot cut the description near 100 characters (observed 2026-12-09) |
| Running, finished | a status element: "Claude is responding", step lines, "Claude finished the response"; "Stop response" while running | `find` |
| What the chat used | "Used in this session": `Skills: <name>`, `Uploads: <file>`; a "Loaded skill" block in the reply; under a reply, "Used <connector>" lists `Loaded skill <skill> (<plugin>)` and `Used <connector> <tool> >` rows, each `>` opening Request and Response (observed 2026-12-09); in incognito no "Used in this session" showed, by a text search or the "Activity panel" button (observed 2026-12-10) | `get_page_text`, first reply only; a later turn by `javascript_tool`; the panel by `find` on its label, then screenshot (unmeasured); the toggle by a click, then screenshot |
| The reply's markdown | the reply's own "Copy" button, under it: the page renders a fence's backticks away, and shows its language only as `pre code`'s class, `language-<lang>`, empty for none (observed 2026-12-10) | `javascript_tool`: replace `navigator.clipboard.writeText` and `write` with functions that keep the text, the originals kept, click the button, read the kept text, then put the originals back in the next call, text kept or not; no clipboard permission was asked (observed 2026-12-10) |

## Limits

- **Settings, Customize and Plugins are closed to the extension.** A
  `navigate` to `/plugins` was refused, "They are left to the user:
  Claude in Chrome cannot use them under any permission setting",
  dialogs over another page included (observed 2026-12-01, 2.1.334), so
  the Settings, memory switch, plugin, version, Add and Remove rows
  above are the user's to read and act on, never the runner's.
- **Three responses at once.** A fourth chat sent while three were
  responding was refused, "Too many responses in progress. Stop one or
  wait for one to finish" (observed 2026-11-17), so a run that batches
  chats, as one did three tabs at a time, keeps at most three
  responding.
- **Closing a tab can drop the others.** Twice, closing one tab of the
  session's group mid-run left the rest outside it, unreachable, the
  close having reported tabs remaining, once `Group is now empty
  (auto-removed).` with four open; closing all at a run's end worked
  once (observed 2026-12-09, 2.1.337). `/en/chrome` has the group close
  only at a session's end (read 2026-12-10).

## What misread

- **Switches.** Every one read `checkbox "on"`, the input's value, not
  its state: `find` called a switch on that the screenshot showed off.
- **`get_page_text` reads `<main>` on `/new`**, so it missed the
  Settings dialog; read the dialog by its ref. In a chat it read the
  first `<article>`, `Source element: <article>`, so only the first
  reply (observed 2026-12-09, 2.1.337).
- **A read can lag a click.** One `read_page` after a section click
  returned the previous section's tree while a screenshot was current:
  read again, or screenshot, before trusting it.
- **A hash change did not switch Settings sections**; a click on the
  side menu did.
- **The Skills tab opened on Discover**, not Yours: check which is
  selected before calling a skill missing.
- **The visible account label cut the plan suffix**, "(Team)", which
  the accessible label kept. A personal account's label read
  `<full name> <display name> · <plan>` (observed 2026-12-01, 2.1.334)
  and `<initial> <display name> <plan>` (observed 2026-12-10, 2.1.341),
  naming no org.
- **The code-execution setting is the org's**, "Cloud code execution
  and file creation" (13119606, read 2026-11-17); a member's settings
  search for it found nothing (observed 2026-11-17).
