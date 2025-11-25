"""Tree-like output renderer with pretty branch characters and date formatting options."""

from __future__ import annotations

from datetime import datetime
from typing import List, Union

from cedarmapper.core.model import DirInfo, FileInfo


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
    date_mode: str = "seconds",
    numbered_indent: bool = False,
) -> str:
    """
    Render tree structure with word count, bytes, mtime (per date_mode), and path.

    - date_mode: 'seconds' | 'day' | 'none'
    - numbered_indent: if True, prefix each entry with the node depth number instead of indent chars.
    """
    lines: List[str] = []

    # Characters used for branches (similar to `tree` command)
    VERTICAL = "│"
    BRANCH = "├── "
    LAST = "└── "

    def _render_node(
        node: Union[DirInfo, FileInfo],
        depth: int,
        is_last_stack: List[bool],  # stack indicating whether current ancestor is last
    ) -> None:
        # Build prefix either with numbered indent or with branch characters
        if numbered_indent:
            prefix = f"{depth:>3} "
        else:
            # build tree-like prefix
            prefix_parts: List[str] = []
            for i, is_last in enumerate(is_last_stack[:-1]):
                # for each ancestor except the immediate parent, draw vertical or spaces
                prefix_parts.append("   " if is_last else f"{VERTICAL}  ")
            # now add branch for current level if not root
            if len(is_last_stack) > 0:
                prefix_parts.append(LAST if is_last_stack[-1] else BRANCH)
            prefix = "".join(prefix_parts)

        if isinstance(node, FileInfo):
            date_str = _fmt_mtime(node.mtime, date_mode)
            if date_mode == "none":
                lines.append(
                    f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} {prefix}{node.path.name}"
                )
            else:
                lines.append(
                    f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} {date_str:>19} {prefix}{node.path.name}"
                )
        else:
            # DirInfo
            date_str = _fmt_mtime(node.mtime, date_mode)
            if date_mode == "none":
                lines.append(
                    f"{str(node.word_count):>7} {node.size_bytes:>12} {prefix}{node.path.name}/"
                )
            else:
                lines.append(
                    f"{str(node.word_count):>7} {node.size_bytes:>12} {date_str:>19} {prefix}{node.path.name}/"
                )

            # If we are allowed to show children (display depth), iterate
            if depth < max_depth:
                # ensure deterministic ordering
                children = list(node.children)
                # keep existing behavior: children already sorted by walker; otherwise sort by name
                children.sort(key=lambda c: c.path.name)
                for idx, child in enumerate(children):
                    is_last = idx == (len(children) - 1)
                    _render_node(child, depth + 1, is_last_stack + [is_last])

    # root: special — show root with no branch prefix. For children, is_last_stack is empty
    _render_node(root, 0, [])
    return "\n".join(lines)
