"""Flat/list output renderer: one item per line, no indentation, with date formatting and sorting."""

from __future__ import annotations

from datetime import datetime
from functools import cmp_to_key

from cedarmapper.core.model import DirInfo, FileInfo
from cedarmapper.render.sort import make_comparator, parse_sort_spec
from cedarmapper.render.utils import (
    DisplayConfig,
    format_data_row,
    format_header_row,
    format_separator_row,
    format_totals_row,
)


class _DisplayRow:
    """Container for a displayable row; used for sorting."""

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

    def __init__(
        self,
        *,
        is_dir: bool,
        name: str,
        path: str,
        size_bytes: int,
        word_count,
        mtime: datetime,
        depth: int,
        obj,
        file_count: int = 0,
        dir_count: int = 0,
        avg_words_per_file: float = 0,
        avg_size_per_file: float = 0,
        is_binary: bool = False,
    ):
        self.is_dir = is_dir
        self.name = name
        self.path = path
        self.size_bytes = size_bytes
        self.word_count = word_count
        self.mtime = mtime
        self.depth = depth
        self.obj = obj  # original object (FileInfo or DirInfo)

        # Enhanced fields for new sorting capabilities
        self.file_count = file_count
        self.dir_count = dir_count
        self.avg_words_per_file = avg_words_per_file
        self.avg_size_per_file = avg_size_per_file
        self.is_binary = is_binary


def render_flat(
    root: DirInfo,
    max_depth: int = 0,
    *,
    date_format: str = "seconds",
    skip_date: bool = False,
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
    Render all nodes (dirs and files) that are at display depth <= max_depth.
    Flat output prints the path (relative to root) without indentation.

    - date_mode: 'seconds' | 'day' | 'none'
    - sort_spec: string describing sorting like 'wi-sd'
    - skip_header: if True, don't show column headers
    - skip_totals: if True, don't show totals footer
    """
    rows: list[_DisplayRow] = []

    def _render_node(node: DirInfo | FileInfo, depth: int, parent_path: str) -> None:
        # Only include this node if it's within max_depth
        if depth > max_depth:
            return

        display_path = (
            f"{parent_path}{node.path.name}"
            if isinstance(node, FileInfo)
            else f"{parent_path}{node.path.name}/"
        )
        mtime = node.mtime

        # Extract enhanced fields from node
        file_count = getattr(node, "file_count", 0)
        dir_count = getattr(node, "dir_count", 0)
        avg_words_per_file = getattr(node, "avg_words_per_file", 0)
        avg_size_per_file = getattr(node, "avg_size_per_file", 0)
        is_binary = getattr(node, "is_binary", False)

        if isinstance(node, FileInfo):
            rows.append(
                _DisplayRow(
                    is_dir=False,
                    name=node.path.name,
                    path=display_path,
                    size_bytes=node.size_bytes,
                    word_count=node.word_count,
                    mtime=mtime,
                    depth=depth,
                    obj=node,
                    is_binary=is_binary,
                )
            )
        else:
            rows.append(
                _DisplayRow(
                    is_dir=True,
                    name=node.path.name,
                    path=display_path,
                    size_bytes=node.size_bytes,
                    word_count=node.word_count,
                    mtime=mtime,
                    depth=depth,
                    obj=node,
                    file_count=file_count,
                    dir_count=dir_count,
                    avg_words_per_file=avg_words_per_file,
                    avg_size_per_file=avg_size_per_file,
                    is_binary=False,  # Directories are never binary
                )
            )
            for child in node.children:
                _render_node(child, depth + 1, display_path)

    _render_node(root, 0, "")

    # Sorting
    # If user did not specify a sort, default to most-recent-first by mtime (-d)
    effective_sort = sort_spec if sort_spec is not None else "-d"
    specs = parse_sort_spec(effective_sort)
    if specs:
        comp = make_comparator(specs)
        rows.sort(key=cmp_to_key(comp))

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
        separate_prefix_column=False,  # Flat mode doesn't use prefix separation
    )

    # Build lines
    lines: list[str] = []

    # Add header if not skipped
    if not skip_header:
        # Use config-based column specs for consistency and DRY principle
        column_specs = config.get_active_columns()
        show_path = True  # Always show path in flat mode
        lines.append(format_header_row(column_specs, show_path=show_path))

    # Apply line limiting after sorting
    if line_limit > 0:
        limited_rows = rows[:line_limit]
    else:
        limited_rows = rows

    # Add data rows
    for r in limited_rows:
        line = format_data_row(config, r.obj, r.path)
        lines.append(line)

    # Add totals footer if not skipped and we have multiple data rows
    if not skip_totals and len(limited_rows) >= 2:
        # Use config-based column specs for consistency and DRY principle
        column_specs = config.get_active_columns()
        show_path = True  # Always show path in flat mode
        lines.append(format_separator_row(column_specs, show_path=show_path))

        # Create limited root for totals calculation (only displayed items)
        if line_limit > 0 and len(limited_rows) < len(rows):
            # Calculate totals from displayed items only

            # Create a minimal DirInfo with totals from limited rows
            total_size = sum(r.obj.size_bytes for r in limited_rows)
            total_word_count = sum(
                r.obj.word_count for r in limited_rows if r.obj.word_count is not None
            )
            latest_mtime = max((r.obj.mtime for r in limited_rows), default=datetime.min)

            limited_root = DirInfo(
                path=root.path,
                size_bytes=total_size,
                word_count=total_word_count,
                mtime=latest_mtime,
                children=[],  # Children not needed for totals
            )
            lines.append(format_totals_row(column_specs, limited_root, show_path=show_path))
        else:
            # Use full root totals when no limiting or when all items are shown
            lines.append(format_totals_row(column_specs, root, show_path=show_path))

    return "\n".join(lines)
