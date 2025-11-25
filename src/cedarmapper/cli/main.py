"""Command-line interface for CedarMapper using Click."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional, Tuple

import click

from cedarmapper.core.walker import walk_directory
from cedarmapper.render.tree import render_tree
from cedarmapper.render.flat import render_flat


def run_cli(argv: Optional[list[str]] = None) -> Tuple[int, str]:
    """
    Programmatic entrypoint used by tests.

    Returns (exit_code, output_str).
    """
    # We'll parse with Click programmatically below by invoking click's parser,
    # but for simplicity here we implement a tiny arg-parse compatible mapping:
    # Accept argv like: [path, --max-depth, "N", --tree, --follow-symlinks, --skip-word-count]
    # If argv is None, assume current dir and defaults.
    if argv is None:
        argv = []

    # naive parsing (keeps dependency on click for the real CLI; this keeps run_cli small & test-friendly)
    path = "."
    max_depth = 0
    tree = False
    follow_symlinks = False
    skip_word_count = False

    it = iter(argv)
    for token in it:
        if token in ("--max-depth", "-d"):
            try:
                max_depth = int(next(it))
            except StopIteration:
                return 2, "Error: --max-depth expects a value"
        elif token == "--tree":
            tree = True
        elif token == "--follow-symlinks":
            follow_symlinks = True
        elif token == "--skip-word-count":
            skip_word_count = True
        elif token.startswith("-"):
            # unknown flag
            return 2, f"Error: unknown option {token}"
        else:
            # positional path (first one)
            path = token

    start = Path(path)
    if not start.exists():
        return 2, f"Error: Path not found: {start}"

    dirinfo = walk_directory(
        start, follow_symlinks=follow_symlinks, skip_word_count=skip_word_count
    )

    if tree:
        out = render_tree(dirinfo, max_depth=max_depth)
    else:
        out = render_flat(dirinfo, max_depth=max_depth)

    return 0, out


@click.command()
@click.argument("path", required=False, default=".")
@click.option(
    "--max-depth",
    "-d",
    type=int,
    default=0,
    help="Display max depth: 0=root only, 1=root+children, etc.",
)
@click.option(
    "--tree", is_flag=True, default=False, help="Show tree-like nested output (human-friendly)."
)
@click.option(
    "--follow-symlinks", is_flag=True, default=False, help="Follow symbolic links during traversal."
)
@click.option(
    "--skip-word-count", is_flag=True, default=False, help="Skip word counting for speed."
)
def cli(
    path: str, max_depth: int, tree: bool, follow_symlinks: bool, skip_word_count: bool
) -> None:
    """CLI entrypoint for cedarmapper."""
    # Build argv for the programmatic runner (single source of logic)
    argv = [path]
    if max_depth:
        argv.extend(["--max-depth", str(max_depth)])
    if tree:
        argv.append("--tree")
    if follow_symlinks:
        argv.append("--follow-symlinks")
    if skip_word_count:
        argv.append("--skip-word-count")

    code, out = run_cli(argv)

    # Explicit write + flush to avoid Click buffering/SystemExit truncation
    if out:
        # Ensure a trailing newline so the terminal prompt doesn't cling to the last line
        if not out.endswith("\n"):
            out_to_write = out + "\n"
        else:
            out_to_write = out
        # Write directly to sys.stdout and flush immediately
        sys.stdout.write(out_to_write)
        sys.stdout.flush()

    # Use sys.exit to terminate with the desired code
    sys.exit(code)


# Keep a small compatibility alias for direct calls (tests should use run_cli)
def main(argv: Optional[list[str]] = None) -> int:
    code, _ = run_cli(argv)
    return code


if __name__ == "__main__":
    cli()  # pragma: no cover - exercised via CLI tests
