"""Flat/list output renderer: one item per line, no indentation, with date formatting options."""

from __future__ import annotations

from datetime import datetime
from typing import List, Union

from cedarmapper.core.model import DirInfo, FileInfo


def _fmt_count(c: int | None) -> str:
    return "-" if c is None else str(c)


def _fmt_mtime(dt: datetime, mode: str) -> str:
    if mode == "none":
        return ""
    if mode == "day":
        return dt.date().isoformat()
    return dt.replace(microsecond=0).isoformat()


def render_flat(root: DirInfo, max_depth: int = 0, *, date_mode: str = "seconds") -> str:
    """
    Render all nodes (dirs and files) that are at display depth <= max_depth.
    Flat output prints the path (relative to root) without indentation.

    - date_mode: 'seconds' | 'day' | 'none'
    """
    lines: List[str] = []

    def _render_node(node: Union[DirInfo, FileInfo], depth: int, parent_path: str) -> None:
        # Only render nodes whose depth is <= max_depth
        date_str = _fmt_mtime(node.mtime, date_mode)
        if isinstance(node, FileInfo):
            if depth <= max_depth:
                if date_mode == "none":
                    lines.append(
                        f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} {parent_path}{node.path.name}"
                    )
                else:
                    lines.append(
                        f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} {date_str:>19} {parent_path}{node.path.name}"
                    )
        else:
            # DirInfo
            if depth <= max_depth:
                if date_mode == "none":
                    lines.append(
                        f"{str(node.word_count):>7} {node.size_bytes:>12} {parent_path}{node.path.name}/"
                    )
                else:
                    lines.append(
                        f"{str(node.word_count):>7} {node.size_bytes:>12} {date_str:>19} {parent_path}{node.path.name}/"
                    )
            # recurse into children regardless (we always descend for aggregation),
            # but only render those with depth <= max_depth
            for child in node.children:
                child_parent = f"{parent_path}{node.path.name}/"
                _render_node(child, depth + 1, child_parent)

    _render_node(root, 0, "")
    return "\n".join(lines)
