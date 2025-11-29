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
    explicit_date_format = False  # Whether user explicitly set --date-format
    skip_date = False
    numbered_indent = False

    # Track explicit user choices
    user_provided_tree = False  # User explicitly used --tree/-t
    user_provided_numbered_indent = False  # User explicitly used --numbered-indent/-n
    sort_spec = None
    skip_header = False
    skip_totals = False
    tree_only = False
    show_word_count = False
    short_flag = False
    line_limit = 0  # 0 = unlimited

    # New flags for enhanced features
    show_node_depth = False
    skip_node_depth = False
    show_file_count = False
    show_dir_count = False
    show_avg_words = False
    show_avg_size = False
    yaml_output = False

    it = iter(argv)
    for token in it:
        if token in ("--max-depth", "-d"):
            try:
                max_depth = int(next(it))
            except StopIteration:
                return 2, "Error: --max-depth expects a value"
        elif token == "--tree":
            tree = True
            user_provided_tree = True
        elif token == "--follow-symlinks":
            follow_symlinks = True
        elif token == "--skip-word-count":
            skip_word_count = True
        elif token == "--skip-date":
            skip_date = True
        elif token == "--date-format":
            try:
                date_format = next(it)
                explicit_date_format = True  # User explicitly set date format
                if date_format not in ("seconds", "day"):
                    return 2, "Error: --date-format must be one of seconds|day"
            except StopIteration:
                return 2, "Error: --date-format expects a value"
        elif token == "--numbered-indent":
            numbered_indent = True
            user_provided_numbered_indent = True
        elif token in ("--tree-only", "-T"):
            tree_only = True
        elif token == "-t":
            tree = True  # alias for --tree
            user_provided_tree = True
        elif token == "-n":
            numbered_indent = True  # alias for --numbered-indent
            user_provided_numbered_indent = True
            tree = True  # numbered indent implies tree mode
        elif token == "--show-word-count":
            show_word_count = True
        elif token in ("--short", "-S"):
            short_flag = True
        elif token == "--sort":
            try:
                sort_spec = next(it)
            except StopIteration:
                return 2, "Error: --sort expects a value"
        elif token == "--skip-header":
            skip_header = True
        elif token == "--skip-totals":
            skip_totals = True
        elif token == "--line-limit":
            try:
                line_limit = int(next(it))
                if line_limit <= 0:
                    return 2, f"Error: --line-limit requires a positive integer (got {line_limit})"
            except StopIteration:
                return 2, "Error: --line-limit expects a value"
        elif token == "--node-depth":
            show_node_depth = True
        elif token == "--skip-node-depth":
            skip_node_depth = True
        elif token == "--file-count":
            show_file_count = True
        elif token == "--dir-count":
            show_dir_count = True
        elif token == "--avg-words":
            show_avg_words = True
        elif token == "--avg-size":
            show_avg_size = True
        elif token in ("-Y", "--yaml"):
            yaml_output = True
        elif token.startswith("-") and token[1:].isdigit():
            # Handle -N format for line limiting (like git log -5)
            line_limit = int(token[1:])
            if line_limit <= 0:
                return 2, f"Error: -N requires a positive integer (got {line_limit})"
        elif token.startswith("-"):
            # unknown flag
            return 2, f"Error: unknown option {token}"
        else:
            # positional path (first one)
            path = token

    # Apply aliases and resolve conflicts
    if short_flag:
        tree_only = True
        show_word_count = True

    # Validate conflicting flags (before numbered indent implies tree mode)
    if show_word_count and skip_word_count:
        return 2, "Error: --show-word-count and --skip-word-count are mutually exclusive"

    # Validate new flag conflicts
    if show_node_depth and skip_node_depth:
        return 2, "Error: --node-depth and --skip-node-depth are mutually exclusive"

    # YAML output conflicts with tree-only mode (incompatible display philosophies)
    if yaml_output and tree_only:
        return 2, "Error: --yaml and --tree-only are mutually exclusive"

    # YAML output forces disable of most display-specific flags
    if yaml_output:
        tree = True  # YAML needs full tree structure

    # tree_only implies tree mode for consistency
    if tree_only and not tree:
        tree = True

    # numbered indent implies tree mode
    if numbered_indent:
        tree = True

    # Validate mutual exclusivity using explicit user tracking
    if user_provided_tree and user_provided_numbered_indent:
        return 2, "Error: --tree and --numbered-indent are mutually exclusive"

    start = Path(path)
    if not start.exists():
        return 2, f"Error: Path not found: {start}"

    # Compute conditional flags for performance
    compute_depth_during_walk = sort_spec and "i" in sort_spec
    compute_counts_during_walk = show_file_count or show_dir_count
    compute_averages_during_walk = show_avg_words or show_avg_size

    dirinfo = walk_directory(
        start,
        follow_symlinks=follow_symlinks,
        skip_word_count=skip_word_count,
        compute_depth_during_walk=compute_depth_during_walk,
        compute_counts_during_walk=compute_counts_during_walk,
        compute_averages_during_walk=compute_averages_during_walk,
    )

    if yaml_output:
        from cedarmapper.render.yaml import render_yaml

        out = render_yaml(dirinfo, max_depth=max_depth, sort_spec=sort_spec)
    elif tree:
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
            tree_only=tree_only,
            show_word_count=show_word_count,
            explicit_date_format=explicit_date_format,
            line_limit=line_limit,
            show_node_depth=show_node_depth,
            skip_node_depth=skip_node_depth,
            show_file_count=show_file_count,
            show_dir_count=show_dir_count,
            show_avg_words=show_avg_words,
            show_avg_size=show_avg_size,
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
            tree_only=tree_only,
            show_word_count=show_word_count,
            explicit_date_format=explicit_date_format,
            line_limit=line_limit,
            show_node_depth=show_node_depth,
            skip_node_depth=skip_node_depth,
            show_file_count=show_file_count,
            show_dir_count=show_dir_count,
            show_avg_words=show_avg_words,
            show_avg_size=show_avg_size,
        )

    return 0, out


def normalize_date_format(date_format: str) -> str:
    """Normalize date format input to accept first character shortcuts."""
    if not date_format:
        return "seconds"

    # Handle first character shortcuts (case-insensitive)
    if len(date_format) == 1:
        if date_format.lower() == "s":
            return "seconds"
        elif date_format.lower() == "d":
            return "day"
        else:
            raise click.BadParameter(
                f"Invalid date format '{date_format}'. Use 's'/'d' or 'seconds'/'day'."
            )

    # Handle full words (case-insensitive)
    if date_format.lower() in ("seconds", "second"):
        return "seconds"
    elif date_format.lower() in ("day", "days"):
        return "day"
    else:
        raise click.BadParameter(
            f"Invalid date format '{date_format}'. Use 's'/'d' or 'seconds'/'day'."
        )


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
    "--tree",
    "-t",
    is_flag=True,
    default=False,
    help="Show tree-like nested output (human-friendly).",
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
    type=str,
    default="seconds",
    help="Date format: 'seconds' (YYYY-MM-DDTHH:MM:SS), 'day' (YYYY-MM-DD), or shortcuts 's'/'d'.",
)
@click.option(
    "--skip-date",
    is_flag=True,
    default=False,
    help="Skip date display entirely.",
)
@click.option(
    "--numbered-indent",
    "-n",
    is_flag=True,
    default=False,
    help="Show tree with numbered prefixes (depth as numbers). Mutually exclusive with --tree.",
)
@click.option(
    "--sort",
    "sort_spec",
    type=str,
    default=None,
    help="Sort specification: a series of keys optionally prefixed with '-' for reverse. Keys: w=word count, s=size, d=date, i=depth, n=name, p=path, f=file count, r=directory count, a=avg words, z=avg size, b=binary flag. Examples: 'w', '-s', 'wi', 'i-sd', 'faz'.",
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
@click.option(
    "--tree-only",
    "-T",
    is_flag=True,
    default=False,
    help="Show only path column (tree-only mode).",
)
@click.option(
    "--show-word-count",
    is_flag=True,
    default=False,
    help="Show word count column (overrides --skip-word-count).",
)
@click.option(
    "--short",
    "-S",
    is_flag=True,
    default=False,
    help="Alias for --tree-only --show-word-count.",
)
@click.option(
    "--line-limit",
    type=int,
    default=0,
    help="Limit output to N entries (0 = unlimited). Use -N format for git log style.",
)
@click.option(
    "--node-depth",
    is_flag=True,
    default=False,
    help="Show node depth column.",
)
@click.option(
    "--skip-node-depth",
    is_flag=True,
    default=False,
    help="Hide node depth column.",
)
@click.option(
    "--file-count",
    is_flag=True,
    default=False,
    help="Show file count column.",
)
@click.option(
    "--dir-count",
    is_flag=True,
    default=False,
    help="Show directory count column.",
)
@click.option(
    "--avg-words",
    is_flag=True,
    default=False,
    help="Show average words per file column (directories only).",
)
@click.option(
    "--avg-size",
    is_flag=True,
    default=False,
    help="Show average size per file column (directories only).",
)
@click.option(
    "-Y",
    "--yaml",
    is_flag=True,
    default=False,
    help="Output as YAML with front matter and structured data.",
)
@click.pass_context
def ls(
    ctx,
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
    tree_only: bool,
    show_word_count: bool,
    short: bool,
    line_limit: int,
    node_depth: bool,
    skip_node_depth: bool,
    file_count: bool,
    dir_count: bool,
    avg_words: bool,
    avg_size: bool,
    yaml: bool,
) -> None:
    """List repository contents with analysis for LLM consumption."""
    # Normalize and validate date format
    date_format = normalize_date_format(date_format)

    # Apply short flag alias
    if short:
        tree_only = True
        show_word_count = True

    # Validate conflicting flags
    if show_word_count and skip_word_count:
        raise click.BadParameter("--show-word-count and --skip-word-count are mutually exclusive")

    # Validate new flag conflicts
    if node_depth and skip_node_depth:
        raise click.BadParameter("--node-depth and --skip-node-depth are mutually exclusive")

    # YAML output conflicts with tree-only mode (incompatible display philosophies)
    if yaml and tree_only:
        raise click.BadParameter("--yaml and --tree-only are mutually exclusive")

    # Validate line_limit
    if line_limit < 0:
        raise click.BadParameter("--line-limit must be 0 or a positive integer")

    # YAML output forces disable of most display-specific flags
    if yaml:
        tree = True  # YAML needs full tree structure

    # numbered indent implies tree mode and sets tree flag
    if numbered_indent:
        if tree:
            raise click.BadParameter("--tree and --numbered-indent are mutually exclusive")
        tree = True

    # tree_only implies tree mode for consistency
    if tree_only and not tree:
        tree = True

    start = Path(path)
    if not start.exists():
        raise click.BadParameter(f"Path not found: {start}")

    # Compute conditional flags for performance
    compute_depth_during_walk = sort_spec and "i" in sort_spec
    compute_counts_during_walk = file_count or dir_count
    compute_averages_during_walk = avg_words or avg_size

    # Convert Click parameter names to display config names for compatibility
    show_node_depth = node_depth
    show_file_count = file_count
    show_dir_count = dir_count
    show_avg_words = avg_words
    show_avg_size = avg_size

    dirinfo = walk_directory(
        start,
        follow_symlinks=follow_symlinks,
        skip_word_count=skip_word_count,
        compute_depth_during_walk=compute_depth_during_walk,
        compute_counts_during_walk=compute_counts_during_walk,
        compute_averages_during_walk=compute_averages_during_walk,
    )

    # Calculate explicit_date_format: user explicitly set date-format parameter if it came from command line
    from click.core import ParameterSource

    explicit_date_format = ctx.get_parameter_source("date_format") == ParameterSource.COMMANDLINE

    if yaml:
        from cedarmapper.render.yaml import render_yaml

        out = render_yaml(dirinfo, max_depth=max_depth, sort_spec=sort_spec)
    elif tree:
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
            tree_only=tree_only,
            show_word_count=show_word_count,
            explicit_date_format=explicit_date_format,
            line_limit=line_limit,
            show_node_depth=show_node_depth,
            skip_node_depth=skip_node_depth,
            show_file_count=show_file_count,
            show_dir_count=show_dir_count,
            show_avg_words=show_avg_words,
            show_avg_size=show_avg_size,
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
            tree_only=tree_only,
            show_word_count=show_word_count,
            explicit_date_format=explicit_date_format,
            line_limit=line_limit,
            show_node_depth=show_node_depth,
            skip_node_depth=skip_node_depth,
            show_file_count=show_file_count,
            show_dir_count=show_dir_count,
            show_avg_words=show_avg_words,
            show_avg_size=show_avg_size,
        )

    code = 0

    if out:
        if not out.endswith("\n"):
            out_to_write = out + "\n"
        else:
            out_to_write = out
        sys.stdout.write(out_to_write)
        sys.stdout.flush()

    sys.exit(code)


@cli.command()
@click.argument("path", default=".")
@click.option(
    "--strategy",
    type=click.Choice(
        [
            "word_count",
            "file_size",
            "recent_changes",
            "function_count",
            "class_count",
            "importance",
        ],
    ),
    default="word_count",
    help="Selection strategy for file extraction",
)
@click.option(
    "--limit",
    "-n",
    type=int,
    default=10,
    help="Maximum number of files to extract (default: 10)",
)
@click.option(
    "--include",
    multiple=True,
    help="File patterns to include (e.g., --include '*.py' --include '*.js')",
)
@click.option(
    "--output-format",
    type=click.Choice(["yaml", "json", "markdown"]),
    default="yaml",
    help="Output format for extracted content",
)
@click.option(
    "--include-binary",
    is_flag=True,
    default=False,
    help="Include binary files in extraction",
)
@click.option(
    "--include-structure",
    is_flag=True,
    default=False,
    help="Include code structure analysis in results",
)
@click.option(
    "--max-content-length",
    type=int,
    default=10000,
    help="Maximum content length per file in characters (default: 10000)",
)
@click.pass_context
def extract(
    ctx,
    path: str,
    strategy: str,
    limit: int,
    include: tuple[str, ...],
    output_format: str,
    include_binary: bool,
    include_structure: bool,
    max_content_length: int,
) -> None:
    """Extract content from files based on intelligent selection criteria.

    Examples:
        \b
        # Extract files with most words
        cedarmapper extract . --strategy word_count --limit 20

        # Extract Python files with most functions
        cedarmapper extract . --strategy function_count --include '*.py' --include-structure

        # Extract JSON output with custom limit
        cedarmapper extract . --strategy importance --limit 5 --output-format json
    """

    from cedarmapper.extract.content import ContentExtractor, ExtractionCriteria, SelectionStrategy

    start_path = Path(path)
    if not start_path.exists():
        raise click.BadParameter(f"Path not found: {start_path}")

    # Map strategy string to enum
    strategy_map = {
        "word_count": SelectionStrategy.WORD_COUNT,
        "file_size": SelectionStrategy.FILE_SIZE,
        "recent_changes": SelectionStrategy.RECENT_CHANGES,
        "function_count": SelectionStrategy.FUNCTION_COUNT,
        "class_count": SelectionStrategy.CLASS_COUNT,
        "importance": SelectionStrategy.IMPORTANCE,
    }

    # Create extraction criteria
    criteria = ExtractionCriteria(
        strategy=strategy_map[strategy],
        limit=limit,
        file_patterns=list(include) if include else None,
        include_binary=include_binary,
        include_structure=include_structure,
    )

    # Walk directory to get file structure
    dirinfo = walk_directory(
        start_path,
        follow_symlinks=False,
        skip_word_count=False,  # Need word counts for most strategies
        compute_depth_during_walk=False,
        compute_counts_during_walk=False,
        compute_averages_during_walk=False,
    )

    # Extract files based on criteria
    extractor = ContentExtractor()
    extracted_files = extractor.extract_files(dirinfo, criteria, max_content_length)

    # Generate output
    if output_format == "yaml":
        from cedarmapper.render.yaml import render_extracted_yaml

        out = render_extracted_yaml(
            extracted_files, start_path, strategy, criteria, include_structure=include_structure
        )
    elif output_format == "json":
        from cedarmapper.render.yaml import render_extracted_json

        out = render_extracted_json(
            extracted_files, start_path, strategy, criteria, include_structure=include_structure
        )
    else:  # markdown
        from cedarmapper.render.yaml import render_extracted_markdown

        out = render_extracted_markdown(
            extracted_files, start_path, strategy, criteria, include_structure=include_structure
        )

    # Output the result
    if out:
        if not out.endswith("\n"):
            out += "\n"
        sys.stdout.write(out)
        sys.stdout.flush()


@cli.command()
@click.argument("path", default=".")
@click.option(
    "--language",
    type=click.Choice(["python", "javascript", "all"]),
    default="python",
    help="Programming language to analyze",
)
@click.option(
    "--output-format",
    type=click.Choice(["yaml", "json", "summary"]),
    default="yaml",
    help="Output format for structure analysis",
)
@click.option(
    "--max-depth",
    type=int,
    default=0,
    help="Maximum directory depth to analyze (0 = unlimited)",
)
@click.pass_context
def analyze(
    ctx,
    path: str,
    language: str,
    output_format: str,
    max_depth: int,
) -> None:
    """Analyze code structure in repository files.

    Provides insights into function counts, class definitions, and imports
    across the codebase using extensible language analyzers.

    Examples:
        \b
        # Analyze Python code structure
        cedarmapper analyze . --language python

        # Analyze all supported languages
        cedarmapper analyze . --language all

        # Get summary statistics
        cedarmapper analyze . --output-format summary
    """
    from datetime import datetime

    from cedarmapper.analysis.structure import get_analyzer
    from cedarmapper.core.model import DirInfo, FileInfo
    from cedarmapper.core.walker import walk_directory

    start_path = Path(path)
    if not start_path.exists():
        raise click.BadParameter(f"Path not found: {start_path}")

    # Walk directory to get file structure
    dirinfo = walk_directory(
        start_path,
        follow_symlinks=False,
        skip_word_count=True,  # Don't need word counts for structure analysis
        compute_depth_during_walk=False,
        compute_counts_during_walk=False,
        compute_averages_during_walk=False,
    )

    # Collect files for analysis
    files_to_analyze = []

    def collect_files(node, current_depth=0):
        if isinstance(node, FileInfo):
            if max_depth == 0 or current_depth <= max_depth:
                files_to_analyze.append(node)
        elif isinstance(node, DirInfo):
            if max_depth == 0 or current_depth < max_depth:
                for child in node.children:
                    collect_files(child, current_depth + 1)

    collect_files(dirinfo)

    # Analyze files
    analysis_results = []
    for file_info in files_to_analyze:
        analyzer = get_analyzer(file_info.path)
        if analyzer:
            # Filter by language if specified
            if language != "all" and analyzer.get_language_name() != language:
                continue

            structure = analyzer.analyze_file(file_info.path)
            analysis_results.append(
                {
                    "file_path": str(file_info.path.relative_to(start_path)),
                    "language": analyzer.get_language_name(),
                    "structure": structure,
                }
            )

    # Generate output
    if output_format == "summary":
        total_functions = sum(r["structure"].function_count for r in analysis_results)
        total_classes = sum(r["structure"].class_count for r in analysis_results)
        total_imports = sum(r["structure"].import_count for r in analysis_results)

        language_stats = {}
        for result in analysis_results:
            lang = result["language"]
            if lang not in language_stats:
                language_stats[lang] = {"functions": 0, "classes": 0, "imports": 0, "files": 0}
            language_stats[lang]["functions"] += result["structure"].function_count
            language_stats[lang]["classes"] += result["structure"].class_count
            language_stats[lang]["imports"] += result["structure"].import_count
            language_stats[lang]["files"] += 1

        out = f"""Repository Structure Analysis Summary
======================================
Total Files Analyzed: {len(analysis_results)}
Total Functions: {total_functions}
Total Classes: {total_classes}
Total Imports: {total_imports}

By Language:
"""
        for lang, stats in language_stats.items():
            out += f"  {lang.title()}:\n"
            out += f"    Files: {stats['files']}\n"
            out += f"    Functions: {stats['functions']}\n"
            out += f"    Classes: {stats['classes']}\n"
            out += f"    Imports: {stats['imports']}\n\n"

    elif output_format == "json":
        import json

        output_data = {
            "path": str(start_path),
            "timestamp": datetime.now().isoformat(),
            "total_files_analyzed": len(analysis_results),
            "language": language,
            "results": [
                {
                    "file_path": r["file_path"],
                    "language": r["language"],
                    "function_count": r["structure"].function_count,
                    "class_count": r["structure"].class_count,
                    "import_count": r["structure"].import_count,
                    "function_names": r["structure"].function_names,
                    "class_names": r["structure"].class_names,
                    "import_names": r["structure"].import_names,
                    "complexity_score": r["structure"].complexity_score,
                }
                for r in analysis_results
            ],
        }
        out = json.dumps(output_data, indent=2)

    else:  # yaml
        import yaml

        output_data = {
            "path": str(start_path),
            "timestamp": datetime.now().isoformat(),
            "total_files_analyzed": len(analysis_results),
            "language": language,
            "results": analysis_results,
        }
        out = yaml.dump(output_data, default_flow_style=False)

    # Output the result
    if out:
        if not out.endswith("\n"):
            out += "\n"
        sys.stdout.write(out)
        sys.stdout.flush()


# Keep a small compatibility alias for direct calls (tests should use run_cli)
def main(argv: list[str] | None = None) -> int:
    code, _ = run_cli(argv)
    return code


def preprocess_click_args(args: list[str]) -> list[str]:
    """Preprocess command line args to convert -N format to --line-limit N."""
    processed = []
    for arg in args:
        # Check if it's a -N format (dash followed by positive integer)
        if arg.startswith("-") and len(arg) > 1 and arg[1:].isdigit():
            num = int(arg[1:])
            if num > 0:
                processed.extend(["--line-limit", str(num)])
            else:
                # Let Click handle the error for -0 or negative
                processed.append(arg)
        else:
            processed.append(arg)
    return processed


def main_with_preprocess() -> None:
    """Main entry point with -N format preprocessing."""
    import sys

    # Preprocess args before passing to Click
    processed_args = preprocess_click_args(sys.argv[1:])
    cli(processed_args)


if __name__ == "__main__":
    main_with_preprocess()  # pragma: no cover - exercised via CLI tests
