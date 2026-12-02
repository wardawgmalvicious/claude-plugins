# Markdown Conventions

## Code fences

Always tag the language: ` ```python `, ` ```bash `, ` ```json `. The
tag drives highlighting, and for an agent reading the file it is the
difference between a command to run and an illustration.

Use `text` for output, trees, and anything with no language. Fence
anything a reader might copy — paths, commands, filenames — rather than
leaving it as prose where a line break can corrupt it.

**GitHub draws a ` ```mermaid ` fence as a diagram** (Mermaid 12.2.0 in
its comment Preview, 2026-11-14): use one for a branch, a loop or a
boundary prose tells badly, never to restate a table. In its dark theme,
stadium, circle, cylinder and flag nodes, a subgraph's default fill and
the kanban, packet, treemap and block types draw light text on a light
fill; rectangles, rounded boxes, diamonds, hexagons and state diagrams
read, and `style <id> fill:transparent` mends a subgraph. A ten-node
`flowchart LR` shrank past reading where `TD` read. Check one in a
comment's Preview, which posts nothing: a blank box, no error, drew on
a retry or split up; a parse error shows "Unable to render rich display".
