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
    get_column_specs,
)


class _DisplayRow:
    """Container for a displayable row; used for sorting."""

    __slots__ = ("is_dir", "name", "path", "size_bytes", "word_count", "mtime", "depth", "obj")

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
    ):
        self.is_dir = is_dir
        self.name = name
        self.path = path
        self.size_bytes = size_bytes
        self.word_count = word_count
        self.mtime = mtime
        self.depth = depth
        self.obj = obj  # original object (FileInfo or DirInfo)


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
    )

    # Build lines
    lines: list[str] = []

    # Add header if not skipped
    if not skip_header:
        # For backward compatibility with existing tests, use original column specs
        # but adjusted for new tree_only logic
        effective_skip_word_count = skip_word_count and not show_word_count
        effective_skip_date = skip_date or (tree_only and date_format == "none")

        column_specs = get_column_specs(date_format, effective_skip_word_count, effective_skip_date)

        # Special case: tree_only with date re-added
        if tree_only and not skip_date and date_format != "none":
            column_specs = [spec for spec in column_specs if spec.name != "Size"]

        # Show path column unless tree_only with no other columns
        show_path = not (tree_only and not column_specs and date_format == "none")
        lines.append(format_header_row(column_specs, show_path=show_path))

    # Add data rows
    for r in rows:
        line = format_data_row(config, r.obj, r.path)
        lines.append(line)

    # Add totals footer if not skipped and we have multiple data rows
    if not skip_totals and len(rows) >= 2:
        effective_skip_word_count = skip_word_count and not show_word_count
        effective_skip_date = skip_date or (tree_only and date_format == "none")

        column_specs = get_column_specs(date_format, effective_skip_word_count, effective_skip_date)

        # Special case: tree_only with date re-added
        if tree_only and not skip_date and date_format != "none":
            column_specs = [spec for spec in column_specs if spec.name != "Size"]

        # Show path column unless tree_only with no other columns
        show_path = not (tree_only and not column_specs and date_format == "none")
        lines.append(format_separator_row(column_specs, show_path=show_path))
        lines.append(format_totals_row(column_specs, root, show_path=show_path))

    return "\n".join(lines)
