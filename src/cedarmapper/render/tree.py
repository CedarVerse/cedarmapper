"""Tree-like output renderer with pretty branch characters, date formatting, and per-sibling sorting."""

from __future__ import annotations

from functools import cmp_to_key

from cedarmapper.core.model import DirInfo, FileInfo
from cedarmapper.render.sort import make_comparator, parse_sort_spec
from cedarmapper.render.utils import (
    DisplayConfig,
    _DisplayRow,
    format_data_row,
    format_header_row,
    format_separator_row,
    format_totals_row,
)


def render_tree(
    root: DirInfo,
    max_depth: int = 0,
    *,
    date_format: str = "seconds",
    skip_date: bool = False,
    numbered_indent: bool = False,
    sort_spec: str | None = None,
    skip_header: bool = False,
    skip_totals: bool = False,
    skip_word_count: bool = False,
    tree_only: bool = False,
    show_word_count: bool = False,
    explicit_date_format: bool = False,
    line_limit: int = 0,
    show_node_depth: bool = False,
    skip_node_depth: bool = False,
    show_file_count: bool = False,
    show_dir_count: bool = False,
    show_avg_words: bool = False,
    show_avg_size: bool = False,
) -> str:
    """
    Render tree structure with word count, bytes, mtime (per date_mode), and path.

    - date_mode: 'seconds' | 'day' | 'none'
    - numbered_indent: if True, prefix each entry with the node depth number instead of indent chars.
    - sort_spec: sort string passed to parse_sort_spec
    - skip_header: if True, don't show column headers
    - skip_totals: if True, don't show totals footer
    """
    # Create display configuration
    config = DisplayConfig(
        tree_only=tree_only,
        show_word_count=show_word_count,
        skip_word_count=skip_word_count,
        skip_date=skip_date,
        date_format=date_format,
        explicit_date_format=explicit_date_format,
        show_node_depth=show_node_depth,
        skip_node_depth=skip_node_depth,
        show_file_count=show_file_count,
        show_dir_count=show_dir_count,
        show_avg_words=show_avg_words,
        show_avg_size=show_avg_size,
        separate_prefix_column=numbered_indent,  # numbered indent creates separate columns
    )

    data_lines: list[str] = []

    # Characters used for branches (similar to `tree` command)
    VERTICAL = "│"
    BRANCH = "├── "
    LAST = "└── "

    # prepare comparator: default to '-d' (mtime desc) if user didn't supply a sort
    comparator = None
    effective_sort = sort_spec if sort_spec else "-d"
    specs = parse_sort_spec(effective_sort)
    if specs:
        comparator = make_comparator(specs)

    # Track displayed entries for line limiting
    displayed_count = [0]

    def _render_node(
        node: DirInfo | FileInfo,
        depth: int,
        is_last_stack: list[bool],  # stack indicating whether current ancestor is last
        parent_display_path: str,
    ) -> None:
        # Apply line limiting - stop if we've reached the limit
        if line_limit > 0 and displayed_count[0] >= line_limit:
            return
        # Only include this node if it's within max_depth
        if depth > max_depth:
            return

        # Build prefix for tree structure or numbered indent
        tree_prefix = ""
        if numbered_indent:
            # For numbered indent, we'll create separate prefix column
            prefix = f"{depth:>3} "
        else:
            # build tree-like prefix for traditional tree display
            prefix_parts: list[str] = []
            for _i, is_last in enumerate(is_last_stack[:-1]):
                prefix_parts.append("   " if is_last else f"{VERTICAL}  ")
            if len(is_last_stack) > 0:
                prefix_parts.append(LAST if is_last_stack[-1] else BRANCH)
            tree_prefix = "".join(prefix_parts)
            prefix = tree_prefix

        # Use centralized formatting for both FileInfo and DirInfo
        display_name = node.path.name if isinstance(node, FileInfo) else f"{node.path.name}/"
        line = format_data_row(config, node, display_name, prefix)
        data_lines.append(line)
        displayed_count[0] += 1

        # If we are allowed to show children (display depth), iterate
        if isinstance(node, DirInfo) and depth < max_depth:
            children = list(node.children)
            # For sorting we need "display records" containing depth and path info.
            if comparator is not None:
                # build records for comparator: we create lightweight objects with needed attrs
                class _Row:
                    __slots__ = (
                        "is_dir",
                        "name",
                        "path",
                        "size_bytes",
                        "word_count",
                        "mtime",
                        "depth",
                        "file_count",
                        "dir_count",
                        "avg_words_per_file",
                        "avg_size_per_file",
                        "is_binary",
                        "obj",
                    )

                    def __init__(self, obj, depth_value, parent_path):
                        self.obj = obj
                        self.is_dir = isinstance(obj, DirInfo)
                        self.name = obj.path.name
                        self.path = (
                            f"{parent_path}{self.name}/"
                            if self.is_dir
                            else f"{parent_path}{self.name}"
                        )
                        self.size_bytes = obj.size_bytes
                        self.word_count = obj.word_count if hasattr(obj, "word_count") else None
                        self.mtime = obj.mtime
                        self.depth = depth_value

                        # Enhanced fields for new sorting capabilities
                        if self.is_dir:
                            self.file_count = getattr(obj, 'file_count', 0)
                            self.dir_count = getattr(obj, 'dir_count', 0)
                            self.avg_words_per_file = getattr(obj, 'avg_words_per_file', 0)
                            self.avg_size_per_file = getattr(obj, 'avg_size_per_file', 0)
                            self.is_binary = False
                        else:
                            self.file_count = 0
                            self.dir_count = 0
                            self.avg_words_per_file = 0
                            self.avg_size_per_file = 0
                            self.is_binary = getattr(obj, 'is_binary', False)

                rows = [
                    _Row(child, depth + 1, parent_display_path + node.path.name + "/")
                    for child in children
                ]
                rows.sort(key=cmp_to_key(comparator))
                # extract ordered children
                ordered_children = [r.obj for r in rows]
            else:
                # default deterministic ordering
                ordered_children = sorted(children, key=lambda c: c.path.name)

            for idx, child in enumerate(ordered_children):
                is_last = idx == (len(ordered_children) - 1)
                # pass updated parent_display_path for grandchildren
                _render_node(
                    child,
                    depth + 1,
                    is_last_stack + [is_last],
                    parent_display_path + node.path.name + "/",
                )

    # root: start with empty parent_display_path
    _render_node(root, 0, [], "")

    # Build final output with headers and totals
    lines: list[str] = []

    # Add header if not skipped
    if not skip_header:
        # Use config-based column specs for consistency and DRY principle
        column_specs = config.get_active_columns()
        show_path = True  # Always show path in tree mode
        lines.append(format_header_row(column_specs, show_path=show_path))

    # Apply line limiting to data_lines
    if line_limit > 0:
        limited_data_lines = data_lines[:line_limit]
    else:
        limited_data_lines = data_lines

    # Add data rows (use limited version)
    lines.extend(limited_data_lines)

    # Add totals footer if not skipped and we have multiple data rows
    if not skip_totals and len(limited_data_lines) >= 2:
        # Use config-based column specs for consistency and DRY principle
        column_specs = config.get_active_columns()
        show_path = True  # Always show path in tree mode
        lines.append(format_separator_row(column_specs, show_path=show_path))

        # Create limited root for totals calculation (only displayed items)
        if line_limit > 0 and len(limited_data_lines) < len(data_lines):
            # For tree mode, we need to extract totals from displayed items
            # Parse the limited data lines to extract file info
            # This is a simplified approach - in practice, we'd need to rebuild the file list
            # For now, use the full root totals but with a note
            for _line in limited_data_lines:
                pass

            # Use full root totals for now (tree mode complexity makes limited totals challenging)
            # In a more complete implementation, we'd need to track displayed items during traversal
            lines.append(format_totals_row(column_specs, root, show_path=show_path))
        else:
            # Use full root totals when no limiting or when all items are shown
            lines.append(format_totals_row(column_specs, root, show_path=show_path))

    return "\n".join(lines)
