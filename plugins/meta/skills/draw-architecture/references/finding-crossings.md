# Finding what crosses

Read at step 2 of `draw-architecture`, and at step 8 to rerun a file's
sources. It holds the question each kind of crossing answers, and the
greps that answered them for two stacks, a Tauri 2 app (observed
2026-11-21) and a one-runtime Express server (observed 2026-12-11).
**For any other stack the questions hold and the patterns do not**: find
that stack's own names by reading its entry points, and write them into
the file's sources section, so the next audit has them.

## The questions

Ask each of both sides. A crossing counts when the caller's side and
the answering side both show it.

| Kind | The question | What the edge label says |
| --- | --- | --- |
| A call | What does one half ask the other for, and get one answer to? | the mechanism, and the shape of the answer |
| A message | What does one half send that the other never asked for? | the mechanism, and the message names |
| A stream | What arrives in pieces while a call is still running? | the mechanism, and what is streamed |
| A load | What does one half fetch from the other with no call in the code? | the protocol, and the kinds of file |
| A start | Which programs does the project start, and does it read their output, talk to them, or neither? | how it starts each, and what it reads back |
| A file | What does it read and write outside its own folder? | the operations |
| A reach | Which hosts does it contact, and which half does the contacting? | what for, and when |
| A gate | What stops a crossing: a content security policy, a capability list, an allowlist? | no edge: a paragraph under the diagram |

**A start is three different things, and the difference is the point.**
A program started in a window of its own, whose output is never read,
can do nothing to the project; one whose output is read can; one kept
running and spoken to is a second process with a lifecycle. Label each
edge by which it is.

**A gate has no edge.** What cannot cross is said in a paragraph, such
as "the webview's own script reaches no network", with the setting that
makes it so in the sources section.

**A browser a server redirects is a party of its own.** It carries
every hop of a sign-in (the server's redirect to the identity provider,
the provider's return, the redirect back to the client), so it takes a
node and edges, though the code never calls it (observed 2026-12-11,
2.1.345).

**Grep where an object is built and passed, not only its class.** A
cache found as a class's default parameter was the wrong one: the shared
cache was built in the app factory and passed in, and a review of the
diagram caught it (observed 2026-12-11, 2.1.345).

## The worked example: a Tauri 2 app

A TypeScript frontend in a webview over a Rust core, with no server of
its own. Each row is a pattern that was run, the side it was run on,
and the kind it answered.

| Pattern | Run over | Answers |
| --- | --- | --- |
| `generate_handler!` | the Rust entry file, `src-tauri/src/lib.rs` | every command the core answers: the calls |
| `invoke(` | the frontend, `src/` | every command the frontend makes: the calls, from the other side |
| `.emit(` | the Rust source, `src-tauri/src/` | every event the core sends: the messages |
| `listen(` | the frontend | every event the frontend waits for: the messages, from the other side |
| `Channel<` | the Rust source | every command that streams its results |
| `.plugin(` and `.manage(` | the Rust entry file | the plugins that reach outside, and the state the core keeps between calls |
| the `csp` key | `src-tauri/tauri.conf.json` | the gate: what the webview may load and connect to |

**A command in `generate_handler!` with no `invoke(` naming it is dead
or called from somewhere unread**: find which before drawing it. An
`invoke(` naming a command the handler lacks fails at run time, and is
a finding to report, not to draw.

Those seven patterns gave this picture, here with the app's own names
taken out:

```mermaid
flowchart TD
    subgraph WV["Webview: src/"]
        MAIN["main.ts<br/>all app state"]
        PV["Preview pane<br/>images, PDF frame"]
    end
    subgraph CORE["app.exe: src-tauri/src/"]
        CMD["Commands<br/>lib.rs, git.rs, search.rs"]
        LSP["language_server.rs<br/>one server per language"]
        PLUG["Plugins<br/>updater, opener, dialog"]
    end
    subgraph OUT["Outside the app"]
        DISK["The user's files"]
        GIT["git.exe"]
        SRV["Language servers on PATH"]
        REL["The release feed"]
    end

    MAIN --- PV
    MAIN -->|"invoke: a command, answered Result"| CMD
    MAIN -->|"invoke: lsp_open, lsp_change"| LSP
    CMD -.->|"Channel: search matches as found"| MAIN
    LSP -.->|"events: lsp-diagnostics"| MAIN
    DISK -.->|"asset protocol: images, PDFs"| PV
    CMD <-->|"read, write, list, rename"| DISK
    CMD -->|"run: output read, no window"| GIT
    LSP <-->|"kept running, over stdio"| SRV
    PLUG -->|"updater: checked at launch"| REL

    style WV fill:transparent
    style CORE fill:transparent
    style OUT fill:transparent
```

What it shows that no single file did: four mechanisms join the webview
and the core, a command, an event, a `Channel` and the asset protocol,
so a new feature picks one of the four; and the core starts other
programs in different ways, which decides what each can do.

## The worked example: a one-runtime Express server

A Node/Express server hosted on Azure App Service, its Bicep in the
repo. It has one runtime, so no halves: each crossing is between the
process and something outside it. These patterns were run, each
confirmed by a hit or an absence (observed 2026-12-11, 2.1.345). In the
table, `\|` is Markdown's escape (GFM spec, example 200, read
2026-12-11): **pass Grep a bare `|`**, since `\|` there matches a
literal pipe, so the pattern finds nothing and says nothing.

**The verbs and names in these patterns are that app's own.** In another
repo, add `put`, `patch`, `delete` and `route` to the route pattern, run
it for each router's variable name as well as `app`, and put the repo's
fetcher and store names in place of these.

| Pattern | Run over | Answers |
| --- | --- | --- |
| `app\.(get\|post\|use\|all)\(` | the app factory | every route of this app: the calls from clients and browsers |
| `router\.use\(` | a mounted library router and its handlers | the endpoints a router serves for the app |
| `fetch\(` | `src/` | the direct outbound calls |
| `this\.fetcher\(`, `opts\.fetch \?\? fetch` | `src/` | an outbound call through an injected fetcher, which `fetch\(` misses |
| `res.redirect\(` | the sign-in handlers | not calls: hops the browser carries, a sign-in's redirects |
| the store's methods, `TableClient` | the store layer | what persists, and where |
| `new Map`, `new WeakMap` | `src/`, the app factory included | per-process caches, which no second instance shares |
| `child_process`, `writeFile` | `src/` | none there: it starts no program and writes no file |
| `@Microsoft.KeyVault`, `healthCheckPath`, the instance count | the Bicep | what the host hands the process, and how many copies run |

## Not read

Electron, a browser extension, a web frontend over an HTTP backend, a
mobile app and a Fabric workspace were not read, so this file gives no
patterns for them. A session drawing one of those answers the questions
above from that stack's own docs and entry points, and says in its
report that the patterns were found in that run.
