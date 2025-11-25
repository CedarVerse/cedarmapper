"""Command-line interface for CedarMapper."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cedarmapper.core.walker import walk_directory
from cedarmapper.render.tree import render_tree


def main(argv: list[str] | None = None) -> int:
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        prog="cedarmapper",
        description="Map directory structure with bytes, word counts, and modification times.",
    )
    parser.add_argument(
        "path", nargs="?", default=".", help="Starting directory (default: current directory)"
    )
    parser.add_argument(
        "--max-depth",
        "-d",
        type=int,
        default=0,
        help="Display max depth: 0=root only, 1=root+children, etc. (default: 0)",
    )
    parser.add_argument(
        "--tree", action="store_true", help="Show tree-like nested output (default format)"
    )
    parser.add_argument(
        "--follow-symlinks", action="store_true", help="Follow symbolic links during traversal"
    )
    parser.add_argument(
        "--skip-word-count",
        action="store_true",
        help="Skip word counting for speed",
    )
    args = parser.parse_args(argv)

    start = Path(args.path)
    if not start.exists():
        print(f"Error: Path not found: {start}", file=sys.stderr)
        return 2

    dirinfo = walk_directory(
        start,
        follow_symlinks=args.follow_symlinks,
        skip_word_count=args.skip_word_count,
    )

    # Always use tree renderer for now
    out = render_tree(dirinfo, max_depth=args.max_depth)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
