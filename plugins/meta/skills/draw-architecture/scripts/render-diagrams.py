#!/usr/bin/env python3
"""Render each Mermaid fence of a markdown file to a PNG, and report its size.

    uv run --no-project <skill>/scripts/render-diagrams.py ARCHITECTURE.md --out <scratchpad>/render

<skill> is the draw-architecture skill's folder, wherever it is installed;
--no-project keeps uv from syncing the Python project of the repo it runs in.

A diagram's source can parse and still draw unreadably: one decision chain
of eleven tests parsed clean and drew 187 by 3,053 pixels (mermaid-cli
12.2.0, 2026-11-21). So this runs mermaid-cli's `mmdc` over the file, which
writes one PNG per fence, and prints a line per PNG with its size and
whether it is over the limits, for the session to Read each one as an image.

It writes only under --out, which must be outside the repository being
drawn, and never changes the markdown file.

Exit codes: 0 rendered, each PNG listed; 1 mmdc failed, a parse error
included, its message printed; 2 a bad argument; 3 mmdc is not installed;
4 the file holds no Mermaid fence.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
INSTALL_HINT = (
    "mmdc is not on PATH. Install mermaid-cli once, which needs Node.js 22.13 or later:\n"
    "    npm install -g @mermaid-js/mermaid-cli@12\n"
    "Then run this again. Nothing was rendered."
)
BROWSER_HINT = (
    "mmdc found no browser: Puppeteer's own was never downloaded. Pass --browser "
    "with the path of an installed Chrome or Edge, or install the one the "
    "message above names."
)


def png_size(path: Path) -> tuple[int, int]:
    """Read a PNG's width and height from its IHDR chunk.

    Args:
        path: The PNG file.

    Returns:
        Width and height in pixels.

    Raises:
        ValueError: If the file does not open with a PNG signature and IHDR.
    """
    with path.open("rb") as handle:
        head = handle.read(24)
    if len(head) < 24 or head[:8] != PNG_SIGNATURE or head[12:16] != b"IHDR":
        raise ValueError(f"{path} is not a PNG")
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def parse_args(argv: list[str]) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(
        description="Render each Mermaid fence of a markdown file to a PNG and report its size."
    )
    parser.add_argument("markdown", type=Path, help="the markdown file holding the fences")
    parser.add_argument("--out", type=Path, required=True, help="folder for the PNGs")
    parser.add_argument("--scale", type=int, default=2, help="pixel scale of the PNGs (default 2)")
    parser.add_argument(
        "--max-height", type=int, default=1200, help="flag a diagram taller than this, unscaled"
    )
    parser.add_argument(
        "--max-width", type=int, default=1600, help="flag a diagram wider than this, unscaled"
    )
    parser.add_argument("--theme", default=None, help="a mermaid-cli theme, such as dark")
    parser.add_argument("--browser", type=Path, default=None, help="a Chrome or Edge to render in")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    """Render the file's fences and print one line per PNG."""
    args = parse_args(argv)
    source: Path = args.markdown
    # Lowercase only, as mmdc reads it: it takes any other suffix, .MD among
    # them, as one diagram's source and fails with no diagram type detected.
    if source.suffix not in {".md", ".markdown"} or not source.is_file():
        print(
            f"error: {source} is not a markdown file; mmdc reads only a lowercase "
            ".md or .markdown as one",
            file=sys.stderr,
        )
        return 2
    if args.scale < 1:
        print("error: --scale must be 1 or more", file=sys.stderr)
        return 2
    if args.browser is not None and not args.browser.is_file():
        print(f"error: --browser {args.browser} is not a file", file=sys.stderr)
        return 2

    # shutil.which, not a bare name: on Windows mmdc is mmdc.cmd, which
    # CreateProcess does not find by its bare name.
    mmdc = shutil.which("mmdc")
    if mmdc is None:
        print(INSTALL_HINT, file=sys.stderr)
        return 3

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = source.stem
    # Only <stem>-<n>.png is mmdc's: the same pattern picks what a run
    # before left, to delete, and what this run wrote, to list, so a
    # <stem>-overview.png someone keeps in the folder is never touched.
    # Case is ignored, as Path.glob ignores it on Windows, where a file
    # mmdc overwrites keeps the case of the name already on disk.
    rendered = re.compile(rf"{re.escape(stem)}-(\d+)", re.IGNORECASE)

    def number(path: Path) -> int | None:
        match = rendered.fullmatch(path.stem)
        return int(match[1]) if match else None

    for stale in out_dir.glob(f"{stem}-*.png"):
        if number(stale) is not None:
            stale.unlink()

    command = [mmdc, "-i", str(source), "-o", str(out_dir / f"{stem}.png"), "-s", str(args.scale)]
    if args.theme:
        command += ["-t", args.theme]
    environment = dict(os.environ)
    if args.browser is not None:
        environment["PUPPETEER_EXECUTABLE_PATH"] = str(args.browser)
    result = subprocess.run(command, capture_output=True, env=environment, check=False)
    output = (result.stdout + result.stderr).decode("utf-8", errors="replace")
    if result.returncode != 0:
        # The message, without the stack under it: every frame names a
        # file inside mermaid-cli, none the diagram.
        lines = [line for line in output.splitlines() if line.strip()]
        kept = [line for line in lines if not line.lstrip().startswith(("at ", "Parser."))]
        print(f"error: mmdc exited {result.returncode}", file=sys.stderr)
        print("\n".join(kept[:12]), file=sys.stderr)
        if "could not find chrome" in output.lower():
            print(BROWSER_HINT, file=sys.stderr)
        return 1

    numbered = {
        n: p for p in out_dir.glob(f"{stem}-*.png") if (n := number(p)) is not None
    }
    pngs = [numbered[n] for n in sorted(numbered)]
    if not pngs:
        print(f"error: {source} holds no Mermaid fence", file=sys.stderr)
        return 4

    over = 0
    for png in pngs:
        width, height = (side // args.scale for side in png_size(png))
        verdicts = []
        if height > args.max_height:
            verdicts.append(f"TALL: over {args.max_height}")
        if width > args.max_width:
            verdicts.append(f"WIDE: over {args.max_width}")
        over += bool(verdicts)
        print(f"{number(png)}\t{width}x{height}\t{', '.join(verdicts) or 'ok'}\t{png}")
    print(f"{len(pngs)} diagram(s), {over} over the limits; Read each PNG before calling one done")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
