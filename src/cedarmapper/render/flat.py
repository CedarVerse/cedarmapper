"""Flat/list output renderer: one item per line, no indentation."""

from __future__ import annotations

from datetime import datetime
from typing import List, Union

from cedarmapper.core.model import DirInfo, FileInfo


def _fmt_count(c: int | None) -> str:
    return "-" if c is None else str(c)


def _fmt_mtime(dt: datetime) -> str:
    return dt.isoformat()


def render_flat(root: DirInfo, max_depth: int = 0) -> str:
    """
    Render all nodes (dirs and files) that are at display depth <= max_depth.
    Flat output prints the path (relative to root) without indentation.
    """
    lines: List[str] = []

    def _render_node(node: Union[DirInfo, FileInfo], depth: int, parent_path: str) -> None:
        # Only render nodes whose depth is <= max_depth
        if isinstance(node, FileInfo):
            if depth <= max_depth:
                lines.append(
                    f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} "
                    f"{_fmt_mtime(node.mtime):>20} {parent_path}{node.path.name}"
                )
        else:
            # DirInfo
            if depth <= max_depth:
                # show directory name with trailing slash
                lines.append(
                    f"{str(node.word_count):>7} {node.size_bytes:>12} "
                    f"{_fmt_mtime(node.mtime):>20} {parent_path}{node.path.name}/"
                )
            # recurse into children regardless (we always descend for aggregation),
            # but only render those with depth <= max_depth
            for child in node.children:
                child_parent = f"{parent_path}{node.path.name}/"
                _render_node(child, depth + 1, child_parent)

    # root's parent path is empty — we want root.name/ in display just like the tree renderer
    _render_node(root, 0, "")
    return "\n".join(lines)
