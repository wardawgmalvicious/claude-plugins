---
name: draw-architecture
model: inherit
effort: xhigh
disable-model-invocation: false
argument-hint: "[file]"
allowed-tools: Read Grep Glob Bash(uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/render-diagrams.py" *)
description: "Draws a repo's architecture as one Mermaid diagram in ARCHITECTURE.md, and keeps it true. The diagram is processes and boundaries: what crosses between a project's halves, such as a frontend and its backend, and what it starts or reaches outside itself, each edge labelled with what carries it, found by greps across both sides. Declines where a table serves: no crossing, fan-in or fan-out means no diagram. Renders each diagram with mermaid-cli by a bundled script and Reads the PNG before calling it done, since a diagram can parse and still draw too tall to read. Ends the file with the code the diagram is drawn from, and points the repo's CLAUDE.md or AGENTS.md at it, since nothing else loads it. Run again, it audits: rereads that code, lists where the file disagrees, and corrects it in place on a yes, never regenerating. Written for Claude Code first, a person second. Not for a flowchart of one procedure, a data model or a sequence diagram."
when_to_use: "Use when asked to draw, diagram, map or visualize a repo's or an app's architecture, for 'a visual of what's going on in this project', to write an ARCHITECTURE.md, or to check, audit or refresh one that exists: 'is ARCHITECTURE.md still true', 'the architecture diagram is out of date', 'redraw the architecture after this change'. Not to fix or restyle one Mermaid fence in another document."
---

# Draw architecture: one diagram, kept true

Draw one diagram of a repo, **processes and boundaries**: what crosses
between the project's halves, and what it starts or reaches outside
itself. Write it to `ARCHITECTURE.md` at the repo's root, or the file
the argument names, with the code it is drawn from listed at the end,
and point the repo's instruction file at it. On a repo whose file
exists, audit it against that code instead of drawing it again.

**The reader is a Claude Code session, then a person.** A session reads
one or two files well and misses what sits between them. For one Tauri
app six diagrams were drafted, and the one kept was this one: it was
drawn from greps across both halves, where each of the other five redrew
one or two files a session reads anyway (observed 2026-11-21). So this
skill draws that one and no other.

**Left alone, such a file rots.** A client repo's `ARCHITECTURE.md` was
1,143 lines after 81 commits, and stated one count as three in one
section and as nine in two others, where the repo held nine (observed
2026-11-21). The sources section and the audit are what this skill adds
against that.

Past this file, [references/finding-crossings.md](references/finding-crossings.md)
and [references/coding-markdown.md](references/coding-markdown.md); then
mermaid-cli's README and `mmdc -h`, GitHub's *Creating diagrams* by
`curl -s 'https://docs.github.com/api/article/body?pathname=/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams'`,
and Claude Code's memory page by
`curl -s https://code.claude.com/docs/en/memory.md`. A live page that
contradicts a line here wins: say so, act on the page, and route the fix
by `capture-learning`, bar a dated measured line that names the page it
overrules and the call that measured it, which a page changed since its
date sends back to re-measure. An observed claim is cited or marked
pending a doc check, and stands, marked observed, only where no page
covers it.

## 1. Pick the mode

```bash
git rev-parse --show-toplevel
git ls-files --cached --others -- ARCHITECTURE.md docs/ARCHITECTURE.md
```

- **No such file: draw**, steps 2 to 7.
- **A file exists: audit**, step 8. Never draw over it: a redraw costs a
  full read of the repo and overwrites reasoning someone wrote by hand.
  Asked only to cut a diagram in it down, make step 8's cut, with no
  audit.
- **The user names another file**: that file, by the same test.

## 2. Find the halves and what crosses

**Name the project's halves first**: the processes or runtimes that
cannot call each other as plain functions, such as a webview and a
native core, a browser page and a server, an extension's page script
and its background worker. A repo with one runtime has no halves; its
boundary is the process and what lies outside it.

**Then inventory every crossing, from both sides.** Grep the caller's
side and the answering side for each kind, and keep only what both
show, or what one side starts and the outside answers:

- a call one half makes and the other answers;
- a message one half sends unasked;
- a stream of results;
- a resource one half loads from the other with no call;
- a program the project starts, and whether it reads that program's
  output;
- what it reads and writes on disk outside its own folder;
- what it reaches over the network.

[references/finding-crossings.md](references/finding-crossings.md) has
each kind's question and the greps that answered them for a Tauri app
and a one-runtime Express server. **For another stack, find its own
names for these kinds by reading its entry points**; that reference
lists no other stack's, since no other was read. A repo's own rule or
README on its invariants names most crossings in prose: read it before
grepping, and check each against the code.

**Record, per crossing**: the two ends, the mechanism, what it carries,
and the file and pattern that proved it. That last column becomes the
file's sources section.

## 3. Decide whether a diagram serves

**Draw only where something crosses, fans in or fans out.** A picture
earns its place when two or more mechanisms join the same pair of
parts, when several parts reach one, or when one reaches several: those
are what prose and a table tell badly.

**Decline where a table serves, and say so.** Where every part runs to
its own destination, the drawing is parallel columns, each one row of a
table. One repo's "what deploys where" drew as eight such columns with
no crossing, and its table also carried a column the picture could not
(observed 2026-11-21). Then:

- write no `ARCHITECTURE.md`;
- name the table that already says it, or offer one;
- say what would change the answer, such as a second process.

## 4. Draw it

One fence, `flowchart TD`:

- **A subgraph per process or runtime, and one for what lies outside**,
  each titled with its name and its folder, and ending the fence with
  `style <id> fill:transparent` per subgraph.
- **A node per part a change would touch**, labelled with its files and
  one line on what it holds. Group files that cross the same way.
- **An edge per crossing, labelled with the mechanism and what it
  carries**, as `invoke: a command, answered Result`. A solid arrow for
  what a side asks for, a dotted one for what arrives unasked.
- **Rectangles only.** [references/coding-markdown.md](references/coding-markdown.md)
  says which shapes and types GitHub's dark theme draws unreadably, and
  that a wide `flowchart LR` shrank past reading where `TD` read.

**A chain of yes-or-no tests is one node with numbered branches**, never
a column of diamonds: step 5 says what the column draws as.

The Tauri app's diagram held three subgraphs, thirteen nodes and
sixteen labelled edges, and read at one screen (observed 2026-11-21).
That is an example, not a limit; the render decides.

## 5. Render it and look

**Never call a diagram done from its source.** A fence can parse with
no error and draw unreadably: an eleven-test chain drew 187 by 3,053
pixels (observed 2026-11-21, mermaid-cli 12.2.0). Write the draft to
`<scratchpad>/ARCHITECTURE.md` first, the session's scratchpad or any
folder outside the repo, then:

```bash
uv run --no-project "${CLAUDE_SKILL_DIR}/scripts/render-diagrams.py" <scratchpad>/ARCHITECTURE.md --out <scratchpad>/render
```

Run it alone, as written, since the pre-approval matches this command
text and a compound loses it. It runs `mmdc` over the file, which
writes one PNG per fence, and prints a line per PNG: its number, its
size in pixels at scale 1 on `mmdc`'s page, its natural size, `ok` or
what it is over, and its path. That page is 784 pixels across, and
`mmdc` shrinks a wider diagram to it, labels and all, so only the
natural width shows one too wide to read
(observed 2026-12-17, mermaid-cli 12.2.0).

| Exit | Means | Then |
| --- | --- | --- |
| 0 | each PNG listed | **Read every PNG**, flagged or not |
| 1 | `mmdc` failed, a parse error printing `Parse error on line` and the text beside it; or its two runs wrote unequal counts, `mmdc wrote <n> PNG(s) and <m> SVG(s) for one file` | fix the fence, run again; on the counts, run again as it is, and report a repeat as unrendered |
| 2 | a bad argument | fix the call |
| 3 | `mmdc` is not installed | below |
| 4 | the file holds no `mermaid` fence | fix the draft |

**Look for**, in each image: a label cut off or laid over another; an
arrow that cannot be followed from end to end; a part drawn far from
what it talks to; `TALL`, over 1,200 pixels high on the page, or
`WIDE`, over 2,000 across in its natural size, where a 16-pixel label
draws at about 6 on the page. Both limits are this skill's own, and a
report of any size gives both, the one on the page and the natural one.
In a draw, redraw and render again until it reads at one screen, bar
`WIDE`, and bar a `TALL` with no cut below left.

**`WIDE` is only reported, in a draw as in an audit**: say the user can
ask for the cut by name (step 8) only where it has something to take,
an edge or a hand-off the first two cuts below would drop, or a label
wrap, bar one that cleared a `TALL` in this draw. With none, give both
sizes and say none of these cuts is left. A cut for one limit can break
the other, since a wider label wrap widens the diagram and a narrower
diagram draws taller on the page. So where a wrap cleared a `TALL` in
this draw and the render then says `WIDE`, report that too and keep the
wrap, saying the height needs it and that step 8's cut would keep it,
as taking it out brings the `TALL` back. An audit has no render without
the wrap, so it offers the cut and says the cut keeps the wrap if the
height turns out to need it.

**On `TALL` in a draw, cut in this order**; an audit only reports it,
unless the user asks for the cut by name (step 8). Drop each edge that
crosses nothing: in a one-runtime repo, a call between two of the
process's own parts, bar one a bold claim needs. Move what the host
hands the process, such as its settings or a health probe, into the
subgraph's title and the prose: drawn as edges, they pulled their node
above its subgraph. Then, unless the render before it says `WIDE`,
widen the label wrap with frontmatter in the fence, Mermaid's
`flowchart.wrappingWidth` (Mermaid's config schema, read 2026-12-11),
unchecked on GitHub, where 260 turned four-line labels into two
(observed 2026-12-11, mermaid-cli 12.2.0):

```text
---
config:
  flowchart:
    wrappingWidth: 260
---
flowchart TD
```

A one-runtime server's first render, 15 nodes and 19 edges, drew 784 by
1,345; cut so, 11 and 13 drew 784 by 775 (observed 2026-12-11).

**Still `TALL` with no cut left, stop cutting**: keep the diagram,
dropping no edge that crosses something, and report both sizes, saying
none of these cuts is left.

**With no `mmdc`, exit 3, the diagram is unrendered: say so, and never
report it as checked.** The install is the user's, once:
`npm install -g @mermaid-js/mermaid-cli@12`, on Node 22.13 or later
(mermaid-cli README and `package.json`, read 2026-11-21), held to the
major every measurement here was taken on. It brings
Puppeteer, whose install downloads a Chrome of its own, 726 MB under
`~/.cache/puppeteer` (observed 2026-11-21, puppeteer 25.18.1). Where
that download was skipped, exit 1 says `Could not find
chrome-headless-shell`: pass `--browser` with the path of an installed
Chrome or Edge, which drew the same diagram at the same size here
(observed 2026-11-21, Edge on Windows).

**Never run `mmdc` by `npx`.** It downloads the package and runs it in
one step, and auto mode blocks "Downloading and executing code" by
default (permission-modes page, read 2026-11-21): it refused that
command twice, where the installed `mmdc` ran with no prompt (observed
2026-11-21).

**The render proves the parse and the layout, not GitHub's colours.**
mermaid-cli draws its own theme. GitHub renders a `mermaid` fence in
Markdown files, issues, pull requests, discussions and wikis, and an
`info` fence prints the Mermaid version it runs (Creating diagrams,
read 2026-11-21). For the colours, keep to step 4's shapes, or paste
the fence into a GitHub comment's Preview, which posts nothing.

## 6. Write the file

Write `ARCHITECTURE.md` with Write, about 80 lines, in this order:

1. **`# <Project> architecture`** and one paragraph: what the project
   is in a sentence, the README and the rules that hold the rest, each
   linked, and that this file restates neither.
2. **`## Processes and boundaries`**: the fence.
3. **Three to five paragraphs, each opening with a bold claim** the
   diagram shows and no other file says outright: where state lives,
   how many ways one half reaches the other and that a new feature
   picks one of them, how the project starts another program, what
   cannot cross at all.
4. **`## What the diagram is drawn from`**: "Reread these when one
   changes, and redraw the diagram where they disagree", then a bullet
   per pattern and file from step 2's last column.

**Link out; restate nothing.** A count, a command list or a rule that
another file holds is linked, never copied: a number in two files is a
number that will disagree with itself. The Tauri app's file came to 87
lines because its README and its rule already held the prose (observed
2026-11-21).

**Check each bold claim against step 2's records before reporting**,
and where `review-code` is installed, invoke it on the file:
`commit-changes` reviews no Markdown on a default branch. A claim
about every one of a kind, such as every hook, holds only where the
records cover each place the stack registers one. A review caught "Hooks
run from the copy" where a plugin's `hooks/hooks.json` runs its
scripts in place (observed 2026-12-06, 2.1.337).

## 7. Point the instruction file at it

**Nothing loads `ARCHITECTURE.md` on its own**, so without a pointer no
session reads it. Add one to the repo's root `CLAUDE.md`, or to its
`AGENTS.md` where that is the file the repo keeps:

```markdown
`ARCHITECTURE.md` draws what crosses between <the halves> and what
<project> reaches outside itself. **Read it before adding <each kind of
crossing it shows>**, and redraw it in the same commit: its last
section names the code it is drawn from.
```

- **In prose, the filename in backticks, never `@ARCHITECTURE.md`.** An
  import loads with the `CLAUDE.md` that holds it and saves no context
  (memory page § "Import additional files", read 2026-11-21), so it
  would charge every session for a file only some changes need.
- **Show the line as a diff and add it on a yes**: an instruction file
  loads in every session, and its owner decides what goes in.
- **With no instruction file, add none**: give the user the line, and
  say the file stays unread until one names it.

## 8. Audit a file that exists

**Reread the code, then correct the file in place.** Read the file
whole, then:

1. **Find its sources section.** Each bullet names a pattern and a
   file: run every one again, as step 2 does.
2. **Compare both ways.** A crossing the code has and the diagram
   lacks, bar what the host hands the process where a subgraph's title
   or the prose names it; an edge or a node with no code behind it; a
   label naming a mechanism the code no longer uses.
3. **Check the prose against the code and against itself**: every
   count, name and path a paragraph states, and any fact the file
   states twice. Two statements of one fact that differ are a finding
   even before the code is read. Render the file too, where it is, by
   step 5's command, and edit nothing before the yes: `TALL`, `WIDE`, an
   unreadable part or a parse error is a finding, not step 5's cue to
   fix it, and a file with no fence has nothing to render.
4. **List the findings in one table**: where in the file, what it says,
   what the code shows with its file and line, and the fix, which for
   `TALL` or `WIDE` is "report only". Ask once, by `AskUserQuestion`,
   whether to make the others; with no other, ask nothing.
5. **On a yes, make each with Edit**, changing only the lines a finding
   names, and render again by step 5 where a fence changed. An
   unreadable part that only this render shows is reported, not fixed.
6. **With no finding, change nothing**, and say the file matched the
   code at the commit read.

**An audit never cuts a `TALL` or `WIDE` diagram, whoever drew it**, and
a yes to its other fixes is no yes to that. The cuts drop edges their
author may have wanted, and no file shows reliably who drew it: an
earlier audit may have added its sources section. Give the size, and say
the user can ask for the cut, bar a `WIDE` diagram with nothing for it
to take, by step 5's test.

**A cut the user asks for by name is a job of its own, in any file**,
and the ask is its yes: "it's too tall, cut it down" in the prompt, or
"cut it" after a report. "Redraw it", with no word of the size, is an
audit. In a file of several fences, cut the one the ask names, else
each one the render flags for the limit the ask complains of, or every
flagged one where it names neither limit, and leave the others as they
are; with no fence named and none flagged so, change nothing and report
each fence's sizes. Run no audit for a cut:

1. Render the file where it is, by step 5's command. An exit 1 that
   step 5 says how to get past is no stop: pass `--browser` where it
   says `Could not find chrome-headless-shell`, and run once more as it
   is on unequal counts. Report and stop, the file unchanged, on a
   fence that does not parse, on an exit 1 that neither clears, on
   exit 3, with no `mmdc` to give a size, and on exit 4, with no fence
   to cut.
2. With Edit, make those of step 5's cuts that fit the fence, keeping
   the file's paragraphs and every edge they name. Where the width is
   the complaint, or the render says `WIDE` of that fence, add no label
   wrap, and take out one already there: it widens a diagram whose
   labels wrap (observed 2026-12-17, mermaid-cli 12.2.0). **Where no
   cut fits a fence**, as on a `WIDE` one with no wrap whose every edge
   crosses something, leave it as it is and go on to the next; where
   none was cut, stop: report both sizes of each and say none of these
   cuts is left.
3. Render again. **Where a wrap was taken out and this render says
   `TALL` of that fence, put the wrap back as it was and render once
   more**: the height needs it, and a cut for the height would only add
   it again, so the edges alone stay cut.
4. Report both sizes before and after, each cut fence by its number,
   and whether it is still over a limit; where a wrap was put back,
   that the height needs it and it keeps the diagram wide; of a fence
   no cut fitted, that none of these cuts is left; and that the rest of
   the file was not checked against the code.

**The ask covers these cuts alone**: where they leave a fence over a
limit, offer anything further, such as shorter labels or regrouped
boxes, as a question, and make it only on a yes, then render again and
report as item 4 does.

**Where the file has no sources section**, work out what its diagram
shows by step 2, audit against that, and offer the section as one more
finding. Leave its length and its other sections alone, and name in the
report what was not checked. A file with
several fences is rendered whole, since the script draws each, and
each fence's named parts are checked against the code.

**Never regenerate**: a file redrawn from scratch loses the paragraphs
a person wrote and argued for, and costs the full read the sources
section exists to save.

## 9. Report

- **Drawn**: the file, its line count, the diagram's size from the
  render, and the pointer added or offered; on a stack
  [references/finding-crossings.md](references/finding-crossings.md)
  gives no patterns for, say the patterns were found in this run.
- **Declined**: why no diagram serves, and the table that does.
- **Audited**: each finding as fixed or left, and what was not checked.
- **Unrendered**: say it in the first line, with the install line.

Committing is `commit-changes`'s. Where the repo's own instructions ask
for the diagram to change with the code, that is the same commit.

## Constraints

- **One diagram, processes and boundaries.** A sequence, a data model
  or one procedure's flow is not this skill's.
- **No diagram where a table serves.**
- **Never done unrendered**, and never rendered by `npx`.
- **Never install `mmdc` or a browser**: name the command; it is the
  user's to run.
- **Never draw over a file that exists**, shorten or restructure one
  only on a yes, to an audit's fix or to a change offered past a cut
  (step 8), and cut a `TALL` or `WIDE` diagram in it only where the
  user asks for the cut by name.
- **Edits on a yes**: the pointer line, every audit fix and a change
  offered past a cut. The new file itself is what was asked for, as is
  a cut the user asked for by name.
- **The script writes only under `--out`, outside the repo**, so no PNG
  lands in the working tree.
- **No commit and no push.**
