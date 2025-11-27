"""Tree-like output renderer with pretty branch characters, date formatting, and per-sibling sorting."""

from __future__ import annotations

from datetime import datetime
from functools import cmp_to_key

from cedarmapper.core.model import DirInfo, FileInfo
from cedarmapper.render.sort import make_comparator, parse_sort_spec
from cedarmapper.render.utils import (
    format_header_row,
    format_separator_row,
    format_totals_row,
    get_column_specs,
)


def _fmt_count(c: int | None) -> str:
    return "-" if c is None else str(c)


def _fmt_mtime(dt: datetime, mode: str) -> str:
    """
    mode: 'seconds' -> "YYYY-MM-DDTHH:MM:SS"
          'day'     -> "YYYY-MM-DD"
          'none'    -> ""
    """
    if mode == "none":
        return ""
    if mode == "day":
        return dt.date().isoformat()
    # default: seconds
    return dt.replace(microsecond=0).isoformat()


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
) -> str:
    """
    Render tree structure with word count, bytes, mtime (per date_mode), and path.

    - date_mode: 'seconds' | 'day' | 'none'
    - numbered_indent: if True, prefix each entry with the node depth number instead of indent chars.
    - sort_spec: sort string passed to parse_sort_spec
    - skip_header: if True, don't show column headers
    - skip_totals: if True, don't show totals footer
    """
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

    def _render_node(
        node: DirInfo | FileInfo,
        depth: int,
        is_last_stack: list[bool],  # stack indicating whether current ancestor is last
        parent_display_path: str,
    ) -> None:
        # Only include this node if it's within max_depth
        if depth > max_depth:
            return

        # Build prefix either with numbered indent or with branch characters
        if numbered_indent:
            prefix = f"{depth:>3} "
        else:
            # build tree-like prefix
            prefix_parts: list[str] = []
            for _i, is_last in enumerate(is_last_stack[:-1]):
                prefix_parts.append("   " if is_last else f"{VERTICAL}  ")
            if len(is_last_stack) > 0:
                prefix_parts.append(LAST if is_last_stack[-1] else BRANCH)
            prefix = "".join(prefix_parts)

        if isinstance(node, FileInfo):
            date_str = _fmt_mtime(node.mtime, date_format)
            display_name = node.path.name
            if skip_word_count and skip_date:
                # Size + Path
                data_lines.append(f"{node.size_bytes:>12} {prefix}{display_name}")
            elif skip_word_count and not skip_date:
                # Size + Modified + Path
                data_lines.append(f"{node.size_bytes:>12} {date_str:>19} {prefix}{display_name}")
            elif not skip_word_count and skip_date:
                # Words + Size + Path
                data_lines.append(f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} {prefix}{display_name}")
            else:
                # Words + Size + Modified + Path
                data_lines.append(f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} {date_str:>19} {prefix}{display_name}")
        else:
            # DirInfo
            date_str = _fmt_mtime(node.mtime, date_format)
            display_name = f"{node.path.name}/"
            if skip_word_count and skip_date:
                # Size + Path
                data_lines.append(f"{node.size_bytes:>12} {prefix}{display_name}")
            elif skip_word_count and not skip_date:
                # Size + Modified + Path
                data_lines.append(f"{node.size_bytes:>12} {date_str:>19} {prefix}{display_name}")
            elif not skip_word_count and skip_date:
                # Words + Size + Path
                data_lines.append(f"{str(node.word_count):>7} {node.size_bytes:>12} {prefix}{display_name}")
            else:
                # Words + Size + Modified + Path
                data_lines.append(f"{str(node.word_count):>7} {node.size_bytes:>12} {date_str:>19} {prefix}{display_name}")

            # If we are allowed to show children (display depth), iterate
            if depth < max_depth:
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
        column_specs = get_column_specs(date_format, skip_word_count, skip_date)
        lines.append(format_header_row(column_specs))

    # Add data rows
    lines.extend(data_lines)

    # Add totals footer if not skipped and we have multiple data rows
    if not skip_totals and len(data_lines) >= 2:
        column_specs = get_column_specs(date_format, skip_word_count, skip_date)
        lines.append(format_separator_row(column_specs))
        lines.append(format_totals_row(column_specs, root))

    return "\n".join(lines)
