"""Command-line interface for CedarMapper using Click."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from cedarmapper.core.walker import walk_directory
from cedarmapper.render.flat import render_flat
from cedarmapper.render.tree import render_tree


def run_cli(argv: list[str] | None = None) -> tuple[int, str]:
    """
    Programmatic entrypoint used by tests.

    Returns (exit_code, output_str).
    """
    if argv is None:
        argv = []

    # defaults
    path = "."
    max_depth = 0
    tree = False
    follow_symlinks = False
    skip_word_count = False
    date_format = "seconds"  # seconds | day
    skip_date = False
    numbered_indent = False
    sort_spec = None
    skip_header = False
    skip_totals = False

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
        elif token == "--skip-date":
            skip_date = True
        elif token == "--date-format":
            try:
                date_format = next(it)
                if date_format not in ("seconds", "day"):
                    return 2, "Error: --date-format must be one of seconds|day"
            except StopIteration:
                return 2, "Error: --date-format expects a value"
        elif token == "--numbered-indent":
            numbered_indent = True
        elif token == "--sort":
            try:
                sort_spec = next(it)
            except StopIteration:
                return 2, "Error: --sort expects a value"
        elif token == "--skip-header":
            skip_header = True
        elif token == "--skip-totals":
            skip_totals = True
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
        out = render_tree(
            dirinfo,
            max_depth=max_depth,
            date_format=date_format,
            skip_date=skip_date,
            numbered_indent=numbered_indent,
            sort_spec=sort_spec,
            skip_header=skip_header,
            skip_totals=skip_totals,
            skip_word_count=skip_word_count,
        )
    else:
        out = render_flat(
            dirinfo,
            max_depth=max_depth,
            date_format=date_format,
            skip_date=skip_date,
            sort_spec=sort_spec,
            skip_header=skip_header,
            skip_totals=skip_totals,
            skip_word_count=skip_word_count,
        )

    return 0, out


@click.group()
def cli() -> None:
    """CedarMapper - LLM Repository Analysis Tool"""
    pass


@cli.command()
@click.argument("path", default=".")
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
@click.option(
    "--date-format",
    "date_format",
    type=click.Choice(["seconds", "day"], case_sensitive=True),
    default="seconds",
    help="Date format: 'seconds' (YYYY-MM-DDTHH:MM:SS) or 'day' (YYYY-MM-DD).",
)
@click.option(
    "--skip-date",
    is_flag=True,
    default=False,
    help="Skip date display entirely.",
)
@click.option(
    "--numbered-indent",
    is_flag=True,
    default=False,
    help="Show depth as a number prefix instead of drawing indentation characters (tree only).",
)
@click.option(
    "--sort",
    "sort_spec",
    type=str,
    default=None,
    help="Sort specification: a series of keys optionally prefixed with '-' for reverse. Keys: w=word count, s=size, d=date, i=depth, n=name, p=path. Examples: 'w', '-s', 'wi', 'i-sd'.",
)
@click.option(
    "--skip-header",
    is_flag=True,
    default=False,
    help="Skip column header display.",
)
@click.option(
    "--skip-totals",
    is_flag=True,
    default=False,
    help="Skip totals footer display.",
)
def ls(
    path: str,
    max_depth: int,
    tree: bool,
    follow_symlinks: bool,
    skip_word_count: bool,
    date_format: str,
    skip_date: bool,
    numbered_indent: bool,
    sort_spec: str | None,
    skip_header: bool,
    skip_totals: bool,
) -> None:
    """List repository contents with analysis for LLM consumption."""
    argv = [path]
    if max_depth:
        argv.extend(["--max-depth", str(max_depth)])
    if tree:
        argv.append("--tree")
    if follow_symlinks:
        argv.append("--follow-symlinks")
    if skip_word_count:
        argv.append("--skip-word-count")
    if skip_date:
        argv.append("--skip-date")
    if date_format and date_format != "seconds":
        argv.extend(["--date-format", date_format])
    if numbered_indent:
        argv.append("--numbered-indent")
    if sort_spec:
        argv.extend(["--sort", sort_spec])
    if skip_header:
        argv.append("--skip-header")
    if skip_totals:
        argv.append("--skip-totals")

    code, out = run_cli(argv)

    if out:
        if not out.endswith("\n"):
            out_to_write = out + "\n"
        else:
            out_to_write = out
        sys.stdout.write(out_to_write)
        sys.stdout.flush()

    sys.exit(code)


# Keep a small compatibility alias for direct calls (tests should use run_cli)
def main(argv: list[str] | None = None) -> int:
    code, _ = run_cli(argv)
    return code


if __name__ == "__main__":
    cli()  # pragma: no cover - exercised via CLI tests
